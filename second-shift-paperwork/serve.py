#!/usr/bin/env python3
"""
Second Shift — Print Room server.

Why this exists instead of `python3 -m http.server`:
  * explicit `charset=utf-8` on every text response, so em-dashes, middle dots and
    Devanagari render instead of turning into mojibake;
  * a real directory index mapping `/` -> `index.html` (and any `/foo` -> `foo.html`),
    which is what a proxy preview needs when it opens the root;
  * no-cache headers, so an edited document is never served stale;
  * HEAD support and a clean 404 page that links back to the index;
  * works for any Host header — preview proxies rewrite Host, and the stock
    http.server is easily confused by that.
"""

import os
import posixpath
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
HOST, PORT = "0.0.0.0", 8080

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".htm": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".pdf": "application/pdf",
    ".zip": "application/zip",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}

NOT_FOUND = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Not found</title>
<style>
 body{font-family:Helvetica,Arial,sans-serif;background:#ececec;margin:0;padding:60px 24px;color:#111}
 .b{max-width:560px;margin:0 auto;background:#fff;padding:36px 40px;box-shadow:0 1px 6px rgba(0,0,0,.15)}
 h1{font-size:20px;letter-spacing:2px;margin:0 0 4px}
 .t{font-size:8px;letter-spacing:3px;color:#0d5c63;text-transform:uppercase;margin-bottom:22px}
 code{background:#f2f2f2;padding:2px 6px;font-size:13px}
 a{color:#0d5c63}
 ul{line-height:1.9;font-size:14px;padding-left:20px}
</style></head><body><div class="b">
<h1>SECOND SHIFT</h1><div class="t">Repair &middot; Restore &middot; Resell</div>
<p>Nothing at <code>%s</code>.</p>
<p><a href="/">&larr; Back to the Print Room</a></p>
<ul>
 <li><a href="/01-warranty-card.html">Warranty card</a></li>
 <li><a href="/02-invoices.html">Invoices</a></li>
 <li><a href="/03-intake-slip.html">Intake slip</a></li>
 <li><a href="/04-seller-purchase-form.html">Purchase form</a></li>
 <li><a href="/05-job-sheet-handover.html">Job sheet &amp; handover</a></li>
 <li><a href="/06-repair-authorisation.html">Quotation &amp; authorisation</a></li>
 <li><a href="/07-warranty-claim.html">Warranty claim</a></li>
 <li><a href="/08-data-wipe-certificate.html">Data wipe certificate</a></li>
 <li><a href="/09-unit-label-burnin.html">Labels &amp; burn-in</a></li>
 <li><a href="/10-price-board.html">Price board</a></li>
 <li><a href="/11-counter-poster.html">Counter posters</a></li>
 <li><a href="/12-buying-guide.html">Buying guide</a></li>
</ul>
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "PrintRoom/2.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

    # --- routing ---------------------------------------------------
    def translate(self, url_path):
        """Map a URL path to a file inside ROOT, or None."""
        path = urllib.parse.urlparse(url_path).path
        path = urllib.parse.unquote(path)
        path = posixpath.normpath(path)
        if path in ("/", ""):
            path = "/index.html"
        parts = [p for p in path.split("/") if p and p not in (".", "..")]
        full = os.path.join(ROOT, *parts)

        if os.path.isdir(full):
            for candidate in ("index.html", "index.htm"):
                cand = os.path.join(full, candidate)
                if os.path.isfile(cand):
                    return cand
            return None
        if os.path.isfile(full):
            return full
        # allow extensionless links: /01-warranty-card -> .html
        if not os.path.splitext(full)[1]:
            for ext in (".html", ".htm"):
                if os.path.isfile(full + ext):
                    return full + ext
        return None

    # --- responses -------------------------------------------------
    def send_common_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("X-Content-Type-Options", "nosniff")

    def do_GET(self):
        full = self.translate(self.path)
        if full is None:
            body = (NOT_FOUND % urllib.parse.unquote(self.path)).encode("utf-8")
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_common_headers()
            self.end_headers()
            self.wfile.write(body)
            return

        ext = os.path.splitext(full)[1].lower()
        ctype = TYPES.get(ext, "application/octet-stream")
        try:
            with open(full, "rb") as fh:
                body = fh.read()
        except OSError as exc:
            body = ("Cannot read %s: %s" % (full, exc)).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        if ctype.startswith("text/html"):
            self.send_header("Content-Disposition", "inline")
        self.send_common_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        full = self.translate(self.path)
        if full is None:
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        ext = os.path.splitext(full)[1].lower()
        self.send_response(200)
        self.send_header("Content-Type", TYPES.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(os.path.getsize(full)))
        self.send_common_headers()
        self.end_headers()


def main():
    os.chdir(ROOT)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    httpd.daemon_threads = True
    print("Print Room serving %s on http://%s:%d" % (ROOT, HOST, PORT), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
