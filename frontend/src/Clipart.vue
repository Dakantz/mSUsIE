<script setup lang="ts">
import { extent, scaleLinear, select } from 'd3'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { ClipartData, NeighbourhoodPoint } from './api/api'
import { api, asset } from './client'
import Loading from './Loading.vue'
import Thumb from './Thumb.vue'

const router = useRouter()

const { id } = defineProps<{ id: string }>()
const clipart = ref<ClipartData | null>(null)
const similar = ref<ClipartData[]>([])
const loading = ref(!!id)
const error = ref<string | null>(id ? null : 'Keine Clipart-ID angegeben.')
const plotBox = ref<HTMLElement | null>(null)
const plotError = ref<string | null>(null)
const plotLoading = ref(!!id)

// the generated client throws the failed Response, so prefer its status over a message
const why = (err: unknown) => {
  const e = err as { status?: number; message?: string }
  return e.status ?? e.message
}

onMounted(async () => {
  if (!id) return
  plot()  // slow (UMAP runs per request): runs alongside the detail fetch
  try {
    [clipart.value, similar.value] = await Promise.all([
      api.clipart.getClipart(Number(id)),
      api.clipart.similarCliparts(Number(id), { limit: 20 }),
    ])
  } catch (err) {
    error.value = `Clipart ${id} konnte nicht geladen werden (${why(err)}).`
  } finally {
    loading.value = false
  }
})

async function plot() {
  try {
    const points = await api.clipart.neighbourhood(Number(id), { limit: 500 })
    plotLoading.value = false
    if (plotBox.value) draw(plotBox.value, points, Number(id))  // null if navigated away meanwhile
  } catch (err) {
    plotError.value = `Nachbarschaft konnte nicht geladen werden (${why(err)}).`
  } finally {
    plotLoading.value = false
  }
}

function draw(box: HTMLElement, points: NeighbourhoodPoint[], id: number) {
  const w = box.parentElement!.clientWidth, h = 260, pad = 10
  // points is never empty: it always contains the clipart itself
  const x = scaleLinear(extent(points, p => p.x) as [number, number], [pad, w - pad])
  const y = scaleLinear(extent(points, p => p.y) as [number, number], [h - pad, pad])
  const tip = select(box).append('div').attr('class', 'plot_tip')

  select(box).append('svg')
    .attr('width', w).attr('height', h)
    .selectAll('circle').data(points).join('circle')
    .attr('cx', p => x(p.x)).attr('cy', p => y(p.y))
    .attr('r', p => p.clipart_id === id ? 5 : 2.5)
    .attr('class', p => p.clipart_id === id ? 'dot self' : 'dot')
    .on('mouseenter', (_e, p) => {
      tip.selectAll('*').remove()
      tip.append('img').attr('src', asset(p.path)).attr('alt', '')
      tip.append('span').text(p.name)
      tip.style('display', 'block')
        .style('left', `${Math.min(x(p.x) + 12, w - 130)}px`)
        .style('top', `${Math.max(y(p.y) - 70, 0)}px`)
    })
    .on('mouseleave', () => tip.style('display', 'none'))
    .on('click', (_e, p) => router.push(`/clipart/${p.clipart_id}`))
}
</script>

<template>
  <header>
    <RouterLink class="home" to="/">
      <span class="brand">mSUsIE</span>
      <span class="tagline">Clipart-Details</span>
    </RouterLink>
    <RouterLink class="back" to="/">&larr; zurück zur Suche</RouterLink>
  </header>

  <main>
    <div class="col">
      <section class="panel">
        <div v-if="clipart">
          <div class="detail_thumb"><Thumb :src="clipart.path" :alt="clipart.name" /></div>
          <div class="detail_info">
            <div class="name">{{ clipart.name }}</div>
            <div>ID {{ clipart.clipart_id }}</div>
            <div>{{ clipart.path }}</div>
          </div>
        </div>
        <div class="empty" v-else>
          <Loading v-if="loading">Lade…</Loading>
          <template v-else>{{ error || 'Nichts anzuzeigen.' }}</template>
        </div>
      </section>

      <section class="panel">
        <div class="results_head">Nachbarschaft <span class="count">500 nächste</span></div>
        <!-- d3 owns this node's children: keep Vue out of it -->
        <div v-if="plotError" class="empty">{{ plotError }}</div>
        <div v-else-if="id" class="plot">
          <Loading v-if="plotLoading" class="plot_loading">Projektion…</Loading>
          <div ref="plotBox"></div>
        </div>
      </section>
    </div>

    <section class="panel">
      <div class="results_head">
        Ähnlich <span class="count" v-if="similar.length">{{ similar.length }}</span>
      </div>
      <div class="results" v-if="similar.length > 0">
        <RouterLink v-for="result in similar" :key="result.clipart_id" class="result" :to="`/clipart/${result.clipart_id}`">
          <div class="thumb"><Thumb :src="result.path" :alt="result.name" lazy /></div>
          <div class="result_text" :title="result.name">{{ result.name }}</div>
        </RouterLink>
      </div>
      <div class="empty" v-else>
        <Loading v-if="loading">Lade…</Loading>
        <template v-else>{{ error || 'Nichts anzuzeigen.' }}</template>
      </div>
    </section>
  </main>
</template>
