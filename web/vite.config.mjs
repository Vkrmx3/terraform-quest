import { defineConfig } from "vite";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

export default defineConfig(({ mode }) => {
  const standalone = mode === "static", base = standalone ? process.env.QUEST_WEB_BASE || "./" : "/";
  if (base !== "./" && !/^\/(?:[A-Za-z0-9_-]+\/)*$/.test(base)) throw Error("QUEST_WEB_BASE must be ./ or a same-origin directory such as /Terraform-Quest/.");
  return {
  base,
  plugins: [{
    name: "public-quest-content",
    resolveId(id) { if (id === "virtual:quest-content") return "\0" + id; },
    load(id) {
      if (id !== "\0virtual:quest-content") return;
      const local = p => fileURLToPath(new URL(p, import.meta.url));
      const python = local(process.platform === "win32" ? "../.tools/python/python.exe" : "../.tools/linux-python/bin/python");
      const data = execFileSync(python, ["-I", local("public_content.py")], { encoding: "utf8" });
      return `export default ${JSON.stringify(JSON.parse(data))};`;
    },
  }, {
    name: "static-not-found",
    generateBundle() {
      if (!standalone) return;
      this.emitFile({ type: "asset", fileName: "404.html", source: `<!doctype html><html lang="en"><meta charset="utf-8">
<title>Return to the charter</title><p>Finding the charter map. <a href="${base}">Return to the map</a></p>
<script type="module">let dir=new URL(${JSON.stringify(base)},location.href);
for(;;){try{const r=await fetch(new URL("index.html",dir),{mode:"same-origin",redirect:"error"});
if(r.ok&&new DOMParser().parseFromString(await r.text(),"text/html").querySelector("meta[name=terraform-quest]")){
location.replace(dir.href+location.hash);break;}}catch{}
const up=new URL("../",dir);if(up.href===dir.href)break;dir=up;}</script></html>` });
    },
  }],
  server: {
    host: "127.0.0.1",
    cors: false,
    proxy: { "/v1": "http://127.0.0.1:8765", "/health": "http://127.0.0.1:8765" },
  },
  build: {
    outDir: standalone ? "dist-static" : "dist",
    assetsInlineLimit: 0,
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (id.includes("/node_modules/")) return "codemirror";
        },
      },
    },
  },
}; });
