<template>
	<div>
		<svg viewBox="0 0 120 108" class="mx-auto h-24 w-24" role="img" aria-label="Caution">
			<path d="M60 8 L112 98 H8 Z" fill="#FCD22A" stroke="#111" stroke-width="7" stroke-linejoin="round" />
			<rect x="55" y="38" width="10" height="34" rx="5" fill="#111" />
			<circle cx="60" cy="83" r="6" fill="#111" />
		</svg>
		<h2 class="mt-2 text-center text-3xl font-extrabold tracking-tight text-ink">CAUTION!</h2>
		<p class="mt-4 text-sm font-medium text-ink">To keep the test fair for everyone, the platform enforces the following rules:</p>
		<ul class="mt-2 list-disc space-y-2 pl-5 text-sm text-ink">
			<li><strong>Full-screen mode is compulsory.</strong> The test will run in full screen, and you must stay in full screen throughout.</li>
			<li>
				<strong>Do not leave the test screen.</strong> If you exit full screen or switch to another tab or window, you will see a
				warning with a counter showing how many times you have done so.
			</li>
			<li>
				<strong>Automatic submission.</strong>{{ " " }}
				<template v-if="maxViolations">If you leave the test screen more than {{ maxViolations }} times,</template>
				<template v-else>If you keep leaving the test screen,</template>
				your answers will be submitted automatically and your test will end immediately. You will not be able to resume.
			</li>
			<li><strong>Copy and paste are disabled.</strong> You will not be able to copy from or paste into the test.</li>
			<li>
				<strong>Every tab switch is recorded</strong> by the platform, and any attempt to open other websites, search engines or AI
				tools (such as Google or ChatGPT) will lead to disqualification.
			</li>
		</ul>
	</div>
</template>

<script setup>
defineProps({
	maxViolations: { type: Number, default: 0 },
});
</script>
