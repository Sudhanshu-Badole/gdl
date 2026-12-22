import frappe

COMPANY = "GreenDigital Limited"


def after_install():
	"""Runs before fixtures are synced (see frappe.installer.install_app).

	The Department and Staffing Plan fixtures belong to the company
	"GreenDigital Limited", created by the ERPNext setup wizard (which also
	creates the root "All Departments" node, warehouse types, accounts...).
	Without it the fixtures crash deep inside ERPNext with obscure errors
	such as "cannot unpack non-iterable NoneType object", so fail early with
	a clear message instead.
	"""
	if not frappe.db.exists("Company", COMPANY):
		frappe.throw(
			f"Company '{COMPANY}' (abbreviation GDL) was not found. Complete the "
			"ERPNext setup wizard for this site with that company first, then "
			"run install-app gdl again."
		)
	ensure_department_root()
	refresh_job_offer_status_options()


def refresh_job_offer_status_options():
	"""Fixtures import Custom Fields before Property Setters, and each Custom
	Field import re-validates the whole doctype. A Job Offer status options
	override left by an earlier failed install (without "Draft") would make
	that validation fail, so bring it up to date first."""
	name = "Job Offer-status-options"
	value = "Awaiting Response\nAccepted\nRejected\nCancelled\nExpired\nDraft"
	if frappe.db.exists("Property Setter", name):
		frappe.db.set_value("Property Setter", name, "value", value)
		frappe.clear_cache(doctype="Job Offer")


def ensure_department_root():
	if frappe.db.exists("Department", "All Departments"):
		return
	frappe.get_doc(
		{
			"doctype": "Department",
			"department_name": "All Departments",
			"is_group": 1,
			"parent_department": "",
		}
	).insert(ignore_permissions=True, ignore_mandatory=True)
