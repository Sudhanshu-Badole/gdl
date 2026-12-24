<template>
	<div v-if="loaded && detail">
		<h1 class="text-2xl font-bold text-ink">{{ detail.job_opening.job_title }}</h1>
		<p class="text-sm text-body">{{ detail.application.name }}</p>
		<div class="mt-2">
			<StatusPill :status="detail.application.status" />
		</div>

		<div class="mt-6 grid gap-6 lg:grid-cols-3">
			<div class="space-y-6 lg:col-span-2">
				<div class="rounded-xl border border-gray-200 p-6">
					<h2 class="mb-2 font-semibold text-ink">Test</h2>
					<template v-if="detail.exam_schedule">
						<p class="text-sm text-ink">{{ detail.exam_schedule.exam_title }}</p>
						<p class="text-sm text-body">Status: {{ detail.exam_schedule.pending_confirmation ? "Awaiting your confirmation" : detail.exam_schedule.status }}</p>
						<p v-if="detail.exam_schedule.status !== 'Submitted' && detail.exam_schedule.status !== 'Not Attended'" class="mt-2 text-sm text-body">
							Opens: {{ fmtDateTime(detail.exam_schedule.opens_on) }}<br />
							Closes: {{ fmtDateTime(detail.exam_schedule.closes_on) }}
							<template v-if="detail.exam_schedule.duration_minutes"> · {{ detail.exam_schedule.duration_minutes }} minutes</template>
						</p>
						<p class="mt-1 text-sm text-ink">
							<span class="font-medium">Mode:</span> {{ detail.exam_schedule.delivery_mode || "Online" }}
							<template v-if="detail.exam_schedule.question_format"> &middot; <span class="font-medium">Questions:</span> {{ detail.exam_schedule.question_format }}</template>
						</p>
						<p v-if="detail.exam_schedule.location_map_link" class="mt-1 text-sm">
							<a :href="detail.exam_schedule.location_map_link" target="_blank" rel="noopener" class="font-medium text-brand-700 hover:underline">View venue on Google Maps</a>
						</p>
						<p v-if="detail.exam_schedule.venue" class="mt-1 whitespace-pre-line text-sm text-ink">
							<span class="font-medium">Venue:</span> {{ detail.exam_schedule.venue }}
						</p>
						<div v-if="detail.exam_schedule.instructions && detail.exam_schedule.status !== 'Submitted' && detail.exam_schedule.status !== 'Not Attended'" class="mt-3 rounded-md bg-gray-50 p-3">
							<p class="text-xs font-semibold uppercase tracking-wide text-body">Test instructions</p>
							<p class="mt-1 whitespace-pre-wrap text-sm text-ink">{{ detail.exam_schedule.instructions }}</p>
						</div>
						<router-link
							v-if="!detail.exam_schedule.pending_confirmation && (detail.exam_schedule.status === 'Invited' || detail.exam_schedule.status === 'In Progress')"
							:to="`/exams/${detail.exam_schedule.attempt}`"
							class="mt-3 inline-block rounded-md bg-brand-600 px-5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
						>
							{{ detail.exam_schedule.status === "In Progress" ? "Resume test" : "Take test" }}
						</router-link>
						<p v-else-if="detail.exam_schedule.total_score != null" class="mt-2 text-sm">
							Score: {{ detail.exam_schedule.total_score }} ·
							<span :class="detail.exam_schedule.is_pass ? 'text-brand-700' : 'text-red-600'">
								{{ detail.exam_schedule.is_pass ? "Pass" : "Fail" }}
							</span>
						</p>
						<p v-else-if="detail.exam_schedule.status === 'Submitted'" class="mt-2 text-sm text-body">Awaiting results.</p>
						<p v-if="detail.exam_schedule.pending_confirmation" class="mt-3 text-sm text-ink">
							You've been shortlisted. Please confirm whether you'll attend this test.
						</p>
						<div v-if="detail.exam_schedule.status === 'Invited' && detail.exam_schedule.attendance_response === 'Pending'" class="mt-3 flex gap-3">
							<button type="button" class="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700" @click="respondToExamAttendance('Confirmed')">
								I'll attend
							</button>
							<button type="button" class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50" @click="respondToExamAttendance('Declined')">
								Can't attend
							</button>
						</div>
						<p v-else-if="detail.exam_schedule.attendance_response && detail.exam_schedule.attendance_response !== 'Pending'" class="mt-2 text-xs text-body">
							Attendance: {{ detail.exam_schedule.attendance_response }}
						</p>
						<p v-if="examAttendanceError" class="mt-2 text-sm text-red-600">{{ examAttendanceError }}</p>
					</template>
					<p v-else class="text-sm text-body">Not scheduled yet.</p>
				</div>
				<div class="rounded-xl border border-gray-200 p-6">
					<h2 class="mb-2 font-semibold text-ink">Interview</h2>
					<template v-if="detail.interview_schedule">
						<p class="text-sm text-ink">{{ detail.interview_schedule.interview_title }}</p>
						<p class="text-sm text-body">Status: {{ detail.interview_schedule.status }}</p>
						<p class="mt-2 text-sm text-body">
							When: {{ fmtDateTime(detail.interview_schedule.scheduled_on) }}
							<template v-if="detail.interview_schedule.venue_or_link">
								<br />Where: {{ detail.interview_schedule.venue_or_link }}
							</template>
						</p>
						<a
							v-if="detail.interview_schedule.location_map_link"
							:href="detail.interview_schedule.location_map_link"
							target="_blank"
							class="mt-1 inline-block text-sm font-medium text-brand-700 hover:underline"
						>
							Get directions
						</a>
						<p v-if="detail.interview_schedule.total_score != null" class="mt-2 text-sm text-ink">
							Score: {{ detail.interview_schedule.total_score }}
						</p>
						<div v-if="detail.interview_schedule.status === 'Invited' && detail.interview_schedule.attendance_response === 'Pending'" class="mt-3">
							<p class="mb-2 text-sm text-ink">Will you attend this interview?</p>
							<div class="flex flex-wrap gap-3">
								<button type="button" class="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700" @click="respondToInterviewAttendance('Confirmed', 'Remote')">
									I will attend remotely
								</button>
								<button type="button" class="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700" @click="respondToInterviewAttendance('Confirmed', 'Onsite')">
									I will attend (onsite)
								</button>
								<button type="button" class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50" @click="showCantAttend = !showCantAttend">
									I can't attend
								</button>
							</div>
							<div v-if="showCantAttend" class="mt-3 space-y-2">
								<label class="block text-sm font-medium text-ink">Reason (and any dates you could make instead)</label>
								<textarea
									v-model="cantAttendRemarks"
									rows="3"
									placeholder="e.g. I'm travelling on that date but free any day after the 20th."
									class="w-full rounded-md border border-gray-200 px-3 py-2 text-sm"
								></textarea>
								<button type="button" class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-semibold text-ink hover:bg-gray-50" @click="respondToInterviewAttendance('Declined', null, cantAttendRemarks)">
									Send
								</button>
							</div>
						</div>
						<p v-else-if="detail.interview_schedule.attendance_response && detail.interview_schedule.attendance_response !== 'Pending'" class="mt-2 text-xs text-body">
							<template v-if="detail.interview_schedule.attendance_response === 'Confirmed'">
								Attendance: {{ detail.interview_schedule.attendance_mode === "Remote" ? "Attending remotely" : "Attending onsite" }}
							</template>
							<template v-else>
								Attendance: Can't attend<template v-if="detail.interview_schedule.attendance_remarks"> - "{{ detail.interview_schedule.attendance_remarks }}"</template>
							</template>
						</p>
						<p v-if="interviewAttendanceError" class="mt-2 text-sm text-red-600">{{ interviewAttendanceError }}</p>
					</template>
					<p v-else class="text-sm text-body">Not scheduled yet.</p>
				</div>
				<div class="rounded-xl border border-gray-200 p-6">
					<h2 class="mb-2 font-semibold text-ink">Offer &amp; Appointment</h2>
					<template v-if="detail.offer">
						<p class="text-sm text-ink">{{ detail.offer.designation }}</p>
						<p class="text-sm text-body">Status: {{ detail.offer.status }}</p>
						<p v-if="detail.offer.salary" class="mt-2 whitespace-pre-line text-sm text-body">TFMR: {{ detail.offer.salary }}</p>
						<p v-if="detail.offer.joining_date" class="text-sm text-body">Joining date: {{ detail.offer.joining_date }}</p>
						<p v-if="detail.offer.status === 'Awaiting Response' && detail.offer.response_deadline" class="text-sm text-body">
							Respond by: {{ detail.offer.response_deadline }}
						</p>
						<div v-if="detail.offer.status === 'Awaiting Response'" class="mt-3 flex gap-3">
							<button type="button" class="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white hover:bg-brand-700" @click="respondToOffer('Accepted')">
								Accept offer
							</button>
							<button type="button" class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50" @click="respondToOffer('Rejected')">
								Decline offer
							</button>
						</div>
						<p v-if="offerError" class="mt-2 text-sm text-red-600">{{ offerError }}</p>
						<a
							v-if="detail.offer.appointment_letter"
							:href="`/api/method/frappe.utils.print_format.download_pdf?doctype=Appointment%20Letter&name=${encodeURIComponent(detail.offer.appointment_letter)}`"
							target="_blank"
							class="mt-3 inline-block text-sm font-medium text-brand-700 hover:underline"
						>
							Download appointment letter
						</a>
					</template>
					<p v-else class="text-sm text-body">No offer issued yet.</p>
				</div>
			</div>

			<div class="space-y-6">
				<div v-if="detail.terms_of_reference" class="rounded-xl border border-gray-200 p-6">
					<h2 class="mb-2 font-semibold text-ink">Terms of Reference</h2>
					<a
						:href="detail.terms_of_reference.file_url"
						target="_blank"
						class="inline-block text-sm font-medium text-brand-700 hover:underline"
					>
						{{ detail.terms_of_reference.filename }}
					</a>
				</div>
				<div class="rounded-xl border border-gray-200 p-6">
					<h2 class="mb-2 font-semibold text-ink">Cover Letter</h2>
					<p class="text-sm text-body">{{ detail.application.cover_letter || "(none provided)" }}</p>
				</div>
				<router-link to="/applications" class="inline-block text-sm font-medium text-brand-700 hover:underline">
					← Back to My Applications
				</router-link>
			</div>
		</div>
	</div>

	<p v-else-if="loaded" class="text-sm text-body">{{ error || "Application not found." }}</p>

	<div v-else class="space-y-4">
		<div class="h-8 w-64 animate-pulse rounded bg-gray-100"></div>
		<div class="h-32 animate-pulse rounded-xl bg-gray-100"></div>
	</div>
</template>

<script setup>
import { confirmAction } from "../../lib/feedback";
import { ref, onMounted } from "vue";
import call from "../../lib/call";
import StatusPill from "../../components/applicant/StatusPill.vue";

const props = defineProps({
	name: { type: String, required: true },
});

const detail = ref(null);
const loaded = ref(false);
const error = ref("");
const offerError = ref("");
const examAttendanceError = ref("");
const interviewAttendanceError = ref("");

async function load() {
	try {
		const res = await call("gdl.api.applicant.get_application_detail", { name: props.name });
		if (res.success) {
			detail.value = res.data;
		} else {
			error.value = res.message;
		}
	} catch (err) {
		error.value = err.messages?.[0] || "Application not found.";
	} finally {
		loaded.value = true;
	}
}

onMounted(load);

async function respondToOffer(response) {
	if (!(await confirmAction({ title: "Confirm your response", message: "Your response to the offer is final once submitted.", confirmText: "Submit response", tone: "default" }))) return;
	offerError.value = "";
	try {
		await call("gdl.api.applicant.respond_to_offer", { job_offer: detail.value.offer.job_offer, response });
		await load();
	} catch (err) {
		offerError.value = err.messages?.[0] || "Could not record your response.";
	}
}

async function respondToExamAttendance(response) {
	examAttendanceError.value = "";
	try {
		if (detail.value.exam_schedule.pending_confirmation) {
			await call("gdl.api.applicant.confirm_exam_attendance_for_application", {
				job_application: detail.value.application.name,
				response,
			});
		} else {
			await call("gdl.api.applicant.confirm_exam_attendance", { attempt: detail.value.exam_schedule.attempt, response });
		}
		await load();
	} catch (err) {
		examAttendanceError.value = err.messages?.[0] || "Could not record your response.";
	}
}

function fmtDateTime(value) {
	if (!value) return "";
	return new Date(String(value).replace(" ", "T")).toLocaleString("en-GB", {
		day: "numeric",
		month: "short",
		year: "numeric",
		hour: "2-digit",
		minute: "2-digit",
	});
}

const showCantAttend = ref(false);
const cantAttendRemarks = ref("");

async function respondToInterviewAttendance(response, mode = null, remarks = null) {
	interviewAttendanceError.value = "";
	try {
		await call("gdl.api.applicant.confirm_interview_attendance", {
			session: detail.value.interview_schedule.session,
			response,
			mode,
			remarks,
		});
		showCantAttend.value = false;
		await load();
	} catch (err) {
		interviewAttendanceError.value = err.messages?.[0] || "Could not record your response.";
	}
}
</script>
