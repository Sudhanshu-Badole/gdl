"""Delayed applicant notifications (client feedback Nov 2026, #5).

Changing a candidate's status (shortlist / selection) no longer tells the
applicant anything by itself. HR picks the statuses first, reviews them, then
clicks "Notify applicants" once - everyone whose status differs from the one
they were last notified about gets one message. That makes it safe to correct
a mis-click before anyone is emailed.
"""

import frappe
from frappe.utils import escape_html, get_url

from gdl.api.hr import require_hr
from gdl.api.response import success
from gdl.utils.audit import log_action
from gdl.utils.exceptions import gdl_error, gdl_log_error
from gdl.utils.notifications import notify_user, send_email_or_log

STAGES = {
	"shortlist": ["Shortlisted", "Not Shortlisted"],
	"selection": ["Selected", "Reserve", "Rejected"],
}

MESSAGES = {
	"Shortlisted": (
		"You have been shortlisted",
		"We are pleased to let you know that you have been <strong>shortlisted</strong> for <strong>{job}</strong>. "
		"You will be contacted with the details of the next step shortly.",
	),
	"Not Shortlisted": (
		"Update on your application",
		"Thank you for applying for <strong>{job}</strong>. After careful review, we regret to inform you that you have "
		"<strong>not been shortlisted</strong> for the next stage.",
	),
	"Selected": (
		"You have been selected",
		"Congratulations! You have been <strong>selected</strong> for <strong>{job}</strong>. "
		"Our team will share your offer details shortly.",
	),
	"Reserve": (
		"You are on the standby list",
		"Thank you for your time in the selection process for <strong>{job}</strong>. You have been placed on the "
		"<strong>standby list</strong>; we will contact you if a position becomes available.",
	),
	"Rejected": (
		"Update on your application",
		"Thank you for taking part in the selection process for <strong>{job}</strong>. We regret to inform you that "
		"you have <strong>not been selected</strong> on this occasion.",
	),
}


def _pending(job_opening, stage):
	if stage not in STAGES:
		gdl_error("Unknown stage.")
	rows = frappe.get_all(
		"Job Application",
		filters={"job_opening": job_opening, "status": ["in", STAGES[stage]]},
		fields=["name", "status", "job_applicant", "notified_status"],
	)
	return [r for r in rows if r.notified_status != r.status]


@frappe.whitelist()
def get_pending_notifications(job_opening, stage):
	require_hr()
	pending = _pending(job_opening, stage)
	counts = {}
	for r in pending:
		counts[r.status] = counts.get(r.status, 0) + 1
	return success(data={"pending": len(pending), "by_status": counts})


@frappe.whitelist(methods=["POST"])
def notify_applicants(job_opening, stage):
	"""Send the status message to every applicant in this stage whose status
	changed since they were last notified. Safe to click again: nobody is
	notified twice for the same status."""
	require_hr()
	pending = _pending(job_opening, stage)
	if not pending:
		gdl_error("Nobody needs to be notified - every applicant has already been told their current status.")

	job_title = frappe.db.get_value("Job Opening", job_opening, "job_title")
	sent = 0
	for app in pending:
		applicant = frappe.db.get_value("Job Applicant", app.job_applicant, ["applicant_name", "email_id"], as_dict=True)
		if not applicant or not applicant.email_id:
			continue
		subject, body = MESSAGES[app.status]
		link = f"/applications/{app.name}"
		message = (
			f"<p>Hi {escape_html(applicant.applicant_name)},</p>"
			f"<p>{body.format(job=escape_html(job_title))}</p>"
			f'<p>You can see your application here: <a href="{get_url(link)}">{get_url(link)}</a></p>'
		)
		try:
			send_email_or_log(
				recipients=[applicant.email_id],
				subject=f"{subject} - {job_title}",
				message=message,
				log_fallback=f"status notification ({app.status}) for {applicant.email_id}, application {app.name}",
			)
		except Exception as e:
			gdl_log_error(f"Status notification failed for {applicant.email_id}", exc=e)
			continue
		notify_user(
			applicant.email_id,
			subject=f"{subject} - {job_title}",
			document_type="Job Application",
			document_name=app.name,
			link=link,
		)
		frappe.db.set_value("Job Application", app.name, "notified_status", app.status)
		log_action(
			action="Applicant notified",
			reference_doctype="Job Application",
			reference_name=app.name,
			new_value=app.status,
		)
		sent += 1

	return success(data={"notified": sent}, message=f"{sent} applicant(s) notified.")
