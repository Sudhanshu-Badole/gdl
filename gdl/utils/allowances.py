"""Offer-letter allowances (client feedback Nov 2026, #9).

Rates are configured per position: Designation > Offer Allowances. A
designation with none of its own falls back to Recruitment Settings >
Default Allowances. When an offer is created the resolved rows are copied
onto the Job Offer (custom_allowances), so a later config change never
rewrites an offer that was already sent. The printed letter shows allowance
*types* only - percentages/amounts stay on the offer record for HR/payroll.
"""

import frappe

ROW_FIELDS = ("allowance_type", "percentage", "amount")


def _rows(parent, parenttype, parentfield):
	return frappe.get_all(
		"Allowance Rate",
		filters={"parent": parent, "parenttype": parenttype, "parentfield": parentfield},
		fields=list(ROW_FIELDS),
		order_by="idx asc",
	)


def allowances_for(designation):
	"""Allowance rows that apply to `designation` (own rows, else defaults)."""
	rows = _rows(designation, "Designation", "custom_offer_allowances") if designation else []
	if rows:
		return rows
	return _rows("Recruitment Settings", "Recruitment Settings", "default_allowances")
