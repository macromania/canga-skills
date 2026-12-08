"""The run dashboard's web server: the built page in assets/dashboard/ and the snapshot the loop writes.

Standard library only, like orch.py. The page is read-only, and so is the server:

- It binds 127.0.0.1, so only this machine can reach it.
- It answers only under a secret path, `/<token>/`, made new each time the server starts, so another account
  on the machine can't read the run by guessing the port. A new token on every start means one caught by
  whoever took the port while the server was down opens nothing; the address is in `<run>/dashboard/server.json`
  (mode 0600), which `orch.py dashboard` prints.
- It answers only to a Host header that names the loopback address it listens on. A web page whose DNS name
  is rebound to 127.0.0.1 sends its own name, and reads nothing.
- It serves only GET and HEAD, only the files the build put in assets/dashboard/, and the snapshot. Every reply forbids framing and sniffing, and the page's policy allows only its own scripts.
"""

from __future__ import annotations

import http.server
import json
import os
import pathlib
import secrets
import threading
import urllib.parse

ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets" / "dashboard"
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}
POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; "
          "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def write_private(path, text):
    """Write `text` to `path`, readable by this account only, replacing it whole."""
    # A name of its own per process and thread: the loop, a tick and `dashboard serve` may write at the same moment.
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(text)
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def new_token():
    """A fresh secret path segment for one server's life."""
    return secrets.token_urlsafe(24)


def asset_files(assets=ASSETS):
    """{path under the token: file} for every file the build wrote; nothing else is ever served."""
    if not assets.is_dir():
        return {}
    return {p.relative_to(assets).as_posix(): p for p in assets.rglob("*") if p.is_file() and not p.name.startswith(".")}


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "orch-dashboard"
    sys_version = ""

    def log_message(self, format, *args):  # noqa: A002 - the base class's name
        pass  # a request a second would fill the loop's terminal

    def do_GET(self):  # noqa: N802 - the base class's name
        self.respond(body=True)

    def do_HEAD(self):  # noqa: N802
        self.respond(body=False)

    def deny(self, code, body):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.common_headers()
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def common_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")

    def respond(self, body):
        srv = self.server
        if (self.headers.get("Host") or "").lower() not in srv.hosts:
            return self.deny(421, "Wrong host. Open the address orch.py printed.\n")
        path = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path)
        root = f"/{srv.token}"
        if path == root:
            self.send_response(308)
            self.send_header("Location", root + "/")
            self.send_header("Content-Length", "0")
            self.common_headers()
            self.end_headers()
            return None
        if not path.startswith(root + "/"):
            return self.deny(404, "Not found. Open the address orch.py printed.\n")
        rel = path[len(root) + 1:] or "index.html"
        if rel == "snapshot.json":
            try:
                data = srv.snapshot.read_bytes()
            except OSError:
                data = json.dumps({"schema": 0, "waiting": "the loop hasn't written a snapshot yet"}).encode()
            ctype, cache = TYPES[".json"], "no-store"
        else:
            # Listed on every request, never cached: an updated skill rebuilds the page under new names mid-run.
            f = asset_files(srv.assets).get(rel)
            if f is None:
                return self.deny(404, "Not found.\n")
            try:
                data = f.read_bytes()
            except OSError:
                return self.deny(404, "Not found.\n")
            ctype = TYPES.get(f.suffix, "application/octet-stream")
            # Built names carry a content hash; the page itself must always be the latest build.
            cache = "no-cache" if rel == "index.html" else "max-age=31536000, immutable"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("Content-Security-Policy", POLICY)
        self.common_headers()
        self.end_headers()
        if body:
            self.wfile.write(data)
        return None


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def make_server(folder, port=0, assets=ASSETS):
    """A server for the run whose dashboard folder is `folder`, on `port` (0 for any free one). Not started. A port
    that's taken raises OSError: the caller says so rather than quietly serve somewhere else."""
    folder.mkdir(parents=True, exist_ok=True)
    token = new_token()
    srv = Server(("127.0.0.1", port), Handler)  # a named port that's taken fails here, rather than move
    bound = srv.server_address[1]
    srv.token = token
    srv.hosts = {f"127.0.0.1:{bound}", f"localhost:{bound}"}
    srv.assets = assets
    srv.snapshot = folder / "snapshot.json"
    srv.url = f"http://127.0.0.1:{bound}/{token}/"
    return srv


def start(folder, port=0, assets=ASSETS):
    """Start the server in a daemon thread, so it lives and dies with the process that runs the loop, and record
    its address in `<folder>/server.json`. Returns the server."""
    srv = make_server(folder, port, assets)
    threading.Thread(target=srv.serve_forever, name="dashboard", daemon=True).start()
    write_private(folder / "server.json", json.dumps({"pid": os.getpid(), "port": srv.server_address[1],
                                                       "url": srv.url}, indent=2) + "\n")
    return srv
