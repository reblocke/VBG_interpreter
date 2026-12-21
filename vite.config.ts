import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [svelte({ configFile: false })],
  base: "./",
  publicDir: false,
  build: {
    outDir: ".build/web/assets/figures",
    license: { fileName: "LICENSES.txt" },
    sourcemap: false,
    lib: {
      entry: "web/figures/index.ts",
      formats: ["es"],
      fileName: "figures",
      cssFileName: "figures",
    },
    rolldownOptions: {
      output: {
        codeSplitting: false,
        // Framework diagnostics must never log values from the rendered result.
        minify: { compress: { dropConsole: true } },
      },
    },
  },
});
