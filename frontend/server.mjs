// AI assistance: OpenAI ChatGPT (https://chatgpt.com/) helped draft portions of the local frontend development server.

import http from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const root = path.resolve(fileURLToPath(new URL("./public/", import.meta.url)));
const backend = new URL(process.env.CLMS_API_URL || "http://127.0.0.1:8000");
if (!["http:", "https:"].includes(backend.protocol))
  throw new Error("CLMS_API_URL must be HTTP or HTTPS");
const { default: transport } = await import(
  backend.protocol === "https:" ? "node:https" : "node:http"
);
const types = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
};
const server = http.createServer(async (req, res) => {
  if (req.url.startsWith("/api/") || req.url.split("?")[0] === "/db-check") {
    const proxy = transport.request(
      new URL(req.url, backend),
      {
        method: req.method,
        headers: { ...req.headers, host: backend.host },
        timeout: 15000,
      },
      (upstream) => {
        res.writeHead(upstream.statusCode, upstream.headers);
        upstream.pipe(res);
      },
    );
    proxy.on("timeout", () => proxy.destroy(new Error("Backend timed out")));
    proxy.on("error", () => {
      if (!res.headersSent)
        res.writeHead(502, { "Content-Type": "application/json" });
      res.end(
        JSON.stringify({
          detail: "Cannot reach the backend. Start it on port 8000.",
        }),
      );
    });
    req.pipe(proxy);
    return;
  }
  try {
    const url = new URL(req.url, "http://localhost");
    const requested =
      url.pathname === "/" ? "/index.html" : decodeURIComponent(url.pathname);
    const file = path.resolve(root, `.${requested}`);
    if (
      !file.startsWith(root + path.sep) &&
      file !== path.join(root, "index.html")
    ) {
      res.writeHead(403);
      res.end();
      return;
    }
    const content = await readFile(file);
    res.writeHead(200, {
      "Content-Type": types[path.extname(file)] || "application/octet-stream",
      "Cache-Control": "no-cache",
    });
    res.end(content);
  } catch {
    res.writeHead(404);
    res.end("Not found");
  }
});
server.listen(Number(process.env.PORT || 3000), "127.0.0.1", () =>
  console.log(`CLMS demo: http://localhost:${process.env.PORT || 3000}`),
);
for (const signal of ["SIGINT", "SIGTERM"])
  process.on(signal, () => server.close());
