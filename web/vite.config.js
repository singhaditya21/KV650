import { defineConfig } from 'vite';

// Relative base so the built site works from any path (GitHub Pages, Vercel, a file server).
export default defineConfig({
  base: './',
  build: { outDir: 'dist', chunkSizeWarningLimit: 1200 },
});
