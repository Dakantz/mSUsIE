import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Clipart from './Clipart.vue'
import Search from './Search.vue'
import './style.css'

// history routes: FastAPI serves index.html for unknown paths (SPAStaticFiles in service/main.py),
// the API itself lives under /api so it never collides with these
const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Search },
    { path: '/clipart/:id(\\d+)', component: Clipart, props: true },
    { path: '/:rest(.*)*', redirect: '/' },
  ],
  // back to the search lands where you were in the result list
  scrollBehavior: (_to, _from, saved) => saved ?? { top: 0 },
})

createApp(App).use(router).mount('#app')
