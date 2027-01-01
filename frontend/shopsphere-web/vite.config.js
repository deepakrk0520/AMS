import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    // As nginx does it in the container: the login pages of Keycloak have the same address as the shop.
    proxy: {
      '/realms': { target: 'http://localhost:8180' },
      '/resources': { target: 'http://localhost:8180' },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
  },
})
