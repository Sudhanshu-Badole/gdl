// Shared, system-wide feedback: toasts for save/submit outcomes and a
// promise-based confirmation dialog (replaces ad-hoc window.confirm and the
// per-screen inline success strings). Rendered by components/shared/FeedbackHost.vue.
import { reactive } from "vue";

export const feedback = reactive({ toasts: [], dialog: null });

let nextId = 1;

export function notify(message, type = "success", timeout = 4500) {
	if (!message) return;
	// Server messages can carry HTML tags - show them as plain text.
	const text = String(message).replace(/<[^>]*>/g, "").trim();
	if (!text) return;
	if (feedback.toasts.some((t) => t.message === text && t.type === type)) return;
	const id = nextId++;
	feedback.toasts.push({ id, message: text, type });
	setTimeout(() => dismissToast(id), timeout);
}

export function dismissToast(id) {
	feedback.toasts = feedback.toasts.filter((t) => t.id !== id);
}

/**
 * Ask the user to confirm before an irreversible / outward-facing action.
 * Resolves true on confirm, false on cancel.
 *   if (!(await confirmAction({ title: "Publish test?", message: "...", confirmText: "Publish" }))) return;
 */
export function confirmAction({ title = "Are you sure?", message = "", confirmText = "Confirm", cancelText = "Cancel", tone = "default" } = {}) {
	return new Promise((resolve) => {
		feedback.dialog = { title, message, confirmText, cancelText, tone, resolve };
	});
}

export function resolveDialog(result) {
	const d = feedback.dialog;
	feedback.dialog = null;
	if (d) d.resolve(result);
}
