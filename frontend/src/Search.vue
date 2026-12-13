<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { BodyQueryImg, ClipartData, PathNode } from './api/api'
import { api } from './client'
import Loading from './Loading.vue'
import Thumb from './Thumb.vue'


const SAVE_KEY = 'msusie_last_query'
const PAGE = 40

const query = ref('')
const includeDrawing = ref(false)
interface Saved {
  query?: string
  image?: string | null
  include_drawing?: boolean
  paths?: string[]
}

const results = ref<ClipartData[]>([])
const searched = ref(false)
const loading = ref(false)
const tree = ref<PathNode[]>([])
const treeLoading = ref(true)
const paths = ref<string[]>([])  // selected prefixes, "A" or "A/B"
const canvas = ref<HTMLCanvasElement | null>(null)
const sentinel = ref<HTMLElement | null>(null)

// both refs are set from onMounted on, which is before any handler below can run
const cv = () => canvas.value!
let ctx!: CanvasRenderingContext2D
let last = { x: 0, y: 0 }
let didDraw = false   // canvas holds a drawing
let dirty = false     // drawn since the last search
let body: BodyQueryImg | null = null  // last search request, reused for the next pages
let exhausted = false

onMounted(() => {
  ctx = cv().getContext('2d')!
  ctx.lineWidth = 3
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  api.paths.paths()
    .then(t => tree.value = t)
    .catch(err => console.error(err))
    .finally(() => treeLoading.value = false)
  new IntersectionObserver(es => { if (es[0]?.isIntersecting) more() }).observe(sentinel.value!)
  restore()
})

// canvas is displayed scaled, map CSS pixels onto the backing store
function pos(e: MouseEvent) {
  const c = cv(), s = c.width / c.clientWidth
  return { x: e.offsetX * s, y: e.offsetY * s }
}

function mousedown(e: MouseEvent) { last = pos(e) }

function mousemove(e: MouseEvent) {
  if (e.buttons !== 1) return
  didDraw = dirty = true
  const p = pos(e)
  ctx.beginPath()
  ctx.moveTo(last.x, last.y)
  ctx.lineTo(p.x, p.y)
  ctx.stroke()
  last = p
}

// mouseup/mouseleave: only re-search when something was drawn, so hovering doesn't reset the scroll
function enddraw() {
  if (!dirty) return
  dirty = false
  submit()
}

function submit() {
  const sendDraw = includeDrawing.value && didDraw
  const q = query.value
  if (!sendDraw && !q) {
    body = null
    results.value = []
    searched.value = false
    return
  }
  const image = cv().toDataURL('image/png')
  save(image)
  search({
    image: sendDraw ? image : undefined,
    query: q,
    weight: sendDraw ? (q ? 0.5 : 1.0) : 0.0,
    paths: [...paths.value],
  })
}

function search(b: BodyQueryImg) {
  body = b
  results.value = []
  exhausted = false
  searched.value = false
  more()
}

async function more(): Promise<void> {
  if (!body || loading.value || exhausted) return
  loading.value = true
  const b = body
  try {
    const page = await api.queryImage.queryImg({ ...b, limit: PAGE, offset: results.value.length })
    if (b === body) {  // else a newer search started meanwhile, drop the page
      results.value = results.value.concat(page)
      exhausted = page.length < PAGE
      searched.value = true
    }
  } catch (err) {
    console.error(err)
    exhausted = true  // don't hammer a failing endpoint from the observer
  } finally {
    loading.value = false
  }
  if (b !== body) return more()  // start the newer search's first page
  // sentinel may still be visible after a short page: keep filling
  if (!exhausted && sentinel.value!.getBoundingClientRect().top < window.innerHeight) more()
}

// a subfolder is implied when its parent folder is selected
const covered = (top: string) => paths.value.includes(top)

function toggle(p: string) {
  paths.value = paths.value.includes(p) ? paths.value.filter(x => x !== p) : [...paths.value, p]
}

function pathsChanged() {
  // drop subfolders whose parent is selected, the prefix already covers them
  paths.value = paths.value.filter(p => !p.includes('/') || !paths.value.includes(p.split('/')[0]!))
  savePaths()
  if (body) search({ ...body, paths: [...paths.value] })
}

function clearPaths() {
  paths.value = []
  pathsChanged()
}

function load(): Saved {
  try { return JSON.parse(localStorage.getItem(SAVE_KEY) ?? '{}') || {} } catch { return {} }
}

function store(data: Saved) {
  try { localStorage.setItem(SAVE_KEY, JSON.stringify(data)) } catch { /* storage full or disabled, not worth failing the search */ }
}

function save(image: string) {
  store({ query: query.value, image: didDraw ? image : null, include_drawing: includeDrawing.value, paths: paths.value })
}

function savePaths() { store({ ...load(), paths: paths.value }) }

function restore() {
  const saved = load()
  query.value = saved.query || ''
  includeDrawing.value = !!saved.include_drawing
  paths.value = saved.paths || []
  if (!saved.image) {
    if (query.value) submit()
    return
  }
  const img = new Image()
  img.onload = () => {
    ctx.drawImage(img, 0, 0)
    didDraw = true
    submit()
  }
  img.src = saved.image
}

function clear() {
  try { localStorage.removeItem(SAVE_KEY) } catch { }
  didDraw = dirty = false
  ctx.clearRect(0, 0, cv().width, cv().height)
  body = null
  results.value = []
  searched.value = false
  savePaths()
}
</script>

<template>
  <header>
    <RouterLink class="home" to="/">
      <span class="brand">mSUsIE</span>
      <span class="tagline">multimodal Search Using Image Encoders / multimodale Clipart-Suche</span>
    </RouterLink>
  </header>

  <main>
    <section class="panel">
      <input class="query_input" v-model="query" @change="submit" placeholder="Zeichnen oder Suchbegriff eingeben…">
      <canvas ref="canvas" width="400" height="400" @mousemove="mousemove" @mouseup="enddraw"
        @mouseleave="enddraw" @mousedown="mousedown"></canvas>
      <div class="controls">
        <label class="checkbox">
          <input type="checkbox" v-model="includeDrawing" @change="submit">
          Zeichnung einbeziehen
        </label>
        <button @click="clear">Löschen</button>
      </div>
      <div class="pathsel" v-if="treeLoading"><Loading>Ordner…</Loading></div>
      <details class="pathsel" v-else-if="tree.length">
        <summary>Ordner: {{ paths.length ? paths.join(', ') : 'alle' }}</summary>
        <div class="pathtree" @change="pathsChanged">
          <button v-if="paths.length" @click="clearPaths">Auswahl aufheben</button>
          <details v-for="top in tree" :key="top.name">
            <summary :class="{ leaf: !top.children.length }">
              <input type="checkbox" :value="top.name" v-model="paths"> {{ top.name }}
            </summary>
            <label v-for="sub in top.children" :key="sub" class="checkbox sub">
              <input type="checkbox" @change="toggle(`${top.name}/${sub}`)"
                :checked="covered(top.name) || paths.includes(`${top.name}/${sub}`)"
                :disabled="covered(top.name)">{{ sub }}
            </label>
          </details>
        </div>
      </details>
    </section>

    <section class="panel">
      <div class="results_head">
        Ergebnisse <span class="count" v-if="results.length">{{ results.length }}</span>
      </div>
      <div class="results" v-if="results.length > 0">
        <RouterLink v-for="result in results" :key="result.clipart_id" class="result" :to="`/clipart/${result.clipart_id}`">
          <div class="thumb"><Thumb :src="result.path" :alt="result.name" lazy /></div>
          <div class="result_text" :title="result.name">{{ result.name }}</div>
        </RouterLink>
      </div>
      <div class="empty" v-else>
        <Loading v-if="loading && !searched">Suche…</Loading>
        <template v-else>{{ searched ? 'Keine Treffer.' : 'Suchbegriff eingeben oder etwas zeichnen.' }}</template>
      </div>
      <div ref="sentinel" class="sentinel">
        <Loading v-if="loading && results.length">Lade weitere…</Loading>
      </div>
    </section>
  </main>
</template>
