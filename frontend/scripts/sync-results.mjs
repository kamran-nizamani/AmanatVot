// Copies the reproducible experiment outputs into the frontend so the Research pages
// render the files the scripts actually produced (no hand-typed numbers).
import { cpSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "..", "experiments", "results");
const dst = join(here, "..", "src", "data", "results");
if (!existsSync(src)) { console.log("sync-results: experiments/results not found, keeping committed copies"); process.exit(0); }
mkdirSync(dst, { recursive: true });
for (const f of ["biometric_pad_results.json", "timing_privacy_results.json", "concurrency_latency_results.json", "merkle_tamper_results.json"]) cpSync(join(src, f), join(dst, f));
console.log("sync-results: copied experiment results");
