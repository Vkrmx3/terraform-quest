import { defineConfig } from "vite";

export default defineConfig({
  server: {
    host: "127.0.0.1",
    cors: false,
    proxy: { "/v1": "http://127.0.0.1:8765", "/health": "http://127.0.0.1:8765" },
  },
  build: {
    assetsInlineLimit: 0,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("/node_modules/")) return "codemirror";
        },
      },
    },
  },
});
