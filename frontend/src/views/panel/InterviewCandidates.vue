<template>
	<div v-if="loaded && data">
		<router-link to="/panel/dashboard" class="text-sm text-body hover:text-brand-700">← Your assignments</router-link>

		<h1 class="mt-3 text-2xl font-bold text-ink">{{ data.interview.job_title }}</h1>
		<p class="text-sm text-body">
			{{ data.interview.title }} &middot; {{ formatDateTime(data.interview.scheduled_on) }}
			<template v-if="data.interview.venue_or_link"> &middot; {{ data.interview.venue_or_link }}</template>
		</p>
		<p class="mt-2 text-xs text-body">
			Score every candidate in this one table. Once you submit a candidate you can see how the other panel members scored them.
			<template v-if="data.interview.score_entry_mode !== 'Panel Self Entry'">
				Scores for this interview are entered by HR, so the table is read-only.
			</template>
		</p>

		<section v-if="sheet && sheet.available" class="mt-6">
			<h2 class="mb-2 text-sm font-semibold text-ink">Interview evaluation and applicant scoring sheet</h2>
			<ScoreSheetTable :data="sheet" />
		</section>

		<h2 v-if="sheet && sheet.available" class="mb-2 mt-8 text-sm font-semibold text-ink">Applicant evaluation and interview entry</h2>
		<div class="mt-6 overflow-x-auto rounded-xl border border-gray-200">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gray-200 text-xs uppercase tracking-wide text-body">
					<tr>
						<th class="px-3 py-3 font-medium">SL. No.</th>
						<th class="px-3 py-3 font-medium">Applicant</th>
						<th class="px-3 py-3 font-medium">CID copy</th>
						<th class="px-3 py-3 font-medium">Educational certificate</th>
						<th class="px-3 py-3 font-medium">Experience certificate</th>
						<th class="px-3 py-3 font-medium">Test score</th>
						<th class="px-3 py-3 font-medium">Attending</th>
						<th v-for="c in data.criteria" :key="c.name" class="min-w-[8rem] px-3 py-3 font-medium normal-case">
							<span class="block text-ink">{{ c.criterion_label }} <span class="text-body">(/{{ c.max_score }})</span></span>
							<span v-if="c.description" class="mt-0.5 block text-[11px] font-normal text-body">{{ c.description }}</span>
						</th>
						<th class="px-3 py-3 font-medium">Total</th>
						<th class="px-3 py-3 text-right font-medium">Action</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-100">
					<template v-for="(r, i) in data.rows" :key="r.session">
						<tr>
							<td class="px-3 py-3 text-body">{{ i + 1 }}</td>
							<td class="px-3 py-3">
								<p class="font-medium text-ink">{{ r.applicant_name }}</p>
								<p class="text-xs text-body">{{ formatDateTime(r.scheduled_on) }}</p>
							</td>
							<td v-for="d in docCols" :key="d.field" class="px-3 py-3">
								<a v-if="r.documents && r.documents[d.field]" :href="r.documents[d.field]" target="_blank" class="text-xs font-medium text-brand-700 hover:underline">View</a>
								<span v-else class="text-xs text-body">—</span>
							</td>
							<td class="px-3 py-3 text-body">{{ r.test_score ?? "—" }}</td>
							<td class="px-3 py-3 text-xs text-body">{{ attendanceLabel(r) }}</td>
							<template v-if="r.conflict === true">
								<td :colspan="data.criteria.length + 1" class="px-3 py-3 text-xs text-amber-800">You declared a conflict of interest for this candidate.</td>
							</template>
							<template v-else-if="r.conflict === null">
								<td :colspan="data.criteria.length + 1" class="px-3 py-3 text-xs text-body">Confirm you have no conflict of interest to score this candidate.</td>
							</template>
							<template v-else>
								<td v-for="c in data.criteria" :key="c.name" class="px-3 py-3">
									<input
										v-if="r.editable"
										v-model.number="drafts[r.session][c.name]"
										type="number"
										min="0"
										:max="c.max_score"
										step="0.5"
										class="w-20 rounded-md border border-gray-200 px-2 py-1 text-sm"
									/>
									<span v-else class="text-ink">{{ r.scores[c.name] ?? "—" }}</span>
								</td>
								<td class="px-3 py-3 font-medium text-ink">{{ r.editable ? draftTotal(r) : (r.total_score ?? "—") }}</td>
							</template>
							<td class="whitespace-nowrap px-3 py-3 text-right">
								<template v-if="r.editable">
									<button type="button" :disabled="busy === r.session" class="mr-3 text-xs font-medium text-brand-700 hover:underline" @click="save(r, false)">
										Save draft
									</button>
									<button type="button" :disabled="busy === r.session" class="text-xs font-semibold text-brand-700 hover:underline" @click="save(r, true)">
										Submit
									</button>
								</template>
								<template v-else>
									<span v-if="r.submitted" class="mr-3 rounded-full bg-brand-100 px-2 py-0.5 text-xs font-semibold text-brand-700">Scored</span>
									<router-link
										v-if="r.conflict === null || (r.conflict === false && !r.submitted)"
										:to="{ path: `/panel/sessions/${r.session}`, query: { interview: props.interview } }"
										class="text-xs font-medium text-brand-700 hover:underline"
									>
										{{ r.conflict === null ? "Confirm & open" : "Open" }}
									</router-link>
									<button v-if="r.others && r.others.length" type="button" class="text-xs font-medium text-brand-700 hover:underline" @click="toggleOthers(r.session)">
										{{ openOthers === r.session ? "Hide panel scores" : "Panel scores" }}
									</button>
								</template>
							</td>
						</tr>
						<tr v-if="openOthers === r.session">
							<td :colspan="data.criteria.length + 9" class="bg-gray-50 px-3 pb-4 pt-2">
								<p class="mb-2 text-xs font-semibold uppercase tracking-wide text-body">Other panel members' scores - {{ r.applicant_name }}</p>
								<table class="w-full text-left text-xs">
									<thead class="text-body">
										<tr>
											<th class="py-1 pr-3 font-medium">Panel member</th>
											<th v-for="c in data.criteria" :key="c.name" class="py-1 pr-3 font-medium">{{ c.criterion_label }}</th>
											<th class="py-1 pr-3 font-medium">Total</th>
										</tr>
									</thead>
									<tbody>
										<tr v-for="o in r.others" :key="o.panel_member" class="border-t border-gray-200">
											<td class="py-1 pr-3 text-ink">{{ o.full_name }}</td>
											<td v-for="c in data.criteria" :key="c.name" class="py-1 pr-3">{{ scoreOf(o, c.name) }}</td>
											<td class="py-1 pr-3 font-medium text-ink">{{ o.total_score }}</td>
										</tr>
									</tbody>
								</table>
							</td>
						</tr>
					</template>
				</tbody>
			</table>
		</div>
		<p v-if="message" class="mt-3 text-sm text-brand-700">{{ message }}</p>
		<p v-if="saveError" class="mt-3 text-sm text-red-600">{{ saveError }}</p>
	</div>

	<p v-else-if="loaded" class="text-sm text-red-600">{{ error }}</p>

	<div v-else class="space-y-3">
		<div class="h-6 w-48 animate-pulse rounded bg-gray-100"></div>
		<div class="h-16 animate-pulse rounded-xl bg-gray-100"></div>
	</div>
</template>

<script setup>
import { confirmAction } from "../../lib/feedback";
import { reactive, ref, onMounted } from "vue";
import call from "../../lib/call";
import ScoreSheetTable from "../../components/shared/ScoreSheetTable.vue";

const props = defineProps({
	interview: { type: String, required: true },
});

const data = ref(null);
const loaded = ref(false);
const error = ref("");
const drafts = reactive({});
const busy = ref("");
const message = ref("");
const saveError = ref("");
const openOthers = ref("");
const sheet = ref(null);
const docCols = [
	{ field: "gdl_national_id" },
	{ field: "gdl_academic_certificate" },
	{ field: "gdl_experience_letter" },
];

async function loadSheet() {
	try {
		const res = await call("gdl.api.panel.get_consolidated_scores", { interview: props.interview });
		sheet.value = res.success ? res.data : null;
	} catch {
		sheet.value = null;
	}
}

async function load() {
	try {
		const res = await call("gdl.api.panel.get_scoring_grid", { interview: props.interview });
		if (res.success) {
			data.value = res.data;
			for (const r of res.data.rows) {
				drafts[r.session] = {};
				for (const c of res.data.criteria) drafts[r.session][c.name] = r.scores[c.name] ?? null;
			}
		} else {
			error.value = res.message || "Could not load candidates.";
		}
	} catch (err) {
		error.value = err.messages?.[0] || "Could not load candidates.";
	} finally {
		loaded.value = true;
	}
	await loadSheet();
}

onMounted(load);

function draftTotal(r) {
	return Object.values(drafts[r.session] || {}).reduce((sum, v) => sum + (Number(v) || 0), 0);
}

function scoreOf(other, criterion) {
	const row = other.scores.find((s) => s.criterion === criterion);
	return row ? row.score_given : "—";
}

function toggleOthers(session) {
	openOthers.value = openOthers.value === session ? "" : session;
}

function attendanceLabel(r) {
	if (r.attendance_response === "Confirmed") return r.attendance_mode === "Remote" ? "Remote" : "Onsite";
	if (r.attendance_response === "Declined") return r.attendance_remarks ? `Can't attend: ${r.attendance_remarks}` : "Can't attend";
	return "Pending";
}

async function save(r, submit) {
	if (submit) {
		const missing = data.value.criteria.filter((c) => drafts[r.session][c.name] === null || drafts[r.session][c.name] === "");
		if (missing.length) {
			saveError.value = `Enter a score for every criterion before submitting ${r.applicant_name}.`;
			return;
		}
		if (!(await confirmAction({ title: `Submit scores for ${r.applicant_name}?`, message: "Once submitted you cannot change them.", confirmText: "Submit scores" }))) return;
	}
	busy.value = r.session;
	message.value = "";
	saveError.value = "";
	try {
		const criterion_scores = data.value.criteria.map((c) => ({
			criterion: c.name,
			max_score: c.max_score,
			score_given: Math.min(Number(drafts[r.session][c.name]) || 0, c.max_score),
		}));
		const res = await call("gdl.api.panel.save_scorecard", {
			session: r.session,
			criterion_scores: JSON.stringify(criterion_scores),
			submit: submit ? 1 : 0,
		});
		message.value = res.message;
		await load();
	} catch (err) {
		saveError.value = err.messages?.[0] || "Could not save scores.";
	} finally {
		busy.value = "";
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
