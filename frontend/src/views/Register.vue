<template>
	<div class="mx-auto max-w-md px-6 py-16">
		<h1 class="text-3xl font-extrabold text-ink">Create your applicant account</h1>
		<p class="mt-2 text-sm text-body">
			Register once, then complete your profile and apply to roles that match your skills.
		</p>

				<form @submit.prevent="submit" class="mt-8 space-y-5">
			<div>
				<label for="full_name" class="mb-1 block text-sm font-medium text-ink">Full name</label>
				<input
					id="full_name"
					v-model.trim="form.full_name"
					type="text"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
			</div>
			<div>
				<label for="email" class="mb-1 block text-sm font-medium text-ink">Email</label>
				<input
					id="email"
					v-model.trim="form.email"
					type="email"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
			</div>
			<div>
				<label for="phone" class="mb-1 block text-sm font-medium text-ink">Phone</label>
				<input
					id="phone"
					v-model.trim="form.phone"
					type="tel"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
			</div>
			<div>
				<label for="cid_number" class="mb-1 block text-sm font-medium text-ink">CID / National ID number</label>
				<input
					id="cid_number"
					v-model.trim="form.cid_number"
					type="text"
					required
					class="w-full rounded-md border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
				/>
				<p class="mt-1 text-xs text-body">Only one account is allowed per CID number.</p>
			</div>
			<div>
				<label for="password" class="mb-1 block text-sm font-medium text-ink">Password</label>
				<PasswordInput id="password" v-model="form.password" :minlength="8" autocomplete="new-password" />
				<p class="mt-1 text-xs text-body">At least 8 characters, with both uppercase and lowercase letters.</p>
			</div>

			<p v-if="error" class="text-sm text-red-600">{{ error }}</p>

			<button
				type="submit"
				:disabled="submitting"
				class="w-full rounded-md bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
			>
				{{ submitting ? "Creating account..." : "Register" }}
			</button>

			<p class="text-center text-sm text-body">
				Already have an account?
				<router-link to="/e-recruitment/login" class="font-semibold text-brand-700 hover:text-brand-800">Sign in</router-link>
			</p>
		</form>
	</div>
</template>

<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import call from "../lib/call";
import PasswordInput from "../components/shared/PasswordInput.vue";

const router = useRouter();

const form = reactive({ full_name: "", email: "", phone: "", password: "", cid_number: "" });
const submitting = ref(false);
const error = ref("");

async function submit() {
	submitting.value = true;
	error.value = "";
	try {
		await call("gdl.api.public.register_applicant", { ...form });
		router.push({ path: "/e-recruitment/verify-email", query: { email: form.email.toLowerCase(), registered: "1" } });
	} catch (e) {
		error.value = e.messages?.[0] || e.message || "Registration failed. Please try again.";
	} finally {
		submitting.value = false;
	}
}
</script>
