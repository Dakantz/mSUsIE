<script setup>
import { onMounted, ref } from 'vue'

const SAVE_KEY = 'msusie_last_query'
const PAGE = 40

const query = ref('')
const includeDrawing = ref(false)
const results = ref([])
const searched = ref(false)
const loading = ref(false)
const tree = ref([])   // [{name, children: [name]}]
const paths = ref([])  // selected prefixes, "A" or "A/B"
const canvas = ref(null)
const sentinel = ref(null)

let ctx = null
let last = { x: 0, y: 0 }
let didDraw = false   // canvas holds a drawing
let dirty = false     // drawn since the last search
let body = null       // last search request, reused for the next pages
let exhausted = false

onMounted(() => {
  ctx = canvas.value.getContext('2d')
  ctx.lineWidth = 3
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  fetch('/paths').then(r => r.json()).then(t => tree.value = t).catch(err => console.error(err))
  new IntersectionObserver(es => { if (es[0].isIntersecting) more() }).observe(sentinel.value)
  restore()
})

// canvas is displayed scaled, map CSS pixels onto the backing store
function pos(e) {
  const c = canvas.value, s = c.width / c.clientWidth
  return { x: e.offsetX * s, y: e.offsetY * s }
}

function mousedown(e) { last = pos(e) }

function mousemove(e) {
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
  const image = canvas.value.toDataURL('image/png')
  save(image)
  search({
    image: sendDraw ? image : undefined,
    query: q,
    weight: sendDraw ? (q ? 0.5 : 1.0) : 0.0,
    paths: [...paths.value],
  })
}

function search(b) {
  body = b
  results.value = []
  exhausted = false
  searched.value = false
  more()
}

async function more() {
  if (!body || loading.value || exhausted) return
  loading.value = true
  const b = body
  try {
    const r = await fetch('/query-image', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...b, limit: PAGE, offset: results.value.length }),
    })
    const page = await r.json()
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
  if (!exhausted && sentinel.value.getBoundingClientRect().top < window.innerHeight) more()
}

// a subfolder is implied when its parent folder is selected
const covered = top => paths.value.includes(top)

function toggle(p) {
  paths.value = paths.value.includes(p) ? paths.value.filter(x => x !== p) : [...paths.value, p]
}

function pathsChanged() {
  // drop subfolders whose parent is selected, the prefix already covers them
  paths.value = paths.value.filter(p => !p.includes('/') || !paths.value.includes(p.split('/')[0]))
  savePaths()
  if (body) search({ ...body, paths: [...paths.value] })
}

function clearPaths() {
  paths.value = []
  pathsChanged()
}

function load() {
  try { return JSON.parse(localStorage.getItem(SAVE_KEY)) || {} } catch { return {} }
}

function store(data) {
  try { localStorage.setItem(SAVE_KEY, JSON.stringify(data)) } catch { /* storage full or disabled, not worth failing the search */ }
}

function save(image) {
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
  ctx.clearRect(0, 0, canvas.value.width, canvas.value.height)
  body = null
  results.value = []
  searched.value = false
  savePaths()
}
</script>

<template>
  <header>
    <a class="home" href="#/">
      <span class="brand">mSUsIE</span>
      <span class="tagline">multimodal Search Using Image Encoders / multimodale Clipart-Suche</span>
    </a>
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
      <details class="pathsel" v-if="tree.length">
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
        <a v-for="result in results" :key="result.clipart_id" class="result" :href="`#/clipart/${result.clipart_id}`">
          <div class="thumb"><img :src="result.path" :alt="result.name" loading="lazy"></div>
          <div class="result_text" :title="result.name">{{ result.name }}</div>
        </a>
      </div>
      <div class="empty" v-else :class="{ loading: loading && !searched }" role="status">
        {{ searched ? 'Keine Treffer.' : loading ? 'Suche…' : 'Suchbegriff eingeben oder etwas zeichnen.' }}
      </div>
      <div ref="sentinel" class="sentinel" :class="{ loading: loading && results.length }" role="status">
        {{ loading && results.length ? 'Lade weitere…' : '' }}
      </div>
    </section>
  </main>
</template>
