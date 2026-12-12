import re

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import validate_email_address
from frappe.utils.verified_command import verify_request

from gdl.api.response import success
from gdl.utils.exceptions import gdl_error
from gdl.utils.logger import get_logger
from gdl.utils.vacancies import list_open_vacancies, list_vacancies
from gdl.utils.verification import check_verification_code, send_verification_email

logger = get_logger("api.public")

APPLICANT_ROLE = "Applicant Portal User"
PHONE_RE = re.compile(r"^\+?[0-9 ()-]{7,20}$")
# No CID format has been confirmed by the client yet - this is a
# conservative placeholder (alphanumeric, 5-20 chars) pending the real
# format, not a real validation of Bhutanese CID structure.
CID_RE = re.compile(r"^[A-Za-z0-9]{5,20}$")
HOME_VACANCIES_LIMIT = 6


@frappe.whitelist(allow_guest=True)
def get_home_vacancies():
	"""Featured openings for the Vue public home page (gdl/frontend).

	Fetches the full open list (not just a limited query) so the hero/CTA
	"N open positions" count reflects the true total, not just the featured
	subset shown on the card grid.
	"""
	all_open = list_open_vacancies()
	return success(data={"total": len(all_open), "vacancies": all_open[:HOME_VACANCIES_LIMIT]})


@frappe.whitelist(allow_guest=True)
def get_open_vacancies(include_recent=0):
	"""Vacancy listing for the Vue /jobs page (gdl/frontend). include_recent
	unions in vacancies that closed/filled within the last 90 days, for the
	"include recently closed or filled positions" checkbox."""
	return success(data=list_vacancies(include_recent=frappe.utils.cint(include_recent)))


@frappe.whitelist(allow_guest=True, methods=["POST"])
def register_applicant(full_name, email, phone, password, cid_number):
	"""Applicant self-registration. Deliberately has no `role` parameter -
	the only role this can ever grant is Applicant Portal User, hardcoded
	below. HR/Panel accounts cannot be created through this or any other
	guest-accessible endpoint.
	"""
	full_name = (full_name or "").strip()
	email = (email or "").strip().lower()
	phone = (phone or "").strip()
	password = password or ""
	cid_number = (cid_number or "").strip()

	_validate_registration_input(full_name, email, phone, password, cid_number)

	existing = frappe.db.get_value("User", email, ["enabled", "gdl_email_verified"], as_dict=True)
	if existing and (existing.enabled or existing.gdl_email_verified):
		gdl_error("An account with this email already exists")
	if existing and not _is_pending_applicant(email):
		gdl_error("An account with this email already exists")
	if existing:
		# Registered earlier but never verified - let them start over
		# (new details/password + fresh code) instead of locking the email.
		return _reregister_unverified(email, full_name, phone, password, cid_number)
	# Client feedback (Phase 1): one applicant account per CID, regardless of
	# which email it's registered under. The DB-level unique index on
	# gdl_cid_number (setup_custom_fields.py) is the real backstop; this is
	# just a friendlier pre-check than letting the insert below throw a raw
	# DuplicateEntryError.
	if frappe.db.exists("Job Applicant", {"gdl_cid_number": cid_number, "email_id": ["!=", email]}):
		gdl_error("An account with this CID number already exists")

	name_parts = full_name.split(" ", 1)
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": name_parts[0],
			"last_name": name_parts[1] if len(name_parts) > 1 else None,
			"phone": phone,
			# Activated only once the emailed code/link is confirmed.
			"enabled": 0,
			"user_type": "Website User",
			"new_password": password,
			"send_welcome_email": 0,
			"roles": [{"role": APPLICANT_ROLE}],
		}
	)
	user.flags.ignore_permissions = True
	# We already enforce our own policy (8+ chars, upper+lower) above; skip
	# Frappe's system-wide zxcvbn strength check so submission behaviour
	# matches exactly what the registration form promises the applicant.
	user.flags.ignore_password_policy = True
	user.insert()

	if not frappe.db.exists("Job Applicant", {"email_id": email}):
		applicant = frappe.get_doc(
			{
				"doctype": "Job Applicant",
				"applicant_name": full_name,
				"email_id": email,
				"phone_number": phone,
				"gdl_cid_number": cid_number,
				"status": "Open",
			}
		)
		applicant.flags.ignore_permissions = True
		applicant.insert()
		# Document.set_user_and_timestamp() always forces owner = the acting
		# session user on insert (Guest, for this whole request) - setting
		# "owner" in the dict above is silently overwritten. Fix it up after
		# the fact so the if_owner Custom DocPerm grant for Applicant Portal
		# User actually scopes to this applicant's own record.
		frappe.db.set_value("Job Applicant", applicant.name, "owner", email)

	send_verification_email(email, full_name)
	logger.info(f"applicant registered: {email}")

	return success(
		data={"email": email, "verification_required": True},
		message="Registration almost complete. Enter the verification code we emailed you.",
	)


def _reregister_unverified(email, full_name, phone, password, cid_number):
	if frappe.db.exists("Job Applicant", {"gdl_cid_number": cid_number, "email_id": ["!=", email]}):
		gdl_error("An account with this CID number already exists")
	user = frappe.get_doc("User", email)
	name_parts = full_name.split(" ", 1)
	user.first_name = name_parts[0]
	user.last_name = name_parts[1] if len(name_parts) > 1 else None
	user.phone = phone
	user.new_password = password
	user.flags.ignore_permissions = True
	user.flags.ignore_password_policy = True
	user.save()
	applicant = frappe.db.get_value("Job Applicant", {"email_id": email})
	if applicant:
		frappe.db.set_value(
			"Job Applicant",
			applicant,
			{"applicant_name": full_name, "phone_number": phone, "gdl_cid_number": cid_number},
		)
	send_verification_email(email, full_name)
	return success(
		data={"email": email, "verification_required": True},
		message="Registration almost complete. Enter the verification code we emailed you.",
	)


def _is_pending_applicant(email):
	"""A registered-but-unverified applicant: disabled, unverified, and holding
	no role other than Applicant Portal User. Keeps this guest-reachable flow
	from ever touching (or activating) a disabled HR/Panel/staff account."""
	user = frappe.db.get_value("User", email, ["enabled", "gdl_email_verified"], as_dict=True)
	if not user or user.enabled or user.gdl_email_verified:
		return False
	roles = set(frappe.get_all("Has Role", filters={"parent": email}, pluck="role"))
	return roles == {APPLICANT_ROLE}


def _activate_user(email):
	frappe.db.set_value("User", email, {"enabled": 1, "gdl_email_verified": 1})


@frappe.whitelist(allow_guest=True, methods=["POST"])
def verify_email_code(email, code):
	"""Confirm the emailed 6-digit code and activate the account."""
	email = (email or "").strip().lower()
	if not _is_pending_applicant(email) or not check_verification_code(email, code):
		gdl_error("That code is incorrect or has expired. Request a new one.")
	_activate_user(email)
	frappe.db.commit()
	return success(message="Email verified. You can now sign in.")


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def resend_verification_code(email):
	email = (email or "").strip().lower()
	user = frappe.db.get_value("User", email, ["full_name", "enabled", "gdl_email_verified"], as_dict=True)
	# Same response whether or not the account exists/needs it - no probing.
	if user and _is_pending_applicant(email):
		send_verification_email(email, user.full_name)
	return success(message="If this account is awaiting verification, a new code has been emailed.")


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def request_password_reset(email):
	"""Forgot-password: emails Frappe's own signed reset link. Generic response
	either way so the form can't be used to discover registered emails."""
	email = (email or "").strip().lower()
	user = frappe.db.get_value("User", email, ["enabled", "user_type"], as_dict=True)
	if user and user.enabled and frappe.db.exists("Has Role", {"parent": email, "role": APPLICANT_ROLE}):
		try:
			user_doc = frappe.get_doc("User", email)
			user_doc.validate_reset_password()
			link = user_doc._reset_password(send_email=True)
			logger.info(f"password reset link generated for {email}: {link}")
		except Exception:
			logger.exception("password reset email failed")
			frappe.clear_last_message()
	return success(message="If an account exists for that email, a password reset link has been sent.")


@frappe.whitelist(allow_guest=True)
def verify_applicant_email():
	if not verify_request():
		return

	email = frappe.form_dict.get("email")
	if email and frappe.db.exists("User", email):
		_activate_user(email)
		frappe.db.commit()
		frappe.respond_as_web_page(
			"Email Verified", "Your email has been verified. You can now sign in.", indicator_color="green"
		)
	else:
		frappe.respond_as_web_page(
			"Invalid Link", "This verification link is invalid.", indicator_color="red"
		)


@frappe.whitelist(allow_guest=True)
def get_vacancy_detail(name):
	"""Full payload for the public vacancy detail page (Vue /jobs/:name).

	Guest-accessible: get_all (not get_list) since Guest has no Job Opening
	DocPerm - same reasoning as the home page's vacancy query. Filters on
	publish=1 only (not status="Open"), matching the old get_vacancy_extras
	this replaces, so a shared link to a since-closed vacancy doesn't
	dead-end.
	"""
	fields = [
		"name",
		"job_title",
		"department",
		"gdl_vacancy_category",
		"gdl_job_type",
		"gdl_number_of_positions",
		"closes_on",
		"posted_on",
		"description",
		"gdl_eligibility_requirements",
		"gdl_min_experience_years",
		"gdl_degree_required",
		"gdl_min_degree_score",
		"gdl_experienced_vacancy",
	]
	# Deliberately does NOT include gdl_terms_of_reference - client feedback
	# (Phase 3) restricts TOR to applicants once Shortlisted (see
	# gdl.api.applicant.get_terms_of_reference) and to Panel Members, never
	# to the public/guest-accessible vacancy page.
	opening = frappe.get_all(
		"Job Opening", filters={"name": name, "publish": 1}, fields=fields, limit_page_length=1
	)
	if not opening:
		return success(data=None)

	opening = opening[0]
	opening["gdl_required_documents"] = frappe.get_all(
		"Job Opening Required Document",
		filters={"parent": name},
		fields=["document_label"],
		order_by="idx",
		pluck="document_label",
	)
	opening["custom_required_qualifications"] = frappe.get_all(
		"Job Opening Required Qualification",
		filters={"parent": name},
		fields=["qualification_level", "accepted_majors"],
		order_by="idx",
	)
	return success(data=opening)


def _validate_registration_input(full_name, email, phone, password, cid_number):
	if not full_name:
		gdl_error("Full name is required")

	validate_email_address(email, throw=True)

	if not PHONE_RE.match(phone):
		gdl_error("Enter a valid phone number")

	if not CID_RE.match(cid_number):
		gdl_error("Enter a valid CID / National ID number")

	if len(password) < 8:
		gdl_error("Password must be at least 8 characters long")
	if not re.search(r"[a-z]", password) or not re.search(r"[A-Z]", password):
		gdl_error("Password must contain both uppercase and lowercase letters")
