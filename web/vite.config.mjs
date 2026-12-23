import { defineConfig } from "vite";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

export default defineConfig({
  plugins: [{
    name: "public-concept-names",
    resolveId(id) { if (id === "virtual:quest-concepts") return "\0" + id; },
    load(id) {
      if (id !== "\0virtual:quest-concepts") return;
      const local = p => fileURLToPath(new URL(p, import.meta.url));
      const names = execFileSync(local("../.tools/python/python.exe"), ["-I", local("concept_names.py")], { encoding: "utf8" });
      return `export default ${JSON.stringify(JSON.parse(names))};`;
    },
  }],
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
