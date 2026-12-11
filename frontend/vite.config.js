import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";

// Live identity mode calls same-origin /api/v1 by default. Both the dev server and
// `vite preview` forward /api to the FastAPI backend, so no CORS setup is needed.
// Override the target with CUCKOO_API_PROXY_TARGET (e.g. another port or host).
const apiProxy = {
  "/api": {
    target: process.env.CUCKOO_API_PROXY_TARGET || "http://localhost:8000",
    changeOrigin: true,
  },
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    host: true,
    port: 5173,
    // Windows'ta Docker volume içinde dosya değişikliklerini yakalamak için:
    watch: { usePolling: true },
    proxy: apiProxy,
  },
  preview: { proxy: apiProxy },
});
