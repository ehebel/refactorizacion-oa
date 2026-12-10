import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Servidor terminológico FHIR (sin CORS): se accede a través del proxy /fhir.
// Otro servidor: FHIR_TARGET=http://host:puerto npm run dev
const FHIR_TARGET = process.env.FHIR_TARGET ?? 'http://localhost:8080'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: { '/fhir': { target: FHIR_TARGET, changeOrigin: true } }
  },
  preview: {
    proxy: { '/fhir': { target: FHIR_TARGET, changeOrigin: true } }
  }
})
