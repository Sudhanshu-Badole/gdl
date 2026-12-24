"""Candidate ordering for interview lists (client feedback Nov 2026, #6):
applicants are shown in descending order of their test score. A vacancy
without a test falls back to the shortlisting score; anyone with neither
sorts last, then by arrival order.
"""

import frappe


def test_scores(job_applications):
	"""{job_application: score or None} - exam score, else shortlisting score."""
	names = list(job_applications)
	if not names:
		return {}
	scores = {n: None for n in names}
	for row in frappe.get_all(
		"Shortlisting Score", filters={"name": ["in", names]}, fields=["name", "total_score"]
	):
		scores[row.name] = row.total_score
	for row in frappe.get_all(
		"Exam Attempt",
		filters={"job_application": ["in", names], "status": "Submitted"},
		fields=["job_application", "total_score"],
	):
		if row.total_score is not None:
			scores[row.job_application] = row.total_score
	return scores


def sort_by_test_score(rows, key):
	"""rows: dicts carrying a 'test_score'. `key` kept for call-site clarity."""
	return sorted(rows, key=lambda r: (r.get("test_score") is None, -(r.get("test_score") or 0)))


# ---------------------------------------------------------------------------
# Consolidated scoring sheet (client clarification, Dec 2026)
#
#   test %       = exam score / exam total marks x 100      (single attempt)
#   interview %  = average over eligible panelists of their total / the
#                  interview's maximum x 100. Eligible = submitted AND no
#                  declared conflict of interest for that applicant.
#   final        = test % x test weight + interview % x interview weight
#                  (default 30 / 70). A vacancy with no written test (e.g.
#                  Supervisor level and above) counts the interview at 100%.
#
# "Final" needs every required score: the test (when the vacancy has one) and
# every assigned panelist resolved (submitted or declared a conflict).
# Anything less is "Pending", or "Provisional" when a score can already be
# computed - provisional scores are shown but never ranked. Nothing is
# rounded for ranking; only float noise is trimmed.
# ---------------------------------------------------------------------------

DEFAULT_TEST_WEIGHT = 30
DEFAULT_INTERVIEW_WEIGHT = 70


def vacancy_weights(job_opening):
	"""(test_weight, interview_weight) percentages for a vacancy."""
	test_w, interview_w = frappe.db.get_value(
		"Job Opening", job_opening, ["custom_test_weight", "custom_interview_weight"]
	) or (None, None)
	if test_w is None or interview_w is None or round((test_w or 0) + (interview_w or 0), 6) != 100:
		return DEFAULT_TEST_WEIGHT, DEFAULT_INTERVIEW_WEIGHT
	return test_w, interview_w


def _clean(value):
	return None if value is None else round(value, 10)


def consolidated_scores(interview):
	"""Scoring-sheet data for one Interview Schedule.

	Returns {test_required, test_weight, interview_weight, rows, excluded}.
	`rows` are the ranked/pending candidates, ranked ones first (highest
	final score first, ties share a rank); `excluded` are absent or declined
	candidates, listed separately with their status.
	"""
	interview_doc = frappe.get_doc("Interview Schedule", interview)
	panelists = [m.user for m in interview_doc.panel_members]
	max_total = sum(
		frappe.get_all("Interview Criterion", filters={"interview": interview}, pluck="max_score")
	)

	exam_total = frappe.db.get_value(
		"Exam", {"job_opening": interview_doc.job_opening}, "total_marks", order_by="creation desc"
	)
	test_required = frappe.db.exists("Exam", {"job_opening": interview_doc.job_opening}) is not None
	test_weight, interview_weight = vacancy_weights(interview_doc.job_opening)
	if not test_required:
		test_weight, interview_weight = 0, 100

	sessions = frappe.get_all(
		"Interview Session",
		filters={"interview": interview},
		fields=["name", "job_application", "job_applicant", "status", "attendance_response"],
		order_by="creation asc",
	)
	applicant_names = {
		a.name: a.applicant_name
		for a in frappe.get_all(
			"Job Applicant",
			filters={"name": ["in", [s.job_applicant for s in sessions] or [""]]},
			fields=["name", "applicant_name"],
		)
	}
	attempts = {
		a.job_application: a.total_score
		for a in frappe.get_all(
			"Exam Attempt",
			filters={"job_application": ["in", [s.job_application for s in sessions] or [""]], "status": "Submitted"},
			fields=["job_application", "total_score"],
		)
	}
	feedback_by_session = {}
	for f in frappe.get_all(
		"Interview Panel Feedback",
		filters={"interview_session": ["in", [s.name for s in sessions] or [""]]},
		fields=[
			"interview_session",
			"panel_member",
			"is_submitted",
			"total_score",
			"conflict_of_interest_confirmed",
			"has_conflict_of_interest",
		],
	):
		feedback_by_session.setdefault(f.interview_session, {})[f.panel_member] = f

	rows, excluded = [], []
	for s in sessions:
		base = {
			"session": s.name,
			"job_application": s.job_application,
			"job_applicant": s.job_applicant,
			"applicant_name": applicant_names.get(s.job_applicant),
		}
		if s.status == "Not Attended" or s.attendance_response == "Declined":
			excluded.append(dict(base, status="Absent" if s.status == "Not Attended" else "Declined"))
			continue

		test_pct = None
		raw = attempts.get(s.job_application)
		if test_required and raw is not None and exam_total:
			test_pct = raw / exam_total * 100

		eligible, resolved = [], 0
		for user in panelists:
			f = feedback_by_session.get(s.name, {}).get(user)
			if not f:
				continue
			if f.is_submitted and not f.has_conflict_of_interest:
				if max_total and f.total_score is not None:
					eligible.append(f.total_score / max_total * 100)
				resolved += 1
			elif f.conflict_of_interest_confirmed and f.has_conflict_of_interest:
				resolved += 1
		interview_pct = sum(eligible) / len(eligible) if eligible else None
		all_resolved = bool(panelists) and resolved == len(panelists)

		final, state = None, "Pending"
		if interview_pct is not None and (not test_required or test_pct is not None):
			final = (test_pct or 0) * test_weight / 100 + interview_pct * interview_weight / 100
			state = "Final" if all_resolved else "Provisional"

		rows.append(
			dict(
				base,
				test_pct=_clean(test_pct),
				interview_pct=_clean(interview_pct),
				final_score=_clean(final),
				state=state,
				panelists_done=resolved,
				panelists_total=len(panelists),
				rank=None,
			)
		)

	ranked = sorted((r for r in rows if r["state"] == "Final"), key=lambda r: -r["final_score"])
	last_score, last_rank = None, 0
	for i, r in enumerate(ranked, start=1):
		if r["final_score"] != last_score:
			last_score, last_rank = r["final_score"], i
		r["rank"] = last_rank
	order = {"Final": 0, "Provisional": 1, "Pending": 2}
	rows.sort(key=lambda r: (order[r["state"]], r["rank"] or 0, -(r["final_score"] or 0)))
	return {
		"test_required": test_required,
		"test_weight": test_weight,
		"interview_weight": interview_weight,
		"rows": rows,
		"excluded": excluded,
	}
