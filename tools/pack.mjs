import { build } from "esbuild";
import { readFileSync, writeFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
const read = (f) => readFileSync(f, "utf8");
const license = read("node_modules/three/LICENSE");
const js = await build({
  entryPoints: ["studio/app.js"],
  bundle: true,
  write: false,
  minify: true,
  define: { BENCH: read("experiments/results.json") },
  legalComments: "none",
  target: "es2022",
});
const html = read("studio/shell.html")
  .replace("/*CSS*/", () => read("studio/style.css"))
  .replace("DATA_HERE", () =>
    gzipSync(read("assets/traces.json"), { level: 9 }).toString("base64"),
  )
  .replace(
    "/*APP*/",
    () =>
      "/*! Three.js\n" +
      license +
      "*/\n" +
      js.outputFiles[0].text.replaceAll("</script", "<\\/script"),
  );
writeFileSync("index.html", html);
