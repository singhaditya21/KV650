import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';

// The model lives in public/ (copied as is, no hashed name), so the build stamps a short
// content hash into the app and requests ./models/kv650.glb?v=<hash>. A new model gets a new
// URL, so hosts that cache it (GitHub Pages caches for 10 minutes) never serve a stale one.
const modelVersion = createHash('sha256')
  .update(readFileSync(new URL('./public/models/kv650.glb', import.meta.url)))
  .digest('hex')
  .slice(0, 12);

// Relative base so the built site works from any path (GitHub Pages, Vercel, a file server).
export default defineConfig({
  base: './',
  define: { __MODEL_VERSION__: JSON.stringify(modelVersion) },
  build: { outDir: 'dist', chunkSizeWarningLimit: 1200 },
});
