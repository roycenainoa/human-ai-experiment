import { defineConfig } from 'vite'

export default defineConfig({
  // Compile JSX with Vite's built-in esbuild (no React plugin needed).
  esbuild: { jsx: 'automatic' },
  // For `npm run dev` outside Docker: forward API calls to a local backend.
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/ws': { target: 'ws://localhost:8000', ws: true },
    },
  },
})
