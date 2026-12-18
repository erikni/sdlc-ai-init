#!/usr/bin/env node
// Minimal, dependency-free static build: copy public/ -> dist/.
// Real build output (not a no-op): dist/ is produced fresh from public/.
import { rm, cp, mkdir, access } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const src = join(root, "public");
const out = join(root, "dist");

try {
  await access(src);
} catch {
  console.error(`build: source directory not found: ${src}`);
  process.exit(1);
}

await rm(out, { recursive: true, force: true });
await mkdir(out, { recursive: true });
await cp(src, out, { recursive: true });
console.log(`build: ${src} -> ${out}`);
