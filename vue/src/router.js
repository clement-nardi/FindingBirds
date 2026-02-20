import { createRouter, createWebHistory } from "vue-router"
import Home from "/src/home.vue"
import picture from "/src/picture.vue"

const routes = [
  { path: "/", component: Home },
  { path: "/picture", component: picture }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
