<template>
	<div class="mx-auto max-w-md px-6 py-16">
		<h1 class="text-3xl font-extrabold text-ink">Verify your email</h1>
		<p class="mt-2 text-sm text-body">
			<template v-if="route.query.registered">Your account is created but not active yet. </template>
			Enter the 6-digit code we emailed to confirm your address. The code is valid for 15 minutes.
		</p>

		<div v-if="verified" class="mt-8 rounded-xl border border-brand-200 bg-brand-50 p-6 text-sm text-brand-800">
			<p class="font-semibold">Email verified.</p>
			<p class="mt-2">Your account is active. You can now sign in.</p>
			<router-link to="/e-recruitment/login" class="mt-4 inline-block font-semibold text-brand-700 hover:text-brand-800">
				Go to sign in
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
			<div>
				<label for="code" class="mb-1 block text-sm font-medium text-ink">Verification code</label>
				<input
					id="code"
					v-model.trim="code"
					type="text"
					inputmode="numeric"
					maxlength="6"
					autocomplete="one-time-code"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm tracking-widest focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
			</div>

			<p v-if="error" class="text-sm text-red-600">{{ error }}</p>
			<p v-if="info" class="text-sm text-brand-700">{{ info }}</p>

			<button
				type="submit"
				:disabled="submitting"
				class="w-full rounded-md bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
			>
				{{ submitting ? "Verifying..." : "Verify email" }}
			</button>
			<p class="text-center text-sm text-body">
				Didn't get a code?
				<button type="button" :disabled="!email || resending" class="font-semibold text-brand-700 hover:text-brand-800 disabled:opacity-60" @click="resend">
					Resend code
				</button>
			</p>
		</form>
	</div>
</template>

<script setup>
import { ref } from "vue";
import { useRoute } from "vue-router";
import call from "../lib/call";

const route = useRoute();
const email = ref((route.query.email || "").toString());
const code = ref("");
const submitting = ref(false);
const resending = ref(false);
const verified = ref(false);
const error = ref("");
const info = ref("");

async function submit() {
	submitting.value = true;
	error.value = "";
	info.value = "";
	try {
		await call("gdl.api.public.verify_email_code", { email: email.value, code: code.value });
		verified.value = true;
	} catch (e) {
		error.value = e.messages?.[0] || e.message || "Verification failed. Please try again.";
	} finally {
		submitting.value = false;
	}
}

async function resend() {
	resending.value = true;
	error.value = "";
	info.value = "";
	try {
		const res = await call("gdl.api.public.resend_verification_code", { email: email.value });
		info.value = res?.message || "A new code has been sent.";
	} catch (e) {
		error.value = e.messages?.[0] || "Could not resend the code. Please try again later.";
	} finally {
		resending.value = false;
	}
}
</script>
