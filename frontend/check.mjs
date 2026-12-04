// Development check only. It does not run in the browser or need npm packages.
import { readFileSync } from "node:fs";
import { Script } from "node:vm";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const files = [
  "public/js/state.js",
  "public/js/icons.js",
  "public/js/helpers.js",
  "public/js/sample-data.js",
  "public/js/api.js",
  "public/js/pages.js",
  "public/js/forms.js",
  "public/js/release-features.js",
  "public/js/reporting.js",
  "public/js/purchases.js",
  "public/js/clinical.js",
  "public/app.js",
];

let combinedCode = "";
for (const file of files) {
  const path = new URL(file, import.meta.url);
  const code = readFileSync(path, "utf8");
  new Script(code, { filename: file });
  combinedCode += code + "\n";
  console.log("Syntax OK: " + file);
}
// Classic scripts share a scope. Check for duplicate variable names as well.
new Script(combinedCode, { filename: "combined browser scripts" });
const serverCheck = spawnSync(
  process.execPath,
  ["--check", fileURLToPath(new URL("server.mjs", import.meta.url))],
  { stdio: "inherit" },
);
if (serverCheck.status !== 0) process.exit(1);
console.log("All frontend syntax checks passed.");
