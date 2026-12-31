"""The small server of the site, for this PC only: the pages of site/public, and the search inside the saved documents (busca.py).
Start: open-site.cmd, or .venv/Scripts/python.exe -X utf8 tools/servidor.py [port]        (http://localhost:8321)"""
import functools, http.server, json, os, pathlib, sqlite3, sys, threading, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import busca
ROOT = pathlib.Path(__file__).resolve().parents[1]
HOSTS = {"localhost", "127.0.0.1", "[::1]"}


class Page(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".js": "text/javascript", ".geojson": "application/json"}
    db, lock, open_index = None, threading.Lock(), {}

    def log_message(self, *a): pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")          # always asked for anew: the pages and the lives change often
        if urllib.parse.urlsplit(self.path).path.endswith((".html", "/")): self.send_header("Clear-Site-Data", '"cache"')          # the server before this one let the browser keep old copies for hours: Alfred was shown without his possible finds
        super().end_headers()

    def answer(self, o, code=200):
        b = json.dumps(o, ensure_ascii=False).encode("utf-8"); self.send_response(code); self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def index(self):
        """The index as it stands now: opened again when it was built anew."""
        ready, old = self.db.with_suffix(".ready"), self.open_index.get("search")
        if ready.exists():
            if old: old.close()
            os.replace(ready, self.db); self.open_index.clear()
        at = self.db.stat().st_mtime
        if self.open_index.get("at") != at: self.open_index.update(at=at, search=busca.Search(self.db))
        return self.open_index["search"]

    def do_GET(self):
        if self.headers.get("Host", "").rsplit(":", 1)[0] not in HOSTS: return self.send_error(403)
        u = urllib.parse.urlsplit(self.path)
        if not u.path.startswith("/api/"): return super().do_GET()
        a = {k: v[-1] for k, v in urllib.parse.parse_qs(u.query).items()}; num = lambda k, d=0: int(a.get(k) or d)
        try:
            with self.lock:
                S = self.index()
                if u.path == "/api/books": o = S.books()
                elif u.path == "/api/search": o = S.search(a.get("q", ""), [w for w in a.get("who", "").split(",") if w], a.get("named") == "1", num("book") or None, a.get("loose") != "0", min(100, num("limit", 30)), max(0, num("skip")))
                elif u.path == "/api/passage": o = S.passage(num("id"), a.get("q", ""))
                else: o = None
        except FileNotFoundError: return self.answer(dict(error="The index of the documents is not built. Run tools/busca.py."), 503)
        except sqlite3.Error as e: return self.answer(dict(error=f"The index of the documents cannot be read ({e}). Run tools/busca.py again."), 500)
        except ValueError: return self.answer(dict(error="Not a question this page asks."), 400)
        return self.answer(o) if o is not None else self.answer(dict(error="Not here."), 404)


def serve(site, db, port):
    kind = type("Site", (Page,), dict(db=pathlib.Path(db), open_index={}, lock=threading.Lock()))
    class Server(http.server.ThreadingHTTPServer):
        daemon_threads = True; request_queue_size = 128          # two pages opened together ask for more files at once than the usual line of five holds
        def server_close(self):
            super().server_close(); S = kind.open_index.pop("search", None); S and S.close()
    return Server(("127.0.0.1", port), functools.partial(kind, directory=str(site)))


if __name__ == "__main__":
    s = serve(ROOT / "site" / "public", busca.DB, int(sys.argv[1]) if len(sys.argv) > 1 else 8321); print(f"The site is open at http://localhost:{s.server_port}. Close this window to stop it.", flush=True)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
