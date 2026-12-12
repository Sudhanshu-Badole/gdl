import hashlib
import secrets

import frappe
from frappe.utils.verified_command import get_signed_params

from gdl.utils.notifications import send_email_or_log


CODE_TTL_SECONDS = 15 * 60
MAX_CODE_ATTEMPTS = 5


def _hash_code(email, code):
	return hashlib.sha256(f"{email}:{code}:{frappe.local.site}".encode()).hexdigest()


def issue_verification_code(email):
	"""6-digit one-time code. Stored hashed on the User (not in the cache -
	Frappe's cache gets flushed by unrelated background jobs, which silently
	invalidated codes within seconds)."""
	code = f"{secrets.randbelow(1000000):06d}"
	frappe.db.set_value(
		"User",
		email,
		{
			"custom_email_code_hash": _hash_code(email, code),
			"custom_email_code_expires": frappe.utils.add_to_date(frappe.utils.now_datetime(), seconds=CODE_TTL_SECONDS),
			"custom_email_code_attempts": 0,
		},
		update_modified=False,
	)
	return code


def check_verification_code(email, code):
	"""True if `code` matches the live code for `email` (consumed on success).
	Locks the code out after MAX_CODE_ATTEMPTS wrong guesses. Commits the
	attempt counter itself, since the caller raises (and rolls back) on failure."""
	row = frappe.db.get_value(
		"User",
		email,
		["custom_email_code_hash", "custom_email_code_expires", "custom_email_code_attempts"],
		as_dict=True,
	)
	if not row or not row.custom_email_code_hash or not row.custom_email_code_expires:
		return False
	if frappe.utils.now_datetime() > frappe.utils.get_datetime(row.custom_email_code_expires):
		return False
	if (row.custom_email_code_attempts or 0) >= MAX_CODE_ATTEMPTS:
		return False
	if secrets.compare_digest(row.custom_email_code_hash, _hash_code(email, (code or "").strip())):
		frappe.db.set_value(
			"User",
			email,
			{"custom_email_code_hash": None, "custom_email_code_expires": None, "custom_email_code_attempts": 0},
			update_modified=False,
		)
		return True
	frappe.db.set_value(
		"User",
		email,
		"custom_email_code_attempts",
		(row.custom_email_code_attempts or 0) + 1,
		update_modified=False,
	)
	frappe.db.commit()
	return False


def send_verification_email(email, full_name):
	"""Email a one-time verification code plus a signed fallback link (Task 2.2).
	The link uses Frappe's own HMAC-signed-URL primitive
	(frappe.utils.verified_command) rather than a hand-rolled token scheme.
	"""
	verify_url = build_verify_url(email)
	code = issue_verification_code(email)

	send_email_or_log(
		recipients=[email],
		subject="Verify your GDL e-Recruitment account",
		message=f"""
			<p>Hi {frappe.utils.escape_html(full_name)},</p>
			<p>Thanks for registering. Your verification code is:</p>
			<p style="font-size:24px;font-weight:bold;letter-spacing:4px">{code}</p>
			<p>Enter it on the verification page (valid for 15 minutes), or
			<a href="{verify_url}">click here to verify your email</a>.</p>
		""",
		log_fallback=f"verification code for {email}: {code} / link: {verify_url}",
	)


def build_verify_url(email):
	"""Test/debug helper - build the same signed URL send_verification_email() emails."""
	params = get_signed_params({"email": email})
	return frappe.utils.get_url(f"/api/method/gdl.api.public.verify_applicant_email?{params}")
