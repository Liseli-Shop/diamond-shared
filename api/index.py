import os
import json
import urllib.request
from http.server import BaseHTTPRequestHandler

# Vercel + Upstash give us these automatically
KV_URL = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL") or ""
KV_TOKEN = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN") or ""
KEY = "diamond:state"

DEFAULT_STATE = {"tx": [], "members": [], "settings": {}}

def kv_get():
    if not KV_URL or not KV_TOKEN:
        return None
    try:
        req = urllib.request.Request(
            f"{KV_URL}/get/{KEY}",
            headers={"Authorization": f"Bearer {KV_TOKEN}"}
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())
            val = data.get("result")
            if val:
                return json.loads(val) if isinstance(val, str) else val
            return None
    except Exception:
        return None

def kv_set(state):
    if not KV_URL or not KV_TOKEN:
        return False
    try:
        body = json.dumps({"value": json.dumps(state)}).encode()
        req = urllib.request.Request(
            f"{KV_URL}/set/{KEY}",
            data=body,
            headers={"Authorization": f"Bearer {KV_TOKEN}", "Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status == 200
    except Exception:
        return False

class handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(200, {"ok": True})

    def do_GET(self):
        state = kv_get()
        if state is None:
            state = DEFAULT_STATE
        self._send(200, state)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            new_state = json.loads(raw.decode() or "{}")
            # Merge: keep old if new is empty
            if not new_state:
                self._send(200, {"ok": True})
                return
            kv_set(new_state)
            self._send(200, {"ok": True, "saved": True})
        except Exception as e:
            self._send(500, {"ok": False, "error": str(e)})

    def log_message(self, format, *args):
        return
