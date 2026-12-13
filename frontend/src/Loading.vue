<script setup lang="ts">
// Pen fading in and out. Slot is the optional label next to it.
</script>

<template>
  <span class="loading" role="status">
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M16 3l5 5L9 20H4v-5z" />
      <path d="M13 6l5 5" />
    </svg>
    <slot />
  </span>
</template>

<style scoped>
.loading {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

svg {
  width: 18px;
  height: 18px;
  fill: none;
  stroke: var(--accent);
  stroke-width: 2;
  stroke-linejoin: round;
  stroke-linecap: round;
  animation: pen-fade 1.2s ease-in-out infinite alternate;
}

@keyframes pen-fade {
  from { opacity: .15; }
  to { opacity: 1; }
}

@media (prefers-reduced-motion: reduce) {
  svg { animation: none; opacity: .6; }
}
</style>
