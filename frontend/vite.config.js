import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Build-only config. Runtime UI is served by FastAPI on :8080.
// Do not run `vite` / `npm run dev` — those ports are disabled on purpose.
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
})
