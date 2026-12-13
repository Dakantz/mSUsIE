<script setup lang="ts">
// An <img> with the pen loader centred over it until it has loaded (or failed).
// Goes inside a positioned box (.thumb / .detail_thumb).
import { ref } from 'vue'
import { asset } from './client'
import Loading from './Loading.vue'

defineProps<{ src: string; alt: string; lazy?: boolean }>()
const loaded = ref(false)
</script>

<template>
  <Loading v-if="!loaded" class="img_loading" />
  <img :src="asset(src)" :alt :loading="lazy ? 'lazy' : 'eager'" @load="loaded = true" @error="loaded = true">
</template>

<style scoped>
.img_loading {
  position: absolute;
  inset: 0;
  justify-content: center;
}
</style>
