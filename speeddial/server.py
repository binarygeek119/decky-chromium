#!/usr/bin/env python3
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("SPEEDDIAL_PORT", "80"))
HOST = os.environ.get("SPEEDDIAL_HOST", "127.0.0.1")


def _find_favorites_file():
    candidates = []
    # Decky settings env (when launched by plugin)
    settings_dir = os.environ.get("DECKY_PLUGIN_SETTINGS_DIR")
    if settings_dir:
        candidates.append(os.path.join(settings_dir, "favorites.json"))
    homes = []
    for h in (os.path.expanduser("~"), "/home/deck"):
        if h and h not in homes:
            homes.append(h)
    for home in homes:
        for name in ("decky-chromium", "decky-chrome"):
            candidates.append(os.path.join(home, "homebrew", "settings", name, "favorites.json"))
        candidates.append(os.path.join(home, ".config", "decky-chromium", "favorites.json"))
    for p in candidates:
        if os.path.exists(p):
            return p
    return candidates[0] if candidates else None


import hashlib

def _thumb_name_for_url(url):
    h = hashlib.sha1((url or "").encode("utf-8")).hexdigest()[:16]
    return h + ".png"


def _flatten_favorites(node, out):
    if not isinstance(node, dict):
        return
    for key, value in node.items():
        if isinstance(value, str) and key.endswith("_P"):
            url = value
            thumb = _thumb_name_for_url(url)
            thumb_path = os.path.join(HERE, "thumbs", thumb)
            out.append({
                "title": key[:-2],
                "url": url,
                "thumb": f"/thumbs/{thumb}" if os.path.exists(thumb_path) else "",
            })
        elif isinstance(value, dict):
            _flatten_favorites(value, out)


def load_favorites():
    path = _find_favorites_file()
    if not path or not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return []
        items = []
        _flatten_favorites(data, items)
        # de-dupe by url
        seen = set()
        uniq = []
        for it in items:
            url = it.get("url")
            if not url or url in seen:
                continue
            seen.add(url)
            uniq.append(it)
        return uniq
    except Exception:
        return []


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/favorites":
            payload = json.dumps({"items": load_favorites()}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(payload)
            return
        if parsed.path in ("/", ""):
            self.path = "/speeddial.html"
        return super().do_GET()

    def log_message(self, fmt, *args):
        # keep logs quiet
        pass


def main():
    try:
        server = ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as e:
        if e.errno == 98:  # address already in use
            print(f"SpeedDial server port {PORT} already in use, exiting.")
            return
        raise
    print(f"SpeedDial server running at http://{HOST}:{PORT}/speeddial.html")
    server.serve_forever()


if __name__ == "__main__":
    main()
