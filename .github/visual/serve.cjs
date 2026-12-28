// 本機靜態伺服器（只給 CI 用）：跟 GitHub Pages 一樣對文字檔做 gzip、資料夾給 index.html、找不到時回 404.html。
// 用法：node serve.cjs <資料夾> <port>
const http = require("http"), fs = require("fs"), path = require("path"), zlib = require("zlib");
const root = path.resolve(process.argv[2] || "."), port = +process.argv[3] || 8080;
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".json": "application/json", ".xml": "application/xml", ".txt": "text/plain; charset=utf-8", ".svg": "image/svg+xml",
  ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".ico": "image/x-icon",
  ".webmanifest": "application/manifest+json" };
http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let f = path.join(root, p);
  if (!f.startsWith(root)) { res.writeHead(403); return res.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) {
    if (!p.endsWith("/")) { res.writeHead(301, { Location: p + "/" }); return res.end(); }
    f = path.join(f, "index.html");
  }
  let status = 200;
  if (!fs.existsSync(f)) { status = 404; f = path.join(root, "404.html"); if (!fs.existsSync(f)) { res.writeHead(404); return res.end("not found"); } }
  const type = TYPES[path.extname(f)] || "application/octet-stream";
  let body = fs.readFileSync(f);
  const headers = { "Content-Type": type, "Cache-Control": "max-age=600" };
  if (/text|json|xml|svg|javascript/.test(type) && /gzip/.test(req.headers["accept-encoding"] || "")) {
    body = zlib.gzipSync(body); headers["Content-Encoding"] = "gzip";
  }
  res.writeHead(status, headers); res.end(body);
}).listen(port, "127.0.0.1", () => console.log(`serving ${root} on ${port}`));
