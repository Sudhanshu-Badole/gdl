import frappe

OLD = "Gdl"
NEW = "e-Recruitment"


def execute():
	"""Frappe v16 builds the desk home tile from app_title, so the tile used to
	read "Gdl". Rename it to "e-Recruitment" (display label only - the doctype
	module is still "Gdl"). Safe to re-run and if the new tile already exists."""
	if not frappe.db.exists("Desktop Icon", OLD):
		return
	if frappe.db.exists("Desktop Icon", NEW) and NEW.lower() != OLD.lower():
		frappe.delete_doc("Desktop Icon", OLD, ignore_permissions=True, force=True)
	else:
		frappe.rename_doc("Desktop Icon", OLD, NEW, force=True)
		frappe.db.set_value("Desktop Icon", NEW, "label", NEW)
	frappe.clear_cache()
