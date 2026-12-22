"""Jinja helpers for GDL print formats."""

import base64
import mimetypes

import frappe


def image_data_uri(file_url):
	"""Return an Attach/Attach Image file as a data: URI, or "" if missing.

	Print formats are rendered to PDF by wkhtmltopdf, which fetches images over
	HTTP - that fails for private files (no session in emails/background jobs)
	and when the site host isn't reachable from the server. Embedding the bytes
	avoids both."""
	if not file_url:
		return ""
	try:
		name = frappe.db.get_value("File", {"file_url": file_url}, "name")
		if not name:
			return ""
		content = frappe.get_doc("File", name).get_content()
		if isinstance(content, str):
			content = content.encode()
		mime = mimetypes.guess_type(file_url)[0] or "image/png"
		return f"data:{mime};base64,{base64.b64encode(content).decode()}"
	except FileNotFoundError:
		# File record exists but the file is gone from disk - print without it.
		return ""
	except Exception:
		frappe.log_error(f"image_data_uri failed for {file_url}")
		return ""
