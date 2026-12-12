<template>
	<div v-if="loaded && !loadError">
		<!-- No test yet -->
		<div v-if="!exam" class="rounded-xl border border-gray-200 p-6">
			<h2 class="mb-1 font-semibold text-ink">Create a test</h2>
			<p class="mb-4 text-sm text-body">
				Once you publish, every shortlisted applicant is notified. Those who choose "I'll attend" join the candidate list automatically.
			</p>
			<ExamBuilderForm :job-opening="props.jobOpening" @saved="load" />
		</div>

		<!-- Draft: build questions, then publish -->
		<div v-else-if="exam.status === 'Draft'" class="space-y-6">
			<div class="rounded-xl border border-gray-200 p-6">
				<h2 class="mb-4 font-semibold text-ink">Test details</h2>
				<ExamBuilderForm :job-opening="props.jobOpening" :existing="exam" @saved="load" />
			</div>

			<div class="rounded-xl border border-gray-200 p-6">
				<div class="mb-4 flex items-center justify-between">
					<h2 class="font-semibold text-ink">Questions ({{ questions.length }})</h2>
					<div class="flex gap-2">
						<button
							type="button"
							class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50"
							@click="showBankPicker = !showBankPicker"
						>
							{{ showBankPicker ? "Close bank" : "+ Add from bank" }}
						</button>
						<button
							v-if="!addingQuestion"
							type="button"
							class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50"
							@click="addingQuestion = true"
						>
							+ Add question
						</button>
					</div>
				</div>

				<QuestionBankPicker v-if="showBankPicker" :exam="exam.name" class="mb-4" @assigned="onQuestionSaved" />

				<ExamQuestionForm
					v-if="addingQuestion"
					:exam="exam.name"
					class="mb-4"
					@saved="onQuestionSaved"
					@cancel="addingQuestion = false"
				/>

				<div class="space-y-3">
					<div v-for="q in questions" :key="q.name">
						<ExamQuestionForm
							v-if="editingQuestion === q.name"
							:exam="exam.name"
							:existing="q"
							@saved="onQuestionSaved"
							@cancel="editingQuestion = null"
						/>
						<div v-else class="flex items-start justify-between gap-3 rounded-md border border-gray-200 p-3">
							<div>
								<p class="text-xs font-semibold uppercase tracking-wide text-body">{{ q.question_type }} · {{ q.marks }} mark(s)</p>
								<p class="mt-1 text-sm text-ink">{{ q.question_text }}</p>
							</div>
							<div class="flex shrink-0 gap-2">
								<button type="button" class="text-xs font-medium text-brand-700 hover:underline" @click="editingQuestion = q.name">
									Edit
								</button>
								<button type="button" class="text-xs font-medium text-red-600 hover:underline" @click="removeQuestion(q.name)">
									Delete
								</button>
							</div>
						</div>
					</div>
				</div>

				<p v-if="questionError" class="mt-4 text-sm text-red-600">{{ questionError }}</p>
				<p v-if="publishError" class="mt-4 text-sm text-red-600">{{ publishError }}</p>
				<button
					type="button"
					:disabled="!questions.length || publishing"
					class="mt-4 rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
					@click="publish"
				>
					{{ publishing ? "Publishing..." : "Publish test" }}
				</button>
			</div>
		</div>

		<!-- Published: attempts + grading + advance -->
		<div v-else class="space-y-6">
			<div class="rounded-xl border border-gray-200 p-6">
				<template v-if="editingDetails">
					<h2 class="mb-4 font-semibold text-ink">Edit test details</h2>
					<ExamBuilderForm :job-opening="props.jobOpening" :existing="exam" show-cancel @saved="onDetailsSaved" @cancel="editingDetails = false" />
				</template>
				<template v-else>
					<div class="flex items-start justify-between">
						<div>
							<h2 class="font-semibold text-ink">{{ exam.title }}</h2>
							<dl class="mt-2 grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
								<div><dt class="inline text-body">Opens: </dt><dd class="inline text-ink">{{ formatDateTime(exam.opens_on) }}</dd></div>
								<div><dt class="inline text-body">Closes: </dt><dd class="inline text-ink">{{ formatDateTime(exam.closes_on) }}</dd></div>
								<div><dt class="inline text-body">Duration: </dt><dd class="inline text-ink">{{ exam.duration_minutes }} min</dd></div>
								<div><dt class="inline text-body">Pass marks: </dt><dd class="inline text-ink">{{ exam.pass_marks }} / {{ exam.total_marks }}</dd></div>
								<div><dt class="inline text-body">Mode: </dt><dd class="inline text-ink">{{ exam.delivery_mode || "Online" }}</dd></div>
								<div v-if="exam.question_format"><dt class="inline text-body">Question type: </dt><dd class="inline text-ink">{{ exam.question_format }}</dd></div>
								<div v-if="exam.venue" class="sm:col-span-2"><dt class="inline text-body">Venue: </dt><dd class="inline text-ink">{{ exam.venue }}</dd></div>
								<div v-if="exam.location_map_link" class="sm:col-span-2">
									<dt class="inline text-body">Map: </dt>
									<dd class="inline"><a :href="exam.location_map_link" target="_blank" rel="noopener" class="text-brand-700 hover:underline">Open in Google Maps</a></dd>
								</div>
							</dl>
							<p v-if="exam.instructions" class="mt-2 whitespace-pre-wrap text-sm text-body">{{ exam.instructions }}</p>
						</div>
						<div class="flex shrink-0 items-center gap-3">
							<span class="rounded-full bg-brand-100 px-3 py-1 text-xs font-semibold text-brand-700">Published</span>
							<button
								type="button"
								class="rounded-md border border-gray-200 px-3 py-1.5 text-sm font-medium text-ink hover:bg-gray-50"
								@click="editingDetails = true"
							>
								Edit
							</button>
						</div>
					</div>
					<div class="mt-4 flex flex-wrap items-center gap-3">
						<button
							type="button"
							:disabled="publishing"
							class="rounded-md border border-gray-200 px-3 py-2 text-sm font-medium text-ink hover:bg-gray-50 disabled:opacity-60"
							@click="publish"
						>
							{{ publishing ? "Sending..." : "Remind shortlisted applicants" }}
						</button>
						<span class="text-sm text-body">
							{{ awaitingResponse }} shortlisted applicant(s) haven't confirmed yet.
						</span>
					</div>
					<p class="mt-2 text-xs text-body">
						No manual invitations are needed: shortlisted applicants are notified when the test is published, and anyone who
						chooses "I'll attend" appears in the table below automatically.
					</p>
					<p v-if="publishMessage" class="mt-2 text-sm text-brand-700">{{ publishMessage }}</p>
					<p v-if="publishError" class="mt-2 text-sm text-red-600">{{ publishError }}</p>
				</template>
			</div>

			<div class="rounded-xl border border-gray-200 p-6">
				<h2 class="mb-4 font-semibold text-ink">Test candidates ({{ attempts.length }})</h2>
				<EmptyState
					v-if="!attempts.length"
					:icon="UsersIcon"
					title="No candidates yet"
					subtitle="Shortlisted applicants who choose &quot;I'll attend&quot; will appear here automatically."
				/>
				<div v-else class="overflow-x-auto rounded-xl border border-gray-200">
					<table class="w-full text-left text-sm">
						<thead class="border-b border-gray-200 text-xs uppercase tracking-wide text-body">
							<tr>
								<th class="px-4 py-3 font-medium">SL. No.</th>
								<th class="px-4 py-3 font-medium">Applicant</th>
								<th class="px-4 py-3 font-medium">CID</th>
								<th class="px-4 py-3 font-medium">Phone</th>
								<th class="px-4 py-3 font-medium">Status</th>
								<th class="px-4 py-3 font-medium">Attending</th>
								<th class="px-4 py-3 font-medium">Score</th>
								<th class="px-4 py-3 font-medium">Result</th>
								<th class="px-4 py-3 text-right font-medium">Action</th>
							</tr>
						</thead>
						<tbody class="divide-y divide-gray-100">
							<template v-for="(a, i) in attempts" :key="a.name">
								<tr>
									<td class="px-4 py-3 text-body">{{ i + 1 }}</td>
									<td class="px-4 py-3">
										<p class="font-medium text-ink">{{ a.applicant_name }}</p>
										<p class="text-xs text-body">{{ a.email_id }}</p>
									</td>
									<td class="px-4 py-3 text-body">{{ a.cid || "—" }}</td>
									<td class="px-4 py-3 text-body">{{ a.phone || "—" }}</td>
									<td class="px-4 py-3">
										<StatusPill :status="a.status" />
									</td>
									<td class="px-4 py-3 text-body">{{ a.attendance_response || "Pending" }}</td>
									<td class="px-4 py-3 text-body">{{ a.total_score ?? "—" }}</td>
									<td class="px-4 py-3 text-body">
										<span v-if="!a.is_fully_graded">Pending</span>
										<span v-else :class="a.is_pass ? 'text-brand-700' : 'text-red-600'">{{ a.is_pass ? "Pass" : "Fail" }}</span>
									</td>
									<td class="whitespace-nowrap px-4 py-3 text-right">
										<button
											v-if="a.has_pending_grading"
											type="button"
											class="mr-3 text-xs font-medium text-brand-700 hover:underline"
											@click="toggleGrading(a.name)"
										>
											{{ gradingFor === a.name ? "Hide grading" : "Grade" }}
										</button>
										<div v-if="a.status === 'Invited' || a.status === 'In Progress'" class="relative inline-block text-left">
											<button
												type="button"
												class="inline-flex items-center gap-1 rounded-md border border-gray-200 px-2.5 py-1 text-xs font-medium text-ink hover:bg-gray-50"
												@click.stop="toggleActions(a.name, $event)"
											>
												Action
												<span aria-hidden="true">&#9662;</span>
											</button>
											<div
												v-if="actionsFor === a.name"
												class="fixed z-50 w-36 rounded-md border border-gray-200 bg-white py-1 shadow-lg"
												:style="{ top: actionsPos.top + 'px', left: actionsPos.left + 'px' }"
												@click.stop
											>
												<button
													v-if="a.status === 'In Progress'"
													type="button"
													class="block w-full px-3 py-1.5 text-left text-xs text-ink hover:bg-gray-50"
													@click="actionsFor = null; closeCandidate(a)"
												>
													Close test
												</button>
												<button
													type="button"
													class="block w-full px-3 py-1.5 text-left text-xs text-red-600 hover:bg-gray-50"
													@click="actionsFor = null; markAbsent(a)"
												>
													Mark absent
												</button>
											</div>
										</div>
									</td>
								</tr>
								<tr v-if="gradingFor === a.name">
									<td colspan="9" class="px-4 pb-4">
										<ExamGradingForm :attempt="a.name" @saved="onGraded" @cancel="gradingFor = null" />
									</td>
								</tr>
							</template>
						</tbody>
					</table>
				</div>
				<p v-if="rowMessage" class="mt-3 text-sm text-brand-700">{{ rowMessage }}</p>
				<p v-if="rowError" class="mt-3 text-sm text-red-600">{{ rowError }}</p>
			</div>

			<div class="flex flex-wrap items-center gap-3 rounded-xl border border-gray-200 p-4">
				<span class="text-sm font-medium text-ink">Advance top</span>
				<input v-model.number="cutoff" type="number" min="1" class="w-20 rounded-md border border-gray-200 px-2 py-1.5 text-sm" />
				<span class="text-sm text-body">completed candidate(s) by score to Interview</span>
				<button
					type="button"
					:disabled="advancing"
					class="ml-auto rounded-md bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
					@click="advance"
				>
					Advance
				</button>
			</div>
			<p v-if="advanceMessage" class="text-sm text-brand-700">{{ advanceMessage }}</p>
			<p v-if="advanceError" class="text-sm text-red-600">{{ advanceError }}</p>
		</div>
	</div>

	<p v-else-if="loaded" class="text-sm text-red-600">{{ loadError }}</p>

	<div v-else class="space-y-3">
		<div v-for="i in 3" :key="i" class="h-10 animate-pulse rounded-md bg-gray-100"></div>
	</div>
</template>

<script setup>
import { confirmAction } from "../../lib/feedback";
import { ref, onMounted, onBeforeUnmount } from "vue";
import call from "../../lib/call";
import EmptyState from "../applicant/EmptyState.vue";
import StatusPill from "../applicant/StatusPill.vue";
import UsersIcon from "../icons/UsersIcon.vue";
import ExamBuilderForm from "./ExamBuilderForm.vue";
import ExamQuestionForm from "./ExamQuestionForm.vue";
import ExamGradingForm from "./ExamGradingForm.vue";
import QuestionBankPicker from "./QuestionBankPicker.vue";

const props = defineProps({
	jobOpening: { type: String, required: true },
});

const loaded = ref(false);
const loadError = ref("");
const exam = ref(null);
const questions = ref([]);
const attempts = ref([]);

const addingQuestion = ref(false);
const showBankPicker = ref(false);
const editingQuestion = ref(null);
const questionError = ref("");
const publishing = ref(false);
const publishError = ref("");
const publishMessage = ref("");

const gradingFor = ref(null);
const rowMessage = ref("");
const rowError = ref("");
const editingDetails = ref(false);
const awaitingResponse = ref(0);

const cutoff = ref(1);
const advancing = ref(false);
const advanceMessage = ref("");
const advanceError = ref("");

async function load() {
	loadError.value = "";
	try {
		const res = await call("gdl.api.hr_exam.get_exam", { job_opening: props.jobOpening });
		const data = res?.data;
		exam.value = data?.exam || null;
		questions.value = data?.questions || [];
		addingQuestion.value = false;
		editingQuestion.value = null;

		if (exam.value?.status === "Published") {
			await loadQueue();
		}
	} catch (err) {
		loadError.value = err.messages?.[0] || "Could not load test.";
	}
}

async function loadQueue() {
	try {
		const res = await call("gdl.api.hr_exam.get_exam_queue", { job_opening: props.jobOpening });
		attempts.value = res?.data?.attempts || [];
		awaitingResponse.value = res?.data?.awaiting_response || 0;
	} catch (err) {
		loadError.value = err.messages?.[0] || "Could not load test attempts.";
	}
}

onMounted(async () => {
	try {
		await load();
	} finally {
		loaded.value = true;
	}
});

function onQuestionSaved() {
	addingQuestion.value = false;
	editingQuestion.value = null;
	load();
}

async function removeQuestion(name) {
	if (!(await confirmAction({ title: "Delete this question?", message: "This removes the question from the test.", confirmText: "Delete", tone: "danger" }))) return;
	questionError.value = "";
	try {
		await call("gdl.api.hr_exam.delete_question", { name });
		await load();
	} catch (err) {
		questionError.value = err.messages?.[0] || "Could not remove question.";
	}
}

async function publish() {
	if (!(await confirmAction({ title: "Publish test?", message: "Every shortlisted applicant will be notified and asked to confirm attendance.", confirmText: "Publish", tone: "default" }))) return;
	publishing.value = true;
	publishError.value = "";
	publishMessage.value = "";
	try {
		const res = await call("gdl.api.hr_exam.publish_exam", { name: exam.value.name });
		if (res.success) {
			publishMessage.value = res.message;
			await load();
		} else {
			publishError.value = res.message || "Could not publish test.";
		}
	} catch (err) {
		publishError.value = err.messages?.[0] || "Could not publish test.";
	} finally {
		publishing.value = false;
	}
}

function toggleGrading(name) {
	gradingFor.value = gradingFor.value === name ? null : name;
}

async function onGraded() {
	gradingFor.value = null;
	await loadQueue();
}

async function onDetailsSaved() {
	editingDetails.value = false;
	await load();
}

const actionsFor = ref(null);
const actionsPos = ref({ top: 0, left: 0 });
// The menu is fixed-positioned (not absolute) so the table's horizontal
// scroll container can't clip it.
function toggleActions(name, event) {
	if (actionsFor.value === name) {
		actionsFor.value = null;
		return;
	}
	const rect = event.currentTarget.getBoundingClientRect();
	actionsPos.value = { top: rect.bottom + 4, left: Math.max(8, rect.right - 144) };
	actionsFor.value = name;
}
function closeActions() {
	actionsFor.value = null;
}
onMounted(() => {
	document.addEventListener("click", closeActions);
	window.addEventListener("scroll", closeActions, true);
});
onBeforeUnmount(() => {
	document.removeEventListener("click", closeActions);
	window.removeEventListener("scroll", closeActions, true);
});

async function markAbsent(a) {
	if (!(await confirmAction({ title: "Mark as absent?", message: `${a.applicant_name} will be marked as not attended.`, confirmText: "Mark absent", tone: "danger" }))) return;
	await rowAction("gdl.api.hr_exam.mark_attempt_absent", a.name, "Could not mark absent.");
}

async function closeCandidate(a) {
	if (!(await confirmAction({ title: "Close this candidate's test?", message: `${a.applicant_name}'s test will be submitted now and scored on what they've answered.`, confirmText: "Close test", tone: "danger" }))) return;
	await rowAction("gdl.api.hr_exam.close_attempt", a.name, "Could not close the test.");
}

async function rowAction(method, attempt, fallbackError) {
	rowMessage.value = "";
	rowError.value = "";
	try {
		const res = await call(method, { attempt });
		rowMessage.value = res.message;
		await loadQueue();
	} catch (err) {
		rowError.value = err.messages?.[0] || fallbackError;
	}
}

async function advance() {
	if (!(await confirmAction({ title: "Advance candidates?", message: "Candidates are moved to the next stage based on the cutoff.", confirmText: "Advance", tone: "default" }))) return;
	advancing.value = true;
	advanceMessage.value = "";
	advanceError.value = "";
	try {
		const res = await call("gdl.api.hr_exam.advance_from_exam", { job_opening: props.jobOpening, cutoff: cutoff.value });
		if (res.success) {
			advanceMessage.value = res.message;
			await loadQueue();
		} else {
			advanceError.value = res.message || "Could not advance candidates.";
		}
	} catch (err) {
		advanceError.value = err.messages?.[0] || "Could not advance candidates.";
	} finally {
		advancing.value = false;
	}
}

function formatDateTime(value) {
	if (!value) return "—";
	return new Date(value.replace(" ", "T")).toLocaleString("en-GB", {
		day: "numeric",
		month: "short",
		hour: "2-digit",
		minute: "2-digit",
	});
}
</script>
