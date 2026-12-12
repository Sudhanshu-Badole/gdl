import frappe

# Mirrors the wording the offer letter used to hard-code (communication
# allowance Nu. 1,500; corporate 23%, project 15%, fixed 60% of TFMR) so
# nothing changes for existing positions until HR edits the rates.
DEFAULTS = [
	{"allowance_type": "Communication Allowance", "amount": 1500},
	{"allowance_type": "Corporate Allowance", "percentage": 23},
	{"allowance_type": "Project Allowance", "percentage": 15},
	{"allowance_type": "Fixed Allowance", "percentage": 60},
]


def execute():
	settings = frappe.get_doc("Recruitment Settings")
	if settings.get("default_allowances"):
		return
	for row in DEFAULTS:
		settings.append("default_allowances", row)
	settings.flags.ignore_permissions = True
	settings.save()
