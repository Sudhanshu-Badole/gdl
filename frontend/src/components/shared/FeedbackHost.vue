<template>
	<Teleport to="body">
		<div class="pointer-events-none fixed right-4 top-4 z-[100] flex w-80 max-w-[calc(100vw-2rem)] flex-col gap-2">
			<div
				v-for="t in feedback.toasts"
				:key="t.id"
				role="status"
				class="pointer-events-auto flex items-start gap-3 rounded-lg border px-4 py-3 text-sm shadow-lg"
				:class="t.type === 'error' ? 'border-red-200 bg-red-50 text-red-800' : 'border-brand-200 bg-brand-50 text-brand-800'"
			>
				<span class="flex-1">{{ t.message }}</span>
				<button type="button" class="text-lg leading-none opacity-60 hover:opacity-100" aria-label="Dismiss" @click="dismissToast(t.id)">&times;</button>
			</div>
		</div>

		<div v-if="feedback.dialog" class="fixed inset-0 z-[110] flex items-center justify-center bg-black/40 p-4" @keydown.esc="resolveDialog(false)">
			<div role="alertdialog" aria-modal="true" class="w-full max-w-md rounded-xl bg-white p-6 shadow-xl">
				<h2 class="text-lg font-bold text-ink">{{ feedback.dialog.title }}</h2>
				<p v-if="feedback.dialog.message" class="mt-2 text-sm text-body">{{ feedback.dialog.message }}</p>
				<div class="mt-6 flex justify-end gap-3">
					<button type="button" class="rounded-md border border-gray-300 px-4 py-2 text-sm font-medium text-ink hover:bg-gray-50" @click="resolveDialog(false)">
						{{ feedback.dialog.cancelText }}
					</button>
					<button
						ref="confirmBtn"
						type="button"
						class="rounded-md px-4 py-2 text-sm font-semibold text-white"
						:class="feedback.dialog.tone === 'danger' ? 'bg-red-600 hover:bg-red-700' : 'bg-brand-600 hover:bg-brand-700'"
						@click="resolveDialog(true)"
					>
						{{ feedback.dialog.confirmText }}
					</button>
				</div>
			</div>
		</div>
	</Teleport>
</template>

<script setup>
import { feedback, dismissToast, resolveDialog } from "../../lib/feedback";
</script>
