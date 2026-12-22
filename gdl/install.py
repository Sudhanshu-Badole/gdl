import frappe


def after_install():
	"""Runs before fixtures are synced (see frappe.installer.install_app).

	The Department fixtures hang off ERPNext's root "All Departments" node.
	ERPNext normally creates it in the setup wizard; a site that skipped the
	wizard has no root, and the nested-set insert then crashes with
	"cannot unpack non-iterable NoneType object". Create it if missing.
	"""
	ensure_company()
	ensure_department_root()


def ensure_company(name="GreenDigital Limited", abbr="GDL"):
	"""The Department and Staffing Plan fixtures belong to this company.

	A site that has not been through the ERPNext setup wizard has no Company,
	and the fixtures then fail (Staffing Plan validation walks the Company
	tree). Create it with the same settings the GDL site uses.
	"""
	if frappe.db.exists("Company", name):
		return
	frappe.get_doc(
		{
			"doctype": "Company",
			"company_name": name,
			"abbr": abbr,
			"default_currency": "BTN",
			"country": "Bhutan",
			"create_chart_of_accounts_based_on": "Standard Template",
			"chart_of_accounts": "Standard",
		}
	).insert(ignore_permissions=True)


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
