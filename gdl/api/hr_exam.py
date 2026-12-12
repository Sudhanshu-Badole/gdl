"""Examination (Phase 6, online exam core): question bank, scheduling,
publish + invite, and manual grading of Short Answer questions.

Mirrors gdl.api.hr_shortlisting's shape - Job Application.status already
carries the full exam vocabulary from Phase 4 ("Exam Invited / Scheduled",
"Exam Completed", "Exam Not Attended"); this module only ever transitions
between those, same as Shortlisting only transitions between its own
already-existing status values.
"""

import frappe
from frappe.utils import get_url, now_datetime

from gdl.api.hr import require_hr
from gdl.api.response import success
from gdl.utils.audit import set_application_status
from gdl.utils.exam_scoring import finalize_attempt_grading, submit_attempt
from gdl.utils.exceptions import gdl_error, gdl_log_error
from gdl.utils.notifications import notify_user, send_email_or_log

ACTIVE_STATUSES = ("Draft", "Published")


def _get_active_exam(job_opening):
	name = frappe.db.get_value(
		"Exam", {"job_opening": job_opening, "status": ["in", ACTIVE_STATUSES]}, "name", order_by="creation desc"
	)
	return frappe.get_doc("Exam", name) if name else None


def _questions_for(exam_name, include_answers=True):
	fields = ["name", "sequence", "question_type", "question_text", "image", "option_a", "option_b", "option_c", "option_d", "marks"]
	if include_answers:
		fields.append("correct_option")
	return frappe.get_all("Exam Question", filters={"exam": exam_name}, fields=fields, order_by="sequence asc, creation asc")


@frappe.whitelist()
def get_exam(job_opening):
	require_hr()

	exam = _get_active_exam(job_opening)
	if not exam:
		return success(data=None)

	return success(
		data={
			"exam": exam.as_dict(),
			"questions": _questions_for(exam.name),
		}
	)


def _validate_schedule(opens_on, closes_on):
	if not opens_on or not closes_on:
		gdl_error("Enter both the test opening and closing date and time.")
	if frappe.utils.get_datetime(closes_on) <= frappe.utils.get_datetime(opens_on):
		gdl_error("The test closing time must be after the opening time.")


def _validate_delivery(delivery_mode, venue, location_map_link):
	if delivery_mode not in ("Online", "Onsite"):
		gdl_error("Choose whether the test is online or onsite.")
	if delivery_mode == "Onsite":
		if not (venue or "").strip():
			gdl_error("Enter the venue for an onsite test.")
		link = (location_map_link or "").strip()
		if link and not link.lower().startswith(("http://", "https://")):
			gdl_error("The map link must start with http:// or https://.")


@frappe.whitelist(methods=["POST"])
def create_exam(job_opening, title, instructions, duration_minutes, opens_on, closes_on, pass_marks, venue=None, delivery_mode="Online", location_map_link=None, question_format=None):
	require_hr()

	_validate_schedule(opens_on, closes_on)
	_validate_delivery(delivery_mode, venue, location_map_link)

	if _get_active_exam(job_opening):
		gdl_error("A test already exists for this vacancy. Edit or archive it before creating another.")

	exam = frappe.get_doc(
		{
			"doctype": "Exam",
			"job_opening": job_opening,
			"title": title,
			"instructions": instructions,
			"delivery_mode": delivery_mode,
			"venue": venue if delivery_mode == "Onsite" else None,
			"location_map_link": location_map_link if delivery_mode == "Onsite" else None,
			"question_format": question_format or None,
			"duration_minutes": duration_minutes,
			"opens_on": opens_on,
			"closes_on": closes_on,
			"pass_marks": pass_marks,
			"status": "Draft",
		}
	)
	exam.insert()
	return success(data=exam.as_dict(), message="Test created.")


@frappe.whitelist(methods=["POST"])
def update_exam(name, **fields):
	"""Edit test details. Allowed while Draft or Published (client feedback:
	admins must be able to correct details after creating the test); an
	Archived test is frozen. Once published, applicants already see the old
	schedule, so a changed schedule/venue re-notifies the candidates who have
	confirmed attendance."""
	require_hr()

	exam = frappe.get_doc("Exam", name)
	if exam.status not in ("Draft", "Published"):
		gdl_error("An archived test can't be edited.")

	before = (str(exam.opens_on), str(exam.closes_on), exam.venue or "", exam.delivery_mode, exam.location_map_link or "")
	editable = ("title", "instructions", "venue", "delivery_mode", "location_map_link", "question_format", "duration_minutes", "opens_on", "closes_on", "pass_marks")
	for field in editable:
		if field in fields:
			exam.set(field, fields[field])
	_validate_schedule(exam.opens_on, exam.closes_on)
	_validate_delivery(exam.delivery_mode, exam.venue, exam.location_map_link)
	if exam.delivery_mode == "Online":
		exam.venue = None
		exam.location_map_link = None
	exam.save()

	after = (str(exam.opens_on), str(exam.closes_on), exam.venue or "", exam.delivery_mode, exam.location_map_link or "")
	if exam.status == "Published" and before != after:
		_notify_schedule_change(exam)
	return success(data=exam.as_dict(), message="Test updated.")


def _notify_schedule_change(exam):
	job_title = frappe.db.get_value("Job Opening", exam.job_opening, "job_title")
	for attempt in frappe.get_all(
		"Exam Attempt", filters={"exam": exam.name, "status": "Invited"}, fields=["name", "job_applicant"]
	):
		email = frappe.db.get_value("Job Applicant", attempt.job_applicant, "email_id")
		if not email:
			continue
		venue = f"<p>Venue: {frappe.utils.escape_html(exam.venue)}</p>" if exam.venue else ""
		if exam.location_map_link:
			venue += f'<p>Map: <a href="{frappe.utils.escape_html(exam.location_map_link)}">{frappe.utils.escape_html(exam.location_map_link)}</a></p>'
		send_email_or_log(
			recipients=[email],
			subject=f"Test schedule updated - {job_title}",
			message=f"<p>The schedule for your test has changed.</p><p>New window: {exam.opens_on} to {exam.closes_on}.</p>{venue}",
			log_fallback=f"test schedule change for {email}, exam {exam.name}",
		)
		notify_user(
			email,
			subject=f"Test schedule updated - {job_title}",
			document_type="Exam Attempt",
			document_name=attempt.name,
			link=f"/exams/{attempt.name}",
		)


@frappe.whitelist(methods=["POST"])
def add_question(exam, question_type, question_text, marks, option_a=None, option_b=None, option_c=None, option_d=None, correct_option=None, image=None):
	require_hr()

	exam_doc = frappe.get_doc("Exam", exam)
	if exam_doc.status != "Draft":
		gdl_error("Questions can only be added while the test is a Draft.")

	next_sequence = (frappe.db.count("Exam Question", {"exam": exam}) or 0) + 1
	if question_type == "True or False":
		option_a, option_b, option_c, option_d = "True", "False", None, None

	question = frappe.get_doc(
		{
			"doctype": "Exam Question",
			"exam": exam,
			"sequence": next_sequence,
			"question_type": question_type,
			"question_text": question_text,
			"image": image,
			"option_a": option_a,
			"option_b": option_b,
			"option_c": option_c,
			"option_d": option_d,
			"correct_option": correct_option,
			"marks": marks,
		}
	)
	question.insert()
	return success(data=question.as_dict(), message="Question added.")


@frappe.whitelist(methods=["POST"])
def update_question(name, **fields):
	require_hr()

	question = frappe.get_doc("Exam Question", name)
	exam_doc = frappe.get_doc("Exam", question.exam)
	if exam_doc.status != "Draft":
		gdl_error("Questions can only be edited while the test is a Draft.")

	for field in (
		"question_type",
		"question_text",
		"option_a",
		"option_b",
		"option_c",
		"option_d",
		"correct_option",
		"marks",
	):
		if field in fields:
			question.set(field, fields[field])
	if question.question_type == "True or False":
		question.option_a, question.option_b, question.option_c, question.option_d = "True", "False", None, None
	question.save()
	return success(data=question.as_dict(), message="Question updated.")


@frappe.whitelist(methods=["POST"])
def delete_question(name):
	require_hr()

	question = frappe.get_doc("Exam Question", name)
	exam_doc = frappe.get_doc("Exam", question.exam)
	if exam_doc.status != "Draft":
		gdl_error("Questions can only be removed while the test is a Draft.")

	frappe.delete_doc("Exam Question", name)
	return success(message="Question removed.")


def _venue_html(exam):
	if not exam.venue:
		return ""
	return f"<p>Venue: {frappe.utils.escape_html(exam.venue)}</p>"


def _shortlisted_invite_email(applicant_name, email_id, exam, job_title, job_application):
	"""Shortlisted applicants aren't invited one by one any more - publishing
	the test tells every Shortlisted applicant, and whoever confirms "I'll
	attend" on their application page lands in the test candidate list
	automatically (gdl.api.applicant.confirm_exam_attendance_for_application)."""
	link = get_url(f"/applications/{job_application}")
	send_email_or_log(
		recipients=[email_id],
		subject=f"Test scheduled - confirm your attendance - {job_title}",
		message=f"""
			<p>Hi {frappe.utils.escape_html(applicant_name)},</p>
			<p>You've been shortlisted for <strong>{frappe.utils.escape_html(job_title)}</strong> and a test has been scheduled.</p>
			<p>Test window: {exam.opens_on} to {exam.closes_on} ({exam.duration_minutes} minutes).</p>
			{_venue_html(exam)}
			<p>Please open your application and choose <strong>I'll attend</strong> or <strong>Can't attend</strong>:
			<a href="{link}">{link}</a></p>
		""",
		log_fallback=f"shortlisted test invite for {email_id}, exam {exam.name}",
	)
	notify_user(
		email_id,
		subject=f"Test scheduled - confirm your attendance - {job_title}",
		document_type="Job Application",
		document_name=job_application,
		link=f"/applications/{job_application}",
		dedupe_on=f"exam-shortlist-{exam.name}",
	)


def _exam_invite_email(applicant, exam, job_title):
	# User-facing copy says "test" (client feedback, Phase 2 relabel) - the
	# route, doctype names, and Job Application.status vocabulary stay "exam"
	# internally, see frontend/src/utils/statusLabels.js for the rationale.
	link = get_url(f"/exams/{applicant['attempt_name']}")
	message = f"""
		<p>Hi {frappe.utils.escape_html(applicant['applicant_name'])},</p>
		<p>You've been invited to take the test for <strong>{frappe.utils.escape_html(job_title)}</strong>.</p>
		<p>Test window: {exam.opens_on} to {exam.closes_on} ({exam.duration_minutes} minutes).</p>
		{_venue_html(exam)}
		<p>Take the test here: <a href="{link}">{link}</a></p>
		<p>Please confirm whether you'll be attending through the recruitment portal.</p>
	"""
	send_email_or_log(
		recipients=[applicant["email_id"]],
		subject=f"Test scheduled - {job_title}",
		message=message,
		log_fallback=f"test invite for {applicant['email_id']}, exam {exam.name}",
	)
	notify_user(
		applicant["email_id"],
		subject=f"Test scheduled - {job_title}",
		document_type="Exam Attempt",
		document_name=applicant["attempt_name"],
		link=f"/exams/{applicant['attempt_name']}",
	)


@frappe.whitelist(methods=["POST"])
def publish_exam(name):
	require_hr()

	exam = frappe.get_doc("Exam", name)
	# Draft -> first publish. Published -> re-publish: a candidate advanced
	# to "Exam Invited / Scheduled" after the first publish would otherwise
	# never get an Exam Attempt, since that only happens here - so calling
	# this again on an already-Published exam is how HR sweeps in anyone who
	# arrived late (the loop below already skips anyone already invited).
	if exam.status not in ("Draft", "Published"):
		gdl_error("Only a Draft or Published test can be published.")

	questions = _questions_for(exam.name, include_answers=False)
	if not questions:
		gdl_error("Add at least one question before publishing.")

	# Only one Published exam per vacancy at a time - archive whatever else
	# was live before (excluding this exam itself, in case it's already the
	# Published one being re-run to invite late arrivals).
	for other in frappe.get_all(
		"Exam", filters={"job_opening": exam.job_opening, "status": "Published", "name": ["!=", exam.name]}
	):
		frappe.db.set_value("Exam", other.name, "status", "Archived")

	job_title = frappe.db.get_value("Job Opening", exam.job_opening, "job_title")

	candidates = frappe.get_all(
		"Job Application",
		filters={"job_opening": exam.job_opening, "status": "Exam Invited / Scheduled"},
		fields=["name", "job_applicant"],
	)
	already_invited = set(
		frappe.get_all("Exam Attempt", filters={"exam": exam.name}, pluck="job_application")
	)

	applicants = {}
	if candidates:
		applicants = {
			row.name: row
			for row in frappe.get_all(
				"Job Applicant",
				filters={"name": ["in", [c.job_applicant for c in candidates]]},
				fields=["name", "applicant_name", "email_id"],
			)
		}

	invited = 0
	for candidate in candidates:
		if candidate.name in already_invited:
			continue
		attempt = frappe.get_doc(
			{
				"doctype": "Exam Attempt",
				"exam": exam.name,
				"job_application": candidate.name,
				"job_applicant": candidate.job_applicant,
				"status": "Invited",
			}
		)
		attempt.insert(ignore_permissions=True)
		invited += 1

		applicant = applicants.get(candidate.job_applicant)
		if applicant:
			# insert() always forces owner = the acting (HR) session user,
			# not something we can set beforehand - same fix already used
			# for Job Applicant/Job Application, needed here too so the
			# if_owner Custom DocPerm grant actually scopes to the applicant.
			frappe.db.set_value("Exam Attempt", attempt.name, "owner", applicant.email_id)
			try:
				_exam_invite_email(
					{
						"applicant_name": applicant.applicant_name,
						"email_id": applicant.email_id,
						"attempt_name": attempt.name,
					},
					exam,
					job_title,
				)
			except Exception as e:
				# One candidate's malformed data (or any other unexpected
				# failure) shouldn't roll back every attempt already created
				# for the rest of the invited candidates in this publish.
				gdl_log_error(f"Exam invite email failed for {applicant.email_id}", exc=e)

	exam.total_marks = sum(q.marks or 0 for q in questions)
	exam.status = "Published"
	exam.save()

	# No manual invitations: tell every Shortlisted applicant. Those who
	# confirm attendance join the candidate list by themselves.
	notified = _notify_shortlisted(exam, job_title)

	return success(
		data={"invited": invited, "notified": notified},
		message=f"Test published. {notified} shortlisted applicant(s) notified to confirm attendance."
		+ (f" {invited} already-invited candidate(s) added." if invited else ""),
	)


def _notify_shortlisted(exam, job_title):
	notified = 0
	for application in frappe.get_all(
		"Job Application",
		filters={"job_opening": exam.job_opening, "status": "Shortlisted"},
		fields=["name", "job_applicant"],
	):
		applicant = frappe.db.get_value(
			"Job Applicant", application.job_applicant, ["applicant_name", "email_id"], as_dict=True
		)
		if not applicant or not applicant.email_id:
			continue
		try:
			_shortlisted_invite_email(applicant.applicant_name, applicant.email_id, exam, job_title, application.name)
			notified += 1
		except Exception as e:
			gdl_log_error(f"Shortlisted test notice failed for {applicant.email_id}", exc=e)
	return notified


@frappe.whitelist()
def get_exam_queue(job_opening):
	"""One flat, score-ranked table of every candidate who confirmed (or was
	invited) - highest score first, ungraded/absent last - carrying everything
	HR needs to review without opening each applicant."""
	require_hr()

	exam = _get_active_exam(job_opening)
	if not exam or exam.status != "Published":
		return success(data={"exam": exam.as_dict() if exam else None, "attempts": [], "awaiting_response": 0})

	awaiting = frappe.db.count("Job Application", {"job_opening": job_opening, "status": "Shortlisted"})

	attempts = frappe.get_all(
		"Exam Attempt",
		filters={"exam": exam.name},
		fields=[
			"name",
			"job_application",
			"job_applicant",
			"status",
			"total_score",
			"is_fully_graded",
			"is_pass",
			"attendance_response",
		],
		order_by="creation asc",
	)
	if not attempts:
		return success(data={"exam": exam.as_dict(), "attempts": [], "awaiting_response": awaiting})

	applicants = {
		row.name: row
		for row in frappe.get_all(
			"Job Applicant",
			filters={"name": ["in", [a.job_applicant for a in attempts]]},
			fields=["name", "applicant_name", "email_id", "phone_number", "gdl_cid_number"],
		)
	}
	pending_attempts = set(
		frappe.get_all(
			"Exam Attempt Answer",
			filters={"parent": ["in", [a.name for a in attempts]], "is_graded": 0},
			pluck="parent",
		)
	)

	rows = []
	for attempt in attempts:
		applicant = applicants.get(attempt.job_applicant, {})
		rows.append(
			{
				"name": attempt.name,
				"applicant_name": applicant.get("applicant_name"),
				"email_id": applicant.get("email_id"),
				"phone": applicant.get("phone_number"),
				"cid": applicant.get("gdl_cid_number"),
				"status": attempt.status,
				"total_score": attempt.total_score,
				"is_fully_graded": attempt.is_fully_graded,
				"is_pass": attempt.is_pass,
				"has_pending_grading": attempt.status == "Submitted" and attempt.name in pending_attempts,
				"attendance_response": attempt.attendance_response,
			}
		)

	# Highest score first; candidates with no score yet (not submitted /
	# absent) sink to the bottom in sign-up order.
	rows.sort(key=lambda r: (r["total_score"] is None or r["status"] == "Not Attended", -(r["total_score"] or 0)))
	return success(data={"exam": exam.as_dict(), "attempts": rows, "awaiting_response": awaiting})


@frappe.whitelist()
def get_attempt_detail(attempt):
	"""One attempt's full question-by-question detail - backs the manual
	Short Answer grading form (only the Short Answer rows are editable
	there, but MCQ/True-or-False rows are included too so HR can review the
	whole attempt in one place)."""
	require_hr()

	attempt_doc = frappe.get_doc("Exam Attempt", attempt)
	questions = frappe.get_all(
		"Exam Question",
		filters={"exam": attempt_doc.exam},
		fields=["name", "sequence", "question_type", "question_text", "marks"],
		order_by="sequence asc, creation asc",
	)
	answers = {
		row.question: row
		for row in frappe.get_all(
			"Exam Attempt Answer",
			filters={"parent": attempt},
			fields=[
				"name",
				"question",
				"selected_option",
				"short_answer_text",
				"score_given",
				"is_graded",
				"is_correct",
				"evaluator_comment",
			],
		)
	}

	rows = []
	for question in questions:
		answer = answers.get(question.name)
		rows.append(
			{
				"question": question.name,
				"question_type": question.question_type,
				"question_text": question.question_text,
				"marks": question.marks,
				"answer_name": answer.name if answer else None,
				"selected_option": answer.selected_option if answer else None,
				"short_answer_text": answer.short_answer_text if answer else None,
				"score_given": answer.score_given if answer else None,
				"is_graded": bool(answer.is_graded) if answer else False,
				"is_correct": bool(answer.is_correct) if answer else False,
				"evaluator_comment": answer.evaluator_comment if answer else None,
			}
		)

	return success(data={"attempt": attempt_doc.as_dict(), "questions": rows})


def _own_published_attempt(attempt):
	attempt_doc = frappe.get_doc("Exam Attempt", attempt)
	exam_doc = frappe.get_doc("Exam", attempt_doc.exam)
	if exam_doc.status != "Published":
		gdl_error("This test is no longer active.")
	return attempt_doc, exam_doc


@frappe.whitelist(methods=["POST"])
def mark_attempt_absent(attempt):
	"""Per-candidate (replaces the old whole-test "Close & mark absent")."""
	require_hr()

	attempt_doc, exam_doc = _own_published_attempt(attempt)
	if attempt_doc.status not in ("Invited", "In Progress"):
		gdl_error("Only a candidate who hasn't submitted can be marked absent.")
	if now_datetime() < exam_doc.opens_on:
		gdl_error("The test hasn't opened yet.")

	frappe.db.set_value("Exam Attempt", attempt_doc.name, "status", "Not Attended")
	set_application_status(attempt_doc.job_application, "Exam Not Attended")
	return success(message="Candidate marked as not attended.")


@frappe.whitelist(methods=["POST"])
def close_attempt(attempt):
	"""Per-candidate: end one candidate's in-progress test now and score what
	they answered (e.g. their time is up or they were disqualified)."""
	require_hr()

	attempt_doc, _exam = _own_published_attempt(attempt)
	if attempt_doc.status != "In Progress":
		gdl_error("Only a test that is in progress can be closed.")

	submit_attempt(attempt_doc)
	return success(message="Test closed and scored.")


@frappe.whitelist(methods=["POST"])
def grade_answers(attempt, scores, evaluator_comment=None):
	require_hr()

	if isinstance(scores, str):
		scores = frappe.parse_json(scores)
	if not scores and evaluator_comment is None:
		gdl_error("Enter at least one score before saving.")

	attempt_doc = frappe.get_doc("Exam Attempt", attempt)
	question_marks = {q.name: q.marks for q in frappe.get_all("Exam Question", filters={"exam": attempt_doc.exam}, fields=["name", "marks"])}

	# scores: {answer_name: {"score": N, "comment": "..."}} - comment is optional
	# per-answer (only meaningful for Short Answer questions), score is required.
	for answer_name, entry in scores.items():
		entry = entry if isinstance(entry, dict) else {"score": entry}
		answer = frappe.get_doc("Exam Attempt Answer", answer_name)
		if answer.parent != attempt:
			continue
		max_score = question_marks.get(answer.question, 0)
		clamped = max(0, min(frappe.utils.flt(entry.get("score")), max_score))
		answer.db_set("score_given", clamped)
		answer.db_set("is_graded", 1)
		if "comment" in entry:
			answer.db_set("evaluator_comment", entry.get("comment"))

	if evaluator_comment is not None:
		attempt_doc.db_set("evaluator_comment", evaluator_comment)

	finalize_attempt_grading(attempt_doc)
	attempt_doc.reload()
	return success(data=attempt_doc.as_dict(), message="Scores saved.")


@frappe.whitelist(methods=["POST"])
def advance_from_exam(job_opening, cutoff):
	require_hr()

	cutoff = frappe.utils.cint(cutoff)
	if cutoff <= 0:
		gdl_error("Enter a cutoff greater than 0.")

	completed = frappe.get_all(
		"Job Application", filters={"job_opening": job_opening, "status": "Exam Completed"}, fields=["name"]
	)
	if not completed:
		# A Submitted attempt only moves its application to "Exam Completed"
		# once every answer is graded (gdl.utils.exam_scoring), so Short
		# Answer questions - even ones left blank - hold candidates back
		# until HR grades them. Say so instead of implying nobody sat it.
		exams = frappe.get_all("Exam", filters={"job_opening": job_opening}, pluck="name")
		attempt_filters = {"exam": ["in", exams or [""]]}
		pending_grading = frappe.db.count(
			"Exam Attempt", {**attempt_filters, "status": "Submitted", "is_fully_graded": 0}
		)
		in_progress = frappe.db.count(
			"Exam Attempt", {**attempt_filters, "status": ["in", ["Invited", "In Progress"]]}
		)
		if pending_grading:
			gdl_error(
				f"{pending_grading} submitted test(s) still need grading. Use the Grade button on each "
				"candidate to score the Short Answer questions, then advance."
			)
		if in_progress:
			gdl_error(
				f"{in_progress} candidate(s) haven't submitted their test yet. Wait for them to finish, "
				"or use Close / Mark absent on each candidate, then advance."
			)
		gdl_error("No completed test candidates to advance.")

	scores = {
		row.job_application: row.total_score or 0
		for row in frappe.get_all(
			"Exam Attempt",
			filters={"job_application": ["in", [a.name for a in completed]]},
			fields=["job_application", "total_score"],
		)
	}
	ranked = sorted(completed, key=lambda a: scores.get(a.name, 0), reverse=True)
	advancing = ranked[:cutoff]

	for app in advancing:
		set_application_status(app.name, "Interview Invited / Scheduled")

	return success(
		data={"advanced": len(advancing)},
		message=f"{len(advancing)} candidate(s) advanced to Interview Invited / Scheduled.",
	)
