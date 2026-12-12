"""Question Bank (client feedback, Phase 2): a reusable pool of questions,
independent of any one Exam, that HR can draw from when building an exam -
either by hand-picking specific bank items or by pulling a random sample.

Assigning is copy-on-assign, not link/move: a bank item's fields are copied
into a brand new Exam Question row (via gdl.api.hr_exam.add_question, so the
sequencing/validation logic lives in exactly one place). The bank item itself
is untouched and stays available for reuse in any future exam.
"""

import random

import frappe

from gdl.api.hr import require_hr
from gdl.api.hr_exam import add_question
from gdl.api.response import success
from gdl.utils.exceptions import gdl_error
from gdl.utils.uploads import _validate_upload as validate_upload, save_upload

BANK_FIELDS = ("question_type", "question_text", "image", "category", "tags", "option_a", "option_b", "option_c", "option_d", "correct_option", "marks")


@frappe.whitelist()
def list_vacancy_categories():
	require_hr()
	return success(data=frappe.get_all("Vacancy Category", pluck="name", order_by="name asc"))


@frappe.whitelist()
def list_bank_questions(question_type=None, category=None, search=None):
	require_hr()

	filters = {}
	if question_type:
		filters["question_type"] = question_type
	if category:
		filters["category"] = category

	or_filters = None
	if search:
		like = f"%{search}%"
		or_filters = [["question_text", "like", like], ["tags", "like", like]]

	rows = frappe.get_all(
		"Question Bank Item",
		filters=filters,
		or_filters=or_filters,
		fields=["name", *BANK_FIELDS],
		order_by="creation desc",
	)
	return success(data=rows)


@frappe.whitelist(methods=["POST"])
def create_bank_question(question_type, question_text, marks, category=None, tags=None, option_a=None, option_b=None, option_c=None, option_d=None, correct_option=None):
	require_hr()

	if question_type == "True or False":
		option_a, option_b, option_c, option_d = "True", "False", None, None

	doc = frappe.get_doc(
		{
			"doctype": "Question Bank Item",
			"question_type": question_type,
			"question_text": question_text,
			"category": category,
			"tags": tags,
			"option_a": option_a,
			"option_b": option_b,
			"option_c": option_c,
			"option_d": option_d,
			"correct_option": correct_option,
			"marks": marks,
		}
	)
	doc.insert()
	return success(data=doc.as_dict(), message="Question added to bank.")


@frappe.whitelist(methods=["POST"])
def update_bank_question(name, **fields):
	require_hr()

	doc = frappe.get_doc("Question Bank Item", name)
	for field in BANK_FIELDS:
		if field in fields:
			doc.set(field, fields[field])
	doc.save()
	return success(data=doc.as_dict(), message="Question updated.")


@frappe.whitelist(methods=["POST"])
def delete_bank_question(name):
	require_hr()
	frappe.delete_doc("Question Bank Item", name)
	return success(message="Question removed from bank.")


IMAGE_EXTENSIONS = ["jpg", "jpeg", "png", "gif", "webp"]


@frappe.whitelist(methods=["POST"])
def upload_question_image(doctype, name):
	"""Attach an image to a Question Bank Item or a Draft test's Exam
	Question (multipart: `file`). Public file - applicants must be able to
	load it while sitting the test."""
	require_hr()
	if doctype not in ("Question Bank Item", "Exam Question"):
		gdl_error("Images can only be attached to questions.")
	doc = frappe.get_doc(doctype, name)
	if doctype == "Exam Question" and frappe.db.get_value("Exam", doc.exam, "status") != "Draft":
		gdl_error("Questions can only be edited while the test is a Draft.")
	url = save_upload(doc, "image", IMAGE_EXTENSIONS, max_size_mb=2, is_private=0)
	return success(data={"file_url": url}, message="Image uploaded.")


@frappe.whitelist(methods=["POST"])
def remove_question_image(doctype, name):
	require_hr()
	if doctype not in ("Question Bank Item", "Exam Question"):
		gdl_error("Images can only be attached to questions.")
	doc = frappe.get_doc(doctype, name)
	doc.image = None
	doc.save()
	return success(message="Image removed.")


QUESTION_TYPE_ALIASES = {
	"mcq": "Multiple Choice",
	"multiple choice": "Multiple Choice",
	"t/f": "True or False",
	"tf": "True or False",
	"true or false": "True or False",
	"true/false": "True or False",
	"saq": "Short Answer",
	"short answer": "Short Answer",
}
UPLOAD_COLUMNS = ["question_type", "question_text", "marks", "category", "tags", "option_a", "option_b", "option_c", "option_d", "correct_option"]


def _rows_from_table(table):
	"""table: list of lists, first row = headers. Header names are matched
	loosely (case/space/underscore-insensitive); unknown columns are ignored."""
	if not table:
		return []
	headers = [str(h or "").strip().lower().replace(" ", "_") for h in table[0]]
	rows = []
	for line in table[1:]:
		if not any(str(c or "").strip() for c in line):
			continue
		row = {}
		for header, cell in zip(headers, line):
			if header in UPLOAD_COLUMNS:
				row[header] = str(cell).strip() if cell is not None else ""
		rows.append(row)
	return rows


def _table_from_csv(content):
	import csv
	import io

	return list(csv.reader(io.StringIO(content.decode("utf-8-sig"))))


def _table_from_xlsx(content):
	import io

	import openpyxl

	workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
	sheet = workbook.active
	return [list(r) for r in sheet.iter_rows(values_only=True)]


def _table_from_docx(content):
	"""First table in a Word document. A .docx is a zip; the table is plain
	XML, so no extra dependency is needed."""
	import io
	import xml.etree.ElementTree as ET
	import zipfile

	ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
	with zipfile.ZipFile(io.BytesIO(content)) as z:
		root = ET.fromstring(z.read("word/document.xml"))
	table = root.find(".//w:tbl", ns)
	if table is None:
		gdl_error("No table found in the document. Put the questions in a table with a header row.")
	out = []
	for tr in table.findall("w:tr", ns):
		cells = []
		for tc in tr.findall("w:tc", ns):
			paras = ["".join(t.text or "" for t in p.iter(f"{{{ns['w']}}}t")) for p in tc.findall("w:p", ns)]
			cells.append("\n".join(p for p in paras if p).strip())
		out.append(cells)
	return out


@frappe.whitelist(methods=["POST"])
def bulk_upload_bank_file():
	"""Upload questions from a Word table, an Excel sheet, or a CSV (multipart:
	`file`). Columns: question_type (MCQ / T/F / SAQ or full names),
	question_text, marks, category, tags, option_a-d, correct_option."""
	require_hr()
	filename, content = validate_upload(["docx", "xlsx", "csv"], 5)
	ext = filename.rsplit(".", 1)[-1].lower()
	try:
		table = {"docx": _table_from_docx, "xlsx": _table_from_xlsx, "csv": _table_from_csv}[ext](content)
	except frappe.ValidationError:
		raise
	except Exception:
		gdl_error("Couldn't read that file. Check it follows the template.")
	rows = _rows_from_table(table)
	for row in rows:
		qt = (row.get("question_type") or "").strip()
		row["question_type"] = QUESTION_TYPE_ALIASES.get(qt.lower(), qt)
		if row.get("correct_option"):
			row["correct_option"] = row["correct_option"].strip().upper()[:1]
			if row["question_type"] == "True or False" and row["correct_option"] in ("T", "F"):
				row["correct_option"] = "A" if row["correct_option"] == "T" else "B"
	return bulk_upload_bank_questions(rows)


@frappe.whitelist(methods=["POST"])
def bulk_upload_bank_questions(rows):
	"""rows: a list of dicts, each shaped like create_bank_question's params.
	Inserts what it can and reports per-row success/failure rather than
	failing the whole batch on one bad row."""
	require_hr()

	if isinstance(rows, str):
		rows = frappe.parse_json(rows)
	if not rows:
		gdl_error("No rows to upload.")

	results = []
	added = 0
	valid_categories = frappe.get_all("Vacancy Category", pluck="name")
	for i, row in enumerate(rows):
		try:
			category = (row.get("category") or "").strip()
			if category and category not in valid_categories:
				raise ValueError(
					f"Unknown category '{category}'. Use one of: {', '.join(valid_categories) or '(none defined)'} - or leave it blank."
				)
			row["category"] = category or None
			question_type = row.get("question_type")
			question_text = row.get("question_text")
			marks = row.get("marks")
			if not question_type or not question_text or marks in (None, ""):
				raise ValueError("question_type, question_text, and marks are required.")

			option_a, option_b, option_c, option_d = row.get("option_a"), row.get("option_b"), row.get("option_c"), row.get("option_d")
			if question_type == "True or False":
				option_a, option_b, option_c, option_d = "True", "False", None, None

			frappe.get_doc(
				{
					"doctype": "Question Bank Item",
					"question_type": question_type,
					"question_text": question_text,
					"category": row.get("category"),
					"tags": row.get("tags"),
					"option_a": option_a,
					"option_b": option_b,
					"option_c": option_c,
					"option_d": option_d,
					"correct_option": row.get("correct_option"),
					"marks": marks,
				}
			).insert()
			added += 1
			results.append({"row": i + 1, "success": True})
		except Exception as e:
			results.append({"row": i + 1, "success": False, "error": str(e)})

	return success(data={"added": added, "results": results}, message=f"{added} of {len(rows)} question(s) added.")


@frappe.whitelist(methods=["POST"])
def assign_manual(exam, bank_question_names):
	require_hr()

	if isinstance(bank_question_names, str):
		bank_question_names = frappe.parse_json(bank_question_names)
	if not bank_question_names:
		gdl_error("Select at least one question to assign.")

	added = 0
	for name in bank_question_names:
		item = frappe.get_doc("Question Bank Item", name)
		add_question(
			exam=exam,
			question_type=item.question_type,
			question_text=item.question_text,
			marks=item.marks,
			option_a=item.option_a,
			option_b=item.option_b,
			option_c=item.option_c,
			option_d=item.option_d,
			correct_option=item.correct_option,
			image=item.image,
		)
		added += 1

	return success(data={"added": added}, message=f"{added} question(s) assigned from the bank.")


@frappe.whitelist(methods=["POST"])
def assign_random_sample(exam, count, question_type=None, category=None):
	require_hr()

	count = frappe.utils.cint(count)
	if count < 1:
		gdl_error("Enter how many questions to sample.")

	filters = {}
	if question_type:
		filters["question_type"] = question_type
	if category:
		filters["category"] = category

	candidates = frappe.get_all("Question Bank Item", filters=filters, pluck="name")
	if not candidates:
		gdl_error("No matching questions found in the bank.")

	sample = random.sample(candidates, min(count, len(candidates)))
	return assign_manual(exam, sample)
