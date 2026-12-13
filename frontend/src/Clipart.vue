<script setup>
import { extent, scaleLinear, select } from 'd3'
import { onMounted, ref } from 'vue'

const { id } = defineProps({ id: String })
const clipart = ref(null)
const similar = ref([])
const loading = ref(!!id)
const error = ref(id ? null : 'Keine Clipart-ID angegeben.')
const plotBox = ref(null)
const plotError = ref(null)

async function get(url) {
  const r = await fetch(url)
  if (!r.ok) throw new Error(r.status)
  return r.json()
}

onMounted(async () => {
  if (!id) return
  plot()  // slow (UMAP runs per request): runs alongside the detail fetch
  try {
    [clipart.value, similar.value] = await Promise.all([
      get(`/clipart/${id}`),
      get(`/clipart/${id}/similar?limit=20`),
    ])
  } catch (err) {
    error.value = `Clipart ${id} konnte nicht geladen werden (${err.message}).`
  } finally {
    loading.value = false
  }
})

async function plot() {
  try {
    const points = await get(`/clipart/${id}/neighbourhood?limit=500`)
    plotBox.value.textContent = ''
    draw(plotBox.value, points, Number(id))
  } catch (err) {
    plotError.value = `Nachbarschaft konnte nicht geladen werden (${err.message}).`
  }
}

function draw(box, points, id) {
  const w = box.clientWidth, h = 260, pad = 10
  const x = scaleLinear(extent(points, p => p.x), [pad, w - pad])
  const y = scaleLinear(extent(points, p => p.y), [h - pad, pad])
  const tip = select(box).append('div').attr('class', 'plot_tip')

  select(box).append('svg')
    .attr('width', w).attr('height', h)
    .selectAll('circle').data(points).join('circle')
    .attr('cx', p => x(p.x)).attr('cy', p => y(p.y))
    .attr('r', p => p.clipart_id === id ? 5 : 2.5)
    .attr('class', p => p.clipart_id === id ? 'dot self' : 'dot')
    .on('mouseenter', (e, p) => {
      tip.selectAll('*').remove()
      tip.append('img').attr('src', p.path).attr('alt', '')
      tip.append('span').text(p.name)
      tip.style('display', 'block')
        .style('left', `${Math.min(x(p.x) + 12, w - 130)}px`)
        .style('top', `${Math.max(y(p.y) - 70, 0)}px`)
    })
    .on('mouseleave', () => tip.style('display', 'none'))
    .on('click', (e, p) => { location.hash = `#/clipart/${p.clipart_id}` })
}
</script>

<template>
  <header>
    <a class="home" href="#/">
      <span class="brand">mSUsIE</span>
      <span class="tagline">Clipart-Details</span>
    </a>
    <a class="back" href="#/">&larr; zurück zur Suche</a>
  </header>

  <main>
    <div class="col">
      <section class="panel">
        <div v-if="clipart">
          <div class="detail_thumb"><img :src="clipart.path" :alt="clipart.name"></div>
          <div class="detail_info">
            <div class="name">{{ clipart.name }}</div>
            <div>ID {{ clipart.clipart_id }}</div>
            <div>{{ clipart.path }}</div>
          </div>
        </div>
        <div class="empty" v-else :class="{ loading }" role="status">
          {{ loading ? 'Lade…' : error || 'Nichts anzuzeigen.' }}
        </div>
      </section>

      <section class="panel">
        <div class="results_head">Nachbarschaft <span class="count">500 nächste</span></div>
        <!-- d3 owns this node's children: keep Vue out of it -->
        <div v-if="plotError" class="empty">{{ plotError }}</div>
        <div v-else-if="id" ref="plotBox" class="plot">Projektion&hellip;</div>
      </section>
    </div>

    <section class="panel">
      <div class="results_head">
        Ähnlich <span class="count" v-if="similar.length">{{ similar.length }}</span>
      </div>
      <div class="results" v-if="similar.length > 0">
        <a v-for="result in similar" :key="result.clipart_id" class="result" :href="`#/clipart/${result.clipart_id}`">
          <div class="thumb"><img :src="result.path" :alt="result.name" loading="lazy"></div>
          <div class="result_text" :title="result.name">{{ result.name }}</div>
        </a>
      </div>
      <div class="empty" v-else :class="{ loading }" role="status">
        {{ loading ? 'Lade…' : error || 'Nichts anzuzeigen.' }}
      </div>
    </section>
  </main>
</template>
