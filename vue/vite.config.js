import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import mkcert from 'vite-plugin-mkcert'

export default defineConfig({
  plugins: [vue(), mkcert()],
  server: {
    https: false,
    host: true,
    port: 10456,
    allowedHosts: ["romain-legion.home", "romain-legion"]
  }
})