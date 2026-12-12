<template>
	<div>
		<div class="flex items-start justify-between">
			<div>
				<h1 class="text-2xl font-bold text-ink">Question bank</h1>
				<p class="mt-1 text-sm text-body">A reusable pool of questions you can draw from when building any exam.</p>
			</div>
			<button
				type="button"
				class="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
				@click="showForm = !showForm; editing = null"
			>
				{{ showForm && !editing ? "Close" : "+ Add question" }}
			</button>
		</div>

		<div v-if="showForm" class="mt-4 rounded-md border border-gray-200 bg-gray-50 p-4">
			<QuestionBankItemForm :existing="editing" :categories="categories" @saved="onSaved" @cancel="showForm = false; editing = null" />
		</div>

		<div class="mt-6 rounded-md border border-gray-200 bg-gray-50 p-4">
			<h2 class="mb-2 text-sm font-semibold text-ink">Bulk upload from a document</h2>
			<p class="text-xs text-body">
				Write your questions in a table (Word .docx, Excel .xlsx or .csv) with a header row, then upload it here.
				Columns: <strong>question_type</strong> (MCQ, T/F or SAQ), <strong>question_text</strong>, <strong>marks</strong>,
				category, tags, option_a, option_b, option_c, option_d, <strong>correct_option</strong> (A-D; for T/F use A = True, B = False).
				To add an image to a question, edit it after uploading.
			</p>
			<div class="mt-2 flex flex-wrap items-center gap-3">
				<input type="file" accept=".docx,.xlsx,.csv" class="text-sm" @change="onFileChosen" />
				<button type="button" class="text-xs font-medium text-brand-700 hover:underline" @click="downloadTemplate">Download CSV template</button>
			</div>
			<p v-if="uploadResult" class="mt-2 text-sm text-brand-700">{{ uploadResult }}</p>
			<ul v-if="failedRows.length" class="mt-2 list-disc pl-5 text-sm text-red-600">
				<li v-for="r in failedRows" :key="r.row">Row {{ r.row }}: {{ r.error }}</li>
			</ul>
			<p v-if="uploadError" class="mt-2 text-sm text-red-600">{{ uploadError }}</p>
		</div>

		<div class="mt-6 flex flex-wrap items-center gap-3">
			<select v-model="filterType" class="rounded-md border border-gray-200 px-2 py-1.5 text-sm" @change="load">
				<option value="">Any type</option>
				<option value="Multiple Choice">Multiple Choice</option>
				<option value="True or False">True or False</option>
				<option value="Short Answer">Short Answer</option>
			</select>
			<select v-model="filterCategory" class="rounded-md border border-gray-200 px-2 py-1.5 text-sm" @change="load">
				<option value="">Any category</option>
				<option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
			</select>
			<input
				v-model="search"
				type="text"
				placeholder="Search question text or tags"
				class="rounded-md border border-gray-200 px-3 py-1.5 text-sm"
				@keyup.enter="load"
			/>
			<button type="button" class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50" @click="load">
				Search
			</button>
		</div>

		<div v-if="loaded && questions.length" class="mt-4 space-y-2">
			<div v-for="q in questions" :key="q.name" class="flex items-start justify-between gap-3 rounded-md border border-gray-200 p-3">
				<div>
					<p class="text-xs font-semibold uppercase tracking-wide text-body">
						{{ q.question_type }} · {{ q.marks }} mark(s)
						<template v-if="q.category"> · {{ q.category }}</template>
					</p>
					<p class="mt-1 text-sm text-ink">{{ q.question_text }}</p>
					<img v-if="q.image" :src="q.image" alt="" class="mt-2 max-h-20 rounded border border-gray-200" />
					<p v-if="q.tags" class="mt-1 text-xs text-body">Tags: {{ q.tags }}</p>
				</div>
				<div class="flex shrink-0 gap-2">
					<button type="button" class="text-xs font-medium text-brand-700 hover:underline" @click="edit(q)">Edit</button>
					<button type="button" class="text-xs font-medium text-red-600 hover:underline" @click="remove(q.name)">Delete</button>
				</div>
			</div>
		</div>
		<p v-else-if="loaded" class="mt-4 text-sm text-body">No questions in the bank yet.</p>
	</div>
</template>

<script setup>
import { confirmAction } from "../../lib/feedback";
import { ref, onMounted } from "vue";
import call from "../../lib/call";
import upload from "../../lib/upload";
import QuestionBankItemForm from "../../components/hr/QuestionBankItemForm.vue";

const questions = ref([]);
const categories = ref([]);
const filterType = ref("");
const filterCategory = ref("");
const search = ref("");
const loaded = ref(false);
const showForm = ref(false);
const editing = ref(null);
const uploadResult = ref("");
const uploadError = ref("");
const failedRows = ref([]);

async function load() {
	try {
		const res = await call("gdl.api.hr_question_bank.list_bank_questions", {
			question_type: filterType.value || undefined,
			category: filterCategory.value || undefined,
			search: search.value || undefined,
		});
		questions.value = res?.data || [];
	} finally {
		loaded.value = true;
	}
}

onMounted(async () => {
	try {
		const res = await call("gdl.api.hr_question_bank.list_vacancy_categories");
		categories.value = res?.data || [];
	} catch {
		// non-critical
	}
	await load();
});

function edit(q) {
	editing.value = q;
	showForm.value = true;
}

async function onSaved() {
	showForm.value = false;
	editing.value = null;
	await load();
}

async function remove(name) {
	if (!(await confirmAction({ title: "Delete this question?", message: "It will be removed from the Question Bank.", confirmText: "Delete", tone: "danger" }))) return;
	try {
		await call("gdl.api.hr_question_bank.delete_bank_question", { name });
		await load();
	} catch {
		// surfaced implicitly by the row simply staying in place
	}
}

async function onFileChosen(e) {
	const file = e.target.files[0];
	if (!file) return;
	uploadResult.value = "";
	uploadError.value = "";
	failedRows.value = [];
	try {
		const res = await upload("gdl.api.hr_question_bank.bulk_upload_bank_file", file);
		if (res.success) {
			uploadResult.value = res.message;
			failedRows.value = (res.data?.results || []).filter((r) => !r.success);
			await load();
		} else {
			uploadError.value = res.message || "Upload failed.";
		}
	} catch (err) {
		uploadError.value = err.messages?.[0] || "Upload failed.";
	} finally {
		e.target.value = "";
	}
}

function downloadTemplate() {
	const csv =
		"question_type,question_text,marks,category,tags,option_a,option_b,option_c,option_d,correct_option\n" +
		'MCQ,"Which gas do plants absorb?",1,,science,Oxygen,Carbon dioxide,Nitrogen,Helium,B\n' +
		"T/F,The sun is a star.,1,,,,,,,A\n" +
		'SAQ,"Explain crop rotation.",5,,,,,,,\n';
	const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
	const a = document.createElement("a");
	a.href = url;
	a.download = "question-bank-template.csv";
	a.click();
	URL.revokeObjectURL(url);
}
</script>
