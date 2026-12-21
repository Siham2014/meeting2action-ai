import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: loadEnv('development', '.', 'M2A_').M2A_API_PROXY || 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})