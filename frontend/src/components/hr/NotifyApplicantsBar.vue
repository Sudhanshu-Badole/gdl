<template>
	<div
		v-if="pending > 0 || message"
		class="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-md border px-4 py-3"
		:class="pending > 0 ? 'border-amber-200 bg-amber-50' : 'border-gray-200 bg-gray-50'"
	>
		<div class="text-sm">
			<template v-if="pending > 0">
				<p class="font-medium text-ink">{{ pending }} applicant(s) haven't been told their status yet</p>
				<p class="text-xs text-body">
					{{ summary }}. Applicants are only notified when you click the button, so you can still change statuses first.
				</p>
			</template>
			<p v-else class="text-brand-700">{{ message }}</p>
		</div>
		<button
			v-if="pending > 0"
			type="button"
			:disabled="sending"
			class="rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
			@click="send"
		>
			{{ sending ? "Notifying..." : "Notify applicants" }}
		</button>
	</div>
	<p v-if="error" class="mb-3 text-sm text-red-600">{{ error }}</p>
</template>

<script setup>
import { ref, computed, onMounted, watch } from "vue";
import call from "../../lib/call";
import { confirmAction } from "../../lib/feedback";
import { displayStatus } from "../../utils/statusLabels";

const props = defineProps({
	jobOpening: { type: String, required: true },
	stage: { type: String, required: true },
	refreshKey: { type: Number, default: 0 },
});

const pending = ref(0);
const byStatus = ref({});
const sending = ref(false);
const message = ref("");
const error = ref("");

const summary = computed(() =>
	Object.entries(byStatus.value)
		.map(([status, n]) => `${n} ${displayStatus(status)}`)
		.join(", ")
);

async function load() {
	try {
		const res = await call("gdl.api.hr_notify.get_pending_notifications", { job_opening: props.jobOpening, stage: props.stage });
		pending.value = res?.data?.pending || 0;
		byStatus.value = res?.data?.by_status || {};
	} catch {
		pending.value = 0;
	}
}

async function send() {
	if (
		!(await confirmAction({
			title: "Notify applicants?",
			message: `${pending.value} applicant(s) will be emailed their current status (${summary.value}). This can't be undone.`,
			confirmText: "Notify applicants",
		}))
	)
		return;
	sending.value = true;
	error.value = "";
	message.value = "";
	try {
		const res = await call("gdl.api.hr_notify.notify_applicants", { job_opening: props.jobOpening, stage: props.stage });
		message.value = res.message;
		await load();
	} catch (err) {
		error.value = err.messages?.[0] || "Could not notify applicants.";
	} finally {
		sending.value = false;
	}
}

onMounted(load);
watch(() => props.refreshKey, load);
</script>
