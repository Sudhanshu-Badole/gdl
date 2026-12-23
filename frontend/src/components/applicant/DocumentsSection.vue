<template>
	<div id="documents-section" class="rounded-xl border border-gray-200 p-6">
		<h2 class="font-semibold text-ink">Documents</h2>
		<p class="mt-1 text-sm text-body">
			Upload your CV and any other supporting files. Your CID, Medical Certificate, and Security Clearance are
			uploaded above; your Academic Certificate and Experience Letter are uploaded in the Education and Work
			experience sections below.
		</p>

		<p v-if="!applicant.resume_attachment" class="mt-4 rounded-md bg-amber-50 px-4 py-2 text-sm text-amber-800">
			Upload your <strong>CV / Résumé</strong> to apply.
		</p>

		<div class="mt-4 space-y-3">
			<div v-for="doc in fixedDocs" :key="doc.method" class="flex items-center justify-between border-b border-gray-100 pb-3">
				<div>
					<p class="text-sm font-medium text-ink">
						{{ doc.label }} <span v-if="doc.required" class="text-red-600">*</span>
					</p>
					<a v-if="applicant[doc.field]" :href="applicant[doc.field]" target="_blank" class="text-xs font-medium text-brand-700 hover:underline">
						View uploaded file
					</a>
					<span v-else class="text-xs text-body">Not uploaded</span>
				</div>
				<div class="flex items-center gap-2">
					<span v-if="pendingFixed[doc.method]" class="max-w-[10rem] truncate text-xs text-body">{{ pendingFixed[doc.method].name }}</span>
					<label class="cursor-pointer rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50">
						{{ applicant[doc.field] ? "Replace" : "Upload" }}
						<input type="file" accept=".pdf,.jpg,.jpeg,.png,.docx" class="hidden" @change="(e) => pickFixed(e, doc.method)" />
					</label>
					<template v-if="pendingFixed[doc.method]">
						<button type="button" :disabled="savingFixed === doc.method" class="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60" @click="saveFixed(doc)">
							{{ savingFixed === doc.method ? "Saving..." : "Save" }}
						</button>
						<button type="button" :disabled="savingFixed === doc.method" class="text-xs font-medium text-body hover:underline" @click="delete pendingFixed[doc.method]">Cancel</button>
					</template>
				</div>
			</div>
		</div>
		<p v-if="fixedError" class="mt-2 text-xs text-red-600">{{ fixedError }}</p>
		<p class="mt-3 text-xs text-body">PDF, JPG, PNG, or DOCX - max 5MB each.</p>

		<h3 class="mb-3 mt-6 font-medium text-ink">Other Supporting Documents</h3>
		<p v-if="!applicant.gdl_other_documents?.length" class="text-sm text-body">No documents uploaded yet.</p>
		<div v-else class="mb-4 space-y-2">
			<div v-for="row in applicant.gdl_other_documents" :key="row.name" class="flex items-center justify-between border-b border-gray-100 pb-2">
				<a :href="row.attachment" target="_blank" class="text-sm font-medium text-brand-700 hover:underline">{{ row.document_type }}</a>
				<div class="flex items-center gap-3">
					<span class="rounded-full px-2 py-0.5 text-xs font-semibold" :class="otherStatusClass(row.status)">
						{{ !row.status || row.status === "Submitted" ? "Pending verification" : row.status }}
					</span>
					<button type="button" class="text-xs font-medium text-red-600 hover:underline" @click="removeOther(row.name)">Delete</button>
				</div>
			</div>
		</div>

		<form class="flex flex-wrap items-end gap-3" @submit.prevent="addOther">
			<div>
				<label class="mb-1 block text-xs text-body">Document type</label>
				<select v-model="otherType" class="rounded-md border border-gray-200 px-3 py-2 text-sm">
					<option v-for="t in OTHER_TYPE_PRESETS" :key="t" :value="t">{{ t }}</option>
				</select>
				<input
					v-if="otherType === 'Other'"
					v-model="otherTypeCustom"
					type="text"
					placeholder="Specify type"
					class="mt-2 block rounded-md border border-gray-200 px-3 py-2 text-sm"
				/>
			</div>
			<div>
				<label class="mb-1 block text-xs text-body">File (PDF, DOCX)</label>
				<input ref="otherFileInput" type="file" accept=".pdf,.jpg,.jpeg,.png,.docx" class="text-sm" required />
			</div>
			<button type="submit" :disabled="addingOther" class="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60">
				Upload
			</button>
		</form>
		<p v-if="otherError" class="mt-2 text-xs text-red-600">{{ otherError }}</p>
	</div>
</template>

<script setup>
import { confirmAction, notify } from "../../lib/feedback";
import { reactive, ref } from "vue";
import call from "../../lib/call";
import upload from "../../lib/upload";

const props = defineProps({
	applicant: { type: Object, required: true },
});
const emit = defineEmits(["changed"]);

const OTHER_TYPE_PRESETS = ["Cover Letter", "Reference Letter", "Certificate", "Other"];

const fixedDocs = [
	{ label: "Curriculum Vitae (CV)", field: "resume_attachment", method: "gdl.api.applicant.upload_cv", required: true },
];

const fixedError = ref("");
const otherType = ref(OTHER_TYPE_PRESETS[0]);
const otherTypeCustom = ref("");
const otherFileInput = ref(null);
const addingOther = ref(false);
const otherError = ref("");

const pendingFixed = reactive({});
const savingFixed = ref("");

function pickFixed(e, method) {
	const file = e.target.files[0];
	fixedError.value = "";
	if (file) pendingFixed[method] = file;
	e.target.value = "";
}

async function saveFixed(doc) {
	const file = pendingFixed[doc.method];
	if (!file) return;
	const resubmit = !!props.applicant[doc.field];
	savingFixed.value = doc.method;
	fixedError.value = "";
	try {
		const res = await upload(doc.method, file);
		if (res.success) {
			delete pendingFixed[doc.method];
			notify(resubmit ? "Document resubmitted successfully." : "Document uploaded successfully.");
			emit("changed");
		} else {
			fixedError.value = res.message || "Upload failed.";
		}
	} catch (err) {
		fixedError.value = err.messages?.[0] || "Upload failed.";
	} finally {
		savingFixed.value = "";
	}
}

async function addOther() {
	const file = otherFileInput.value?.files[0];
	if (!file) return;
	const documentType = otherType.value === "Other" ? otherTypeCustom.value.trim() || "Other" : otherType.value;

	addingOther.value = true;
	otherError.value = "";
	try {
		const res = await upload("gdl.api.applicant.add_other_document", file, { document_type: documentType });
		if (res.success) {
			otherFileInput.value.value = "";
			otherTypeCustom.value = "";
			notify("Document uploaded successfully.");
			emit("changed");
		} else {
			otherError.value = res.message || "Upload failed.";
		}
	} catch (err) {
		otherError.value = err.messages?.[0] || "Upload failed.";
	} finally {
		addingOther.value = false;
	}
}

function otherStatusClass(status) {
	return (
		{
			Verified: "bg-green-100 text-green-700",
			"Sent Back": "bg-red-100 text-red-700",
			Submitted: "bg-brand-100 text-brand-700",
		}[status] || "bg-gray-100 text-body"
	);
}

async function removeOther(rowName) {
	if (!(await confirmAction({ title: "Delete this document?", message: "", confirmText: "Delete", tone: "danger" }))) return;
	otherError.value = "";
	try {
		const res = await call("gdl.api.applicant.delete_other_document", { row_name: rowName });
		if (res.success) {
			emit("changed");
		} else {
			otherError.value = res.message || "Could not delete this document.";
		}
	} catch (err) {
		otherError.value = err.messages?.[0] || "Could not delete this document.";
	}
}
</script>
