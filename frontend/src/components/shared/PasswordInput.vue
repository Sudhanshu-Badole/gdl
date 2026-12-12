<template>
	<div class="relative">
		<input
			:id="id"
			:value="modelValue"
			:type="visible ? 'text' : 'password'"
			:required="required"
			:minlength="minlength"
			:autocomplete="autocomplete"
			class="w-full rounded-md border border-gray-300 px-3 py-2 pr-16 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
			@input="$emit('update:modelValue', $event.target.value)"
		/>
		<button
			type="button"
			class="absolute inset-y-0 right-0 px-3 text-xs font-semibold text-brand-700 hover:text-brand-800"
			:aria-label="visible ? 'Hide password' : 'Show password'"
			@click="visible = !visible"
		>
			{{ visible ? "Hide" : "Show" }}
		</button>
	</div>
</template>

<script setup>
import { ref } from "vue";

defineProps({
	modelValue: { type: String, default: "" },
	id: { type: String, default: "password" },
	required: { type: Boolean, default: true },
	minlength: { type: Number, default: undefined },
	autocomplete: { type: String, default: "current-password" },
});
defineEmits(["update:modelValue"]);

const visible = ref(false);
</script>
