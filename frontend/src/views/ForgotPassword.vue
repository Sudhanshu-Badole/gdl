<template>
	<div class="mx-auto max-w-md px-6 py-16">
		<h1 class="text-3xl font-extrabold text-ink">Forgot your password?</h1>
		<p class="mt-2 text-sm text-body">Enter your account email and we'll send you a link to set a new password.</p>

		<div v-if="sent" class="mt-8 rounded-xl border border-brand-200 bg-brand-50 p-6 text-sm text-brand-800">
			<p class="font-semibold">Check your email.</p>
			<p class="mt-2">{{ sent }}</p>
			<router-link to="/e-recruitment/login" class="mt-4 inline-block font-semibold text-brand-700 hover:text-brand-800">
				Back to sign in
			</router-link>
		</div>

		<form v-else @submit.prevent="submit" class="mt-8 space-y-5">
			<div>
				<label for="email" class="mb-1 block text-sm font-medium text-ink">Email</label>
				<input
					id="email"
					v-model.trim="email"
					type="email"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
			</div>
			<p v-if="error" class="text-sm text-red-600">{{ error }}</p>
			<button
				type="submit"
				:disabled="submitting"
				class="w-full rounded-md bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
			>
				{{ submitting ? "Sending..." : "Send reset link" }}
			</button>
			<p class="text-center text-sm text-body">
				<router-link to="/e-recruitment/login" class="font-semibold text-brand-700 hover:text-brand-800">Back to sign in</router-link>
			</p>
		</form>
	</div>
</template>

<script setup>
import { ref } from "vue";
import call from "../lib/call";

const email = ref("");
const submitting = ref(false);
const sent = ref("");
const error = ref("");

async function submit() {
	submitting.value = true;
	error.value = "";
	try {
		const res = await call("gdl.api.public.request_password_reset", { email: email.value });
		sent.value = res?.message || "If an account exists for that email, a reset link has been sent.";
	} catch (e) {
		error.value = e.messages?.[0] || "Could not send the reset link. Please try again later.";
	} finally {
		submitting.value = false;
	}
}
</script>
