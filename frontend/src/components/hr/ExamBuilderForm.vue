<template>
	<form class="space-y-4" @submit.prevent="save">
		<div>
			<label class="mb-1 block text-sm font-medium text-ink">Title</label>
			<input v-model="form.title" type="text" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm" />
		</div>
		<div>
			<label class="mb-1 block text-sm font-medium text-ink">Test instructions</label>
			<textarea v-model="form.instructions" rows="4" placeholder="Rules, materials allowed, how the test works..." class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm"></textarea>
			<p class="mt-1 text-xs text-body">Applicants see these on their application and before they begin the test.</p>
		</div>
		<div class="grid gap-4 sm:grid-cols-2">
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Test mode</label>
				<select v-model="form.delivery_mode" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm">
					<option value="Online">Online</option>
					<option value="Onsite">Onsite</option>
				</select>
			</div>
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Question type</label>
				<select v-model="form.question_format" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm">
					<option value="">Not specified</option>
					<option value="MCQ">MCQ</option>
					<option value="Short Answer">Short answer</option>
					<option value="Subject Related">Subject related</option>
				</select>
			</div>
		</div>
		<div v-if="form.delivery_mode === 'Onsite'" class="space-y-4">
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Venue / location</label>
				<textarea v-model="form.venue" rows="2" placeholder="e.g. GDL Head Office, Conference Room 2, Thimphu" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm"></textarea>
			</div>
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Google Map link</label>
				<input v-model="form.location_map_link" type="url" placeholder="https://maps.google.com/..." class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm" />
				<p class="mt-1 text-xs text-body">Shown to applicants with the test schedule so they can find the venue.</p>
			</div>
		</div>
		<div class="grid gap-4 sm:grid-cols-3">
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Duration (minutes)</label>
				<input v-model.number="form.duration_minutes" type="number" min="1" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm" />
			</div>
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Test opening (date &amp; time)</label>
				<input v-model="form.opens_on" type="datetime-local" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm" />
			</div>
			<div>
				<label class="mb-1 block text-sm font-medium text-ink">Test closing (date &amp; time)</label>
				<input v-model="form.closes_on" type="datetime-local" class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm" />
			</div>
		</div>
		<div>
			<label class="mb-1 block text-sm font-medium text-ink">Pass marks</label>
			<input v-model.number="form.pass_marks" type="number" min="0" step="0.5" class="w-full max-w-[10rem] rounded-md border border-gray-200 px-3 py-2 text-sm" />
		</div>

		<p v-if="error" class="text-sm text-red-600">{{ error }}</p>
		<p v-if="message" class="text-sm text-brand-700">{{ message }}</p>

		<button
			type="submit"
			:disabled="saving"
			class="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
		>
			{{ existing ? "Save test details" : "Create test" }}
		</button>
		<button
			v-if="showCancel"
			type="button"
			class="ml-2 rounded-md border border-gray-200 px-4 py-2 text-sm font-medium text-ink hover:bg-gray-50"
			@click="$emit('cancel')"
		>
			Cancel
		</button>
	</form>
</template>

<script setup>
import { ref } from "vue";
import call from "../../lib/call";

const props = defineProps({
	jobOpening: { type: String, default: "" },
	existing: { type: Object, default: null },
	showCancel: { type: Boolean, default: false },
});
const emit = defineEmits(["saved", "cancel"]);

function toLocalInput(value) {
	if (!value) return "";
	return value.slice(0, 16).replace(" ", "T");
}

function toBackend(value) {
	if (!value) return null;
	return value.length === 16 ? `${value.replace("T", " ")}:00` : value.replace("T", " ");
}

function initialForm() {
	if (props.existing) {
		return {
			title: props.existing.title,
			instructions: props.existing.instructions || "",
			delivery_mode: props.existing.delivery_mode || "Online",
			venue: props.existing.venue || "",
			location_map_link: props.existing.location_map_link || "",
			question_format: props.existing.question_format || "",
			duration_minutes: props.existing.duration_minutes,
			opens_on: toLocalInput(props.existing.opens_on),
			closes_on: toLocalInput(props.existing.closes_on),
			pass_marks: props.existing.pass_marks,
		};
	}
	return { title: "", instructions: "", delivery_mode: "Online", venue: "", location_map_link: "", question_format: "", duration_minutes: 60, opens_on: "", closes_on: "", pass_marks: 0 };
}

const form = ref(initialForm());
const saving = ref(false);
const error = ref("");
const message = ref("");

async function save() {
	saving.value = true;
	error.value = "";
	message.value = "";
	try {
		const payload = { ...form.value, opens_on: toBackend(form.value.opens_on), closes_on: toBackend(form.value.closes_on) };
		const method = props.existing ? "gdl.api.hr_exam.update_exam" : "gdl.api.hr_exam.create_exam";
		const args = props.existing ? { name: props.existing.name, ...payload } : { job_opening: props.jobOpening, ...payload };
		const res = await call(method, args);
		if (res.success) {
			message.value = res.message;
			emit("saved");
		} else {
			error.value = res.message || "Could not save test.";
		}
	} catch (err) {
		error.value = err.messages?.[0] || "Could not save test.";
	} finally {
		saving.value = false;
	}
}
</script>
