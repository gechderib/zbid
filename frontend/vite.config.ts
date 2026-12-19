import react from "@vitejs/plugin-react";
import { configDefaults, defineConfig } from "vitest/config";

// `localhost:8000` only resolves to the backend when this dev server itself runs bare-metal
// on the host. Inside the Compose `frontend` container, "localhost" is that container's own
// loopback — the backend is a separate container reachable only as `backend:8000` — so
// docker-compose.yml sets VITE_DEV_API_PROXY_TARGET to override this default. Without that
// override, hitting the frontend container's port (5173) directly (i.e. not through Nginx)
// made every /api request fail with ECONNREFUSED before it ever left the container.
const apiProxyTarget = process.env.VITE_DEV_API_PROXY_TARGET ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    strictPort: true,
    // Lets `npm run dev` talk to the backend without the full Docker Compose + Nginx stack.
    // In Compose, Nginx does this proxying too (infrastructure/nginx/nginx.dev.conf) — both
    // paths work, this just avoids needing VITE_API_BASE_URL for fast local iteration.
    proxy: {
      "/api": { target: apiProxyTarget, changeOrigin: true },
      "/ws": { target: apiProxyTarget.replace(/^http/, "ws"), ws: true },
    },
  },
  resolve: {
    alias: {
      "@": "/src",
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    // Playwright specs live in e2e/ and run with `npm run e2e`, not under vitest.
    exclude: [...configDefaults.exclude, "e2e/**"],
  },
});
