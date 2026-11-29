import { configDefaults, defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// One public origin: the shell at `/`, the engine under `/api/` with the prefix stripped before
// it reaches the engine (ADR-0082 D1). `xfwd` adds X-Forwarded-For for the throttle's client key.
const engine = process.env.BRAIN_ENGINE_URL ?? "http://localhost:8100";
const apiProxy = {
  "/api": {
    target: engine,
    changeOrigin: false,
    xfwd: true,
    rewrite: (path: string) => path.replace(/^\/api/, ""),
  },
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy, port: 4173, strictPort: true },
  build: {
    manifest: true,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("pdfjs-dist")) return "pdfjs";
          if (id.includes("fflate")) return "fflate";
          return undefined;
        },
      },
    },
  },
  test: {
    exclude: [...configDefaults.exclude, "scripts/contracts/*.test.mjs", "e2e/**"],
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test-setup.ts"],
  },
});
