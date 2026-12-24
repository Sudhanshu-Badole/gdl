<template>
	<div>
		<div class="overflow-x-auto rounded-xl border border-gray-200">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gray-200 text-xs uppercase tracking-wide text-body">
					<tr>
						<th class="px-3 py-3 font-medium">Rank</th>
						<th class="px-3 py-3 font-medium">Name</th>
						<th v-if="data.test_required" class="px-3 py-3 font-medium">Test ({{ data.test_weight }}%)</th>
						<th class="px-3 py-3 font-medium">
							Consolidated panel score ({{ data.interview_weight }}%)
						</th>
						<th class="px-3 py-3 font-medium">
							Final score{{ data.test_required ? ` (${data.test_weight}% + ${data.interview_weight}%)` : "" }}
						</th>
					</tr>
				</thead>
				<tbody class="divide-y divide-gray-100">
					<tr v-for="r in data.rows" :key="r.session">
						<template v-if="r.visible === false">
							<td class="px-3 py-3 text-body">—</td>
							<td class="px-3 py-3 font-medium text-ink">{{ r.applicant_name }}</td>
							<td :colspan="data.test_required ? 3 : 2" class="px-3 py-3 text-xs text-body">
								Submit your own score for this candidate to see the result.
							</td>
						</template>
						<template v-else>
							<td class="px-3 py-3 text-body">{{ r.rank ?? "—" }}</td>
							<td class="px-3 py-3 font-medium text-ink">{{ r.applicant_name }}</td>
							<td v-if="data.test_required" class="px-3 py-3 text-body">{{ show(r.test_pct) }}</td>
							<td class="px-3 py-3 text-body">
								{{ show(r.interview_pct) }}
								<span class="ml-1 text-xs">({{ r.panelists_done }}/{{ r.panelists_total }} panelists)</span>
							</td>
							<td class="px-3 py-3 font-medium text-ink">
								<template v-if="r.state === 'Final'">{{ show(r.final_score) }}</template>
								<template v-else-if="r.state === 'Provisional'">
									{{ show(r.final_score) }}
									<span class="ml-1 rounded-full bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800">Provisional</span>
								</template>
								<span v-else class="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-semibold text-body">Pending</span>
							</td>
						</template>
					</tr>
					<tr v-if="!data.rows.length">
						<td :colspan="data.test_required ? 5 : 4" class="px-3 py-4 text-center text-body">No candidates to rank yet.</td>
					</tr>
				</tbody>
			</table>
		</div>
		<p class="mt-2 text-xs text-body">
			Scores are percentages. Final scores are ranked highest first once every panelist has submitted or declared a conflict;
			provisional scores are not ranked.
		</p>
		<p v-if="data.excluded && data.excluded.length" class="mt-1 text-xs text-body">
			Not ranked:
			<span v-for="(x, i) in data.excluded" :key="x.session">{{ i ? ", " : "" }}{{ x.applicant_name }} ({{ x.status }})</span>
		</p>
	</div>
</template>

<script setup>
defineProps({ data: { type: Object, required: true } });

// no rounding of the calculated score (client requirement) - the backend
// already trims float noise.
function show(v) {
	return v === null || v === undefined ? "—" : v;
}
</script>
