// Entry-chunk budget (ADR-0082 D12, S0007 AC3): the JavaScript the browser must load before the
// shell renders is at most 180 kB gzip. Lazy route chunks, pdfjs-dist and fflate are excluded;
// the build must also keep them out of the entry chunk's static imports.
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

export const BUDGET_BYTES = 180 * 1000;
const FORBIDDEN_IN_ENTRY = ["pdfjs", "fflate"];

export function measure(distDir) {
  const manifest = JSON.parse(readFileSync(path.join(distDir, ".vite", "manifest.json"), "utf8"));
  const entry = Object.values(manifest).find((chunk) => chunk.isEntry);
  if (!entry) throw new Error("no entry chunk in the Vite manifest");
  const seen = new Set();
  const stack = [entry];
  const files = [];
  while (stack.length) {
    const chunk = stack.pop();
    if (seen.has(chunk.file)) continue;
    seen.add(chunk.file);
    files.push(chunk.file);
    for (const key of chunk.imports ?? []) stack.push(manifest[key]); // static imports only
  }
  const leaked = files.filter((file) => FORBIDDEN_IN_ENTRY.some((name) => file.includes(name)));
  const bytes = files
    .filter((file) => file.endsWith(".js"))
    .reduce((sum, file) => sum + gzipSync(readFileSync(path.join(distDir, file))).length, 0);
  return { bytes, files, leaked };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const dist = path.resolve(process.argv[2] ?? "dist");
  const { bytes, files, leaked } = measure(dist);
  console.log(JSON.stringify({ initial_js_gzip_bytes: bytes, budget_bytes: BUDGET_BYTES, files }, null, 2));
  if (leaked.length) {
    console.error(`entry chunk statically imports lazy-only code: ${leaked.join(", ")}`);
    process.exit(1);
  }
  if (bytes > BUDGET_BYTES) {
    console.error(`initial JavaScript is ${bytes} bytes gzip; the budget is ${BUDGET_BYTES}`);
    process.exit(1);
  }
}
