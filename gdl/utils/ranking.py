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
