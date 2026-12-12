<template>
	<div>
		<label class="mb-1 block text-sm font-medium text-ink">Image (optional)</label>
		<div v-if="previewUrl && !removed" class="mb-2 flex items-start gap-3">
			<img :src="previewUrl" alt="Question image" class="max-h-32 rounded-md border border-gray-200" />
			<button type="button" class="text-xs font-medium text-red-600 hover:underline" @click="clear">Remove</button>
		</div>
		<input type="file" accept=".jpg,.jpeg,.png,.gif,.webp" class="text-sm" @change="onChoose" />
		<p class="mt-1 text-xs text-body">JPG, PNG, GIF or WebP, up to 2 MB. Shown above the question.</p>
	</div>
</template>

<script setup>
import { ref, watch } from "vue";

const props = defineProps({
	url: { type: String, default: "" },
	file: { type: Object, default: null },
	removeFlag: { type: Boolean, default: false },
});
const emit = defineEmits(["update:file", "update:removeFlag"]);

const localPreview = ref("");
const previewUrl = ref(props.url);
const removed = ref(false);

watch(
	() => props.url,
	(v) => (previewUrl.value = v)
);

function onChoose(e) {
	const f = e.target.files[0];
	if (!f) return;
	emit("update:file", f);
	emit("update:removeFlag", false);
	removed.value = false;
	if (localPreview.value) URL.revokeObjectURL(localPreview.value);
	localPreview.value = URL.createObjectURL(f);
	previewUrl.value = localPreview.value;
}

function clear() {
	removed.value = true;
	emit("update:file", null);
	emit("update:removeFlag", true);
}
</script>
