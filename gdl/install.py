import frappe


def after_install():
	"""Runs before fixtures are synced (see frappe.installer.install_app).

	The Department fixtures hang off ERPNext's root "All Departments" node.
	ERPNext normally creates it in the setup wizard; a site that skipped the
	wizard has no root, and the nested-set insert then crashes with
	"cannot unpack non-iterable NoneType object". Create it if missing.
	"""
	ensure_department_root()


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
