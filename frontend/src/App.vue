<script setup>
import { onUnmounted, ref } from 'vue'
import Clipart from './Clipart.vue'
import Search from './Search.vue'

// ponytail: two hash routes (#/ and #/clipart/<id>), add vue-router when there are more
const hash = ref(location.hash)
const onHash = () => { hash.value = location.hash; window.scrollTo(0, 0) }
window.addEventListener('hashchange', onHash)
onUnmounted(() => window.removeEventListener('hashchange', onHash))

const clipartId = () => hash.value.match(/^#\/clipart\/(\d+)/)?.[1]
</script>

<template>
  <!-- keyed so moving between cliparts remounts and refetches -->
  <Clipart v-if="clipartId()" :id="clipartId()" :key="clipartId()" />
  <Search v-else />
</template>
