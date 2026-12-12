<template>
	<div class="rounded-xl border border-gray-200 p-6">
		<h2 class="mb-1 font-semibold text-ink">Score review</h2>
		<p class="mb-4 text-xs text-body">
			Every candidate in one table: average score per criterion and each panel member's total. Listed in descending order of test score.
		</p>
		<EmptyState v-if="loaded && !grid.rows.length" :icon="UsersIcon" title="No candidates yet" subtitle="Scores appear here once candidates are interviewed." />
		<div v-else-if="loaded" class="overflow-x-auto rounded-xl border border-gray-200">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gray-200 text-xs uppercase tracking-wide text-body">
					<tr>
						<th class="px-3 py-3 font-medium">SL. No.</th>
						<th class="px-3 py-3 font-medium">Applicant</th>
						<th class="px-3 py-3 font-medium">Test score</th>
						<th class="px-3 py-3 font-medium">Attending</th>
						<th v-for="c in grid.criteria" :key="c.name" class="px-3 py-3 font-medium normal-case">
							<span class="block text-ink">{{ c.criterion_label }} <span class="text-body">(/{{ c.max_score }})</span></span>
							<span v-if="c.description" class="mt-0.5 block text-[11px] font-normal text-body">{{ c.description }}</span>
						</th>
						<th v-for="p in grid.panel" :key="p.user" class="px-3 py-3 font-medium normal-case">{{ p.full_name }}</th>
						<th class="px-3 py-3 font-medium">Average</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-100">
					<tr v-for="(r, i) in grid.rows" :key="r.session">
						<td class="px-3 py-3 text-body">{{ i + 1 }}</td>
						<td class="px-3 py-3 font-medium text-ink">{{ r.applicant_name }}</td>
						<td class="px-3 py-3 text-body">{{ r.test_score ?? "—" }}</td>
						<td class="px-3 py-3 text-xs text-body">{{ attendanceLabel(r) }}</td>
						<td v-for="c in grid.criteria" :key="c.name" class="px-3 py-3 text-body">{{ r.criterion_averages[c.name] ?? "—" }}</td>
						<td v-for="p in grid.panel" :key="p.user" class="px-3 py-3 text-body">{{ r.member_totals[p.user] ?? "—" }}</td>
						<td class="px-3 py-3 font-medium text-ink">{{ r.total_score ?? "—" }}</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script setup>
import { ref, onMounted, watch } from "vue";
import call from "../../lib/call";
import EmptyState from "../applicant/EmptyState.vue";
import UsersIcon from "../icons/UsersIcon.vue";

const props = defineProps({
	interview: { type: String, required: true },
	refreshKey: { type: Number, default: 0 },
});

const grid = ref({ criteria: [], panel: [], rows: [] });
const loaded = ref(false);

async function load() {
	try {
		const res = await call("gdl.api.hr_interview.get_scoring_grid", { interview: props.interview });
		grid.value = res?.data || grid.value;
	} finally {
		loaded.value = true;
	}
}

function attendanceLabel(r) {
	if (r.attendance_response === "Confirmed") return r.attendance_mode === "Remote" ? "Remote" : "Onsite";
	if (r.attendance_response === "Declined") return r.attendance_remarks ? `Can't attend: ${r.attendance_remarks}` : "Can't attend";
	return "Pending";
}

onMounted(load);
watch(() => props.refreshKey, load);
</script>
