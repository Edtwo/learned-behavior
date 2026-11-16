"""Local dev server: serves web/dist AND imitates the Vercel functions api/submit and api/delete.

    python web/dev_server.py            (then open http://localhost:8000/?playtest=1)

Submissions are checked with the real analysis/schema.py and saved to data/synthetic/dev_submissions/ (never
data/human/: anything played locally is test data). This is how the "send my run" path is tested without Vercel.
"""
from __future__ import annotations

import json
import sys
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from analysis.schema import validate_export  # noqa: E402

OUT = ROOT / "data" / "synthetic" / "dev_submissions"


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        # never let the browser keep an old copy of the game while developing (Vercel revalidates by default)
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def _reply(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):  # noqa: N802 (http.server naming)
        n = int(self.headers.get("Content-Length", 0))
        if self.path.startswith("/__shot/"):
            # dev only: the page posts a PNG of its canvas (window.WOLF.shot("name")) for the visual review loop
            name = "".join(ch for ch in self.path[len("/__shot/"):] if ch.isalnum() or ch in "-_/")
            out = ROOT / "reports" / "screenshots" / (name + ".png")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(self.rfile.read(n))
            return self._reply(200, {"ok": True, "saved": str(out.relative_to(ROOT))})
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return self._reply(400, {"ok": False, "error": "not JSON"})
        if self.path == "/api/submit":
            errs = validate_export(d)
            if not errs and len(d["runs"]) != 1:
                errs = ["send exactly one run"]
            if errs:
                return self._reply(400, {"ok": False, "error": "; ".join(errs)})
            OUT.mkdir(parents=True, exist_ok=True)
            name = f"{d['player_id']}_{d['runs'][0]['started']}_{int(time.time() * 1000)}.json"
            (OUT / name).write_text(json.dumps(d))
            return self._reply(200, {"ok": True})
        if self.path == "/api/delete":
            pid = str(d.get("player_id", ""))
            if pid.isalnum():
                for f in OUT.glob(f"{pid}_*.json"):
                    f.unlink()
            return self._reply(200, {"ok": True})
        return self._reply(404, {"ok": False})


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT") or (sys.argv[1] if len(sys.argv) > 1 else 8000))   # PORT: set by preview tools
    print(f"serving web/dist with fake /api on http://localhost:{port}")
    ThreadingHTTPServer(("", port), partial(Handler, directory=str(ROOT / "web" / "dist"))).serve_forever()
