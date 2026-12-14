"""Pantalla local de arte y reloj. El control solo escucha en localhost."""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from feeds import FeedManager

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
STATE = ROOT / "state"
STATE.mkdir(exist_ok=True)
LOCK = threading.RLock()
DEFAULT = {"clockSize": 124, "dim": 0.14, "interval": 120, "position": "bottom-left", "hour24": True, "showDate": True, "showCredit": True, "imageIndex": 0, "autoRotate": True, "autoReturn": True, "randomOrder": True}
SEEDS = json.loads((ROOT / "gallery.json").read_text(encoding="utf-8"))
for seed in SEEDS:
    seed.update(provider="nasa", requiresCredit=True)
GALLERY = list(SEEDS)
try:
    cached = json.loads((STATE / "gallery-cache.json").read_text(encoding="utf-8"))["items"]
    GALLERY += [i for i in cached if (WEB / "assets" / i["file"]).is_file()]
except (OSError, ValueError, KeyError, TypeError):
    pass
CLIENTS: dict = {}
CAST_STATE = {"state": "idle", "message": "Lista para mostrar en el Nest"}
META = {"imageRevision": 0}
AUTO = {"paused": False, "idleSince": None, "lastAttempt": 0, "lastApp": None, "lastChecked": None}
SERVERS: list = []
STOP = threading.Event()


def normalize(data):
    clean = dict(DEFAULT)
    for key, lo, hi, integer in [("clockSize", 72, 190, True), ("dim", 0, 0.65, False), ("interval", 15, 1800, True), ("imageIndex", 0, len(GALLERY) - 1, True)]:
        value = data.get(key, clean[key])
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"Valor no valido: {key}")
        value = min(hi, max(lo, value))
        clean[key] = int(value) if integer else float(value)
    for key in ["hour24", "showDate", "showCredit", "autoRotate", "autoReturn", "randomOrder"]:
        value = data.get(key, clean[key])
        if not isinstance(value, bool):
            raise ValueError(f"Valor no valido: {key}")
        clean[key] = value
    position = data.get("position", clean["position"])
    if position not in ["bottom-left", "bottom-right", "center"]:
        raise ValueError("Posicion no valida")
    clean["position"] = position
    return clean


try:
    CONFIG = normalize(json.loads((STATE / "config.json").read_text(encoding="utf-8")))
except (OSError, ValueError, TypeError):
    CONFIG = dict(DEFAULT)


def update_gallery(items):
    with LOCK:
        selected = GALLERY[min(CONFIG["imageIndex"], len(GALLERY)-1)]["id"]
        order = {"bing": 0, "nasa": 1, "hubble": 2, "apod": 3}
        GALLERY[:] = SEEDS + sorted(items, key=lambda i: order.get(i.get("provider"), 4))
        CONFIG["imageIndex"] = next((n for n, image in enumerate(GALLERY) if image["id"] == selected), 0)
        temporary = STATE / "config.tmp"
        temporary.write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")
        temporary.replace(STATE / "config.json")
        META["galleryRevision"] = hashlib.sha256(json_bytes([(i["id"], i["src"]) for i in GALLERY])).hexdigest()[:16]


def local_ip(target):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as connection:
        connection.connect((target, 8009))
        return connection.getsockname()[0]


def cast_worker(action):
    with LOCK:
        AUTO["paused"] = action == "stop"
        AUTO["idleSince"] = None
        CAST_STATE.update(state="busy", message="Conectando con el Nest Hub…" if action == "start" else "Volviendo a la pantalla habitual…")
        CLIENTS.pop(ARGS.target, None)
    command = [sys.executable, str(ROOT / "cast_display.py"), "--target", ARGS.target]
    if action == "start":
        command += ["--url", DISPLAY_URL, "--confirm-url", f"http://127.0.0.1:{ARGS.control_port}/api/status"]
    else:
        command += ["--stop"]
    try:
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=50)
        (STATE / "cast.log").write_text(result.stdout + "\n" + result.stderr, encoding="utf-8")
        if result.returncode:
            raise RuntimeError("No se pudo iniciar Cast. Revisa la conexion del Nest y vuelve a intentar.")
        with LOCK:
            if action == "stop":
                CLIENTS.pop(ARGS.target, None)
            CAST_STATE.update(state="waiting" if action == "start" else "idle", message="Esperando confirmacion de la pantalla…" if action == "start" else "Pantalla habitual · recuperacion en pausa")
    except Exception as error:
        with LOCK:
            CAST_STATE.update(state="error", message=str(error))


def auto_return_worker():
    from cast_display import receiver_state
    while not STOP.wait(8):
        with LOCK:
            if not CONFIG["autoReturn"] or AUTO["paused"] or CAST_STATE["state"] == "busy":
                AUTO["idleSince"] = None
                continue
        try:
            receiver = receiver_state(ARGS.target)
        except Exception:
            continue
        with LOCK:
            AUTO.update(lastApp=receiver["app_id"], lastChecked=time.time())
            # Solo el receptor en reposo; no se sustituye otro receptor Cast.
            if receiver["app_id"] not in (None, "E8C28D3C", "EurekaIdleScreen"):
                AUTO["idleSince"] = None
                continue
            if AUTO["idleSince"] is None:
                AUTO["idleSince"] = time.time()
            ready = time.time() - AUTO["idleSince"] >= 15
            if ready and time.time()-AUTO["lastAttempt"] >= 60 and CONFIG["autoReturn"] and not AUTO["paused"] and CAST_STATE["state"] != "busy":
                AUTO["lastAttempt"] = time.time()
                CAST_STATE.update(state="busy", message="Recuperando la pantalla…")
                threading.Thread(target=cast_worker, args=("start",), daemon=True).start()


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False).encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        path = urlsplit(self.path).path
        if path not in ["/api/config", "/api/status", "/api/heartbeat"]:
            print(f"{self.client_address[0]} {fmt % args}", flush=True)

    def send_data(self, status, body, content_type="application/json; charset=utf-8", cache="no-store"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        if not self.server.is_control:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/config":
            with LOCK:
                data = {**CONFIG, **META, "gallery": GALLERY, "timezone": "America/Guayaquil"}
            return self.send_data(200, json_bytes(data))
        if path == "/health":
            return self.send_data(200, json_bytes({"app": "nest-reloj", "ok": True, "target": ARGS.target}))
        if path == "/api/status" and self.server.is_control:
            feeds = FEEDS.snapshot()
            with LOCK:
                clients = [dict(value, ip=ip, age=round(time.time()-value["lastSeen"], 1)) for ip, value in CLIENTS.items()]
                nest = next((c for c in clients if c["ip"] == ARGS.target and c["age"] < 45), None)
                status = dict(CAST_STATE)
                auto = {"enabled": CONFIG["autoReturn"], **AUTO}
            receiver_idle = auto["lastApp"] in (None, "E8C28D3C", "EurekaIdleScreen") and auto["lastChecked"] and nest and auto["lastChecked"] > nest["lastSeen"]
            if nest and not receiver_idle and status["state"] != "busy":
                status.update(state="connected", message="Mostrando en el Nest Hub")
            return self.send_data(200, json_bytes({"cast": status, "clients": clients, "nest": nest, "displayUrl": DISPLAY_URL, "autoReturn": auto, "feeds": feeds, "imageCount": len(GALLERY)}))
        if path == "/":
            path = "/control.html" if self.server.is_control else "/index.html"
        allowed = {"/index.html", "/display.js", "/display.css", "/control.html", "/control.js", "/control.css"}
        if path not in allowed and not path.startswith("/assets/"):
            return self.send_data(404, b"Not found", "text/plain")
        if not self.server.is_control and path.startswith("/control"):
            return self.send_data(404, b"Not found", "text/plain")
        candidate = (WEB / path.lstrip("/")).resolve()
        if not candidate.is_relative_to(WEB.resolve()) or not candidate.is_file():
            return self.send_data(404, b"Not found", "text/plain")
        media_type = mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
        if candidate.suffix in [".html", ".js", ".css"]:
            media_type += "; charset=utf-8"
        self.send_data(200, candidate.read_bytes(), media_type, "public, max-age=86400" if path.startswith("/assets/") else "no-store")

    def do_POST(self):
        path = urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError("Peticion demasiado grande")
            if self.headers.get_content_type() != "application/json":
                raise ValueError("Se requiere JSON")
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                raise ValueError("Se requiere un objeto")
            if path == "/api/heartbeat":
                with LOCK:
                    CLIENTS[self.client_address[0]] = {"lastSeen": time.time(), "width": data.get("width"), "height": data.get("height"), "clockSize": data.get("clockSize"), "clock": str(data.get("clock", ""))[:30], "image": str(data.get("image", ""))[:120], "imageId": str(data.get("imageId", ""))[:160], "queueRemaining": data.get("queueRemaining")}
                return self.send_data(200, b'{"ok":true}')
            expected_hosts = {f"127.0.0.1:{ARGS.control_port}", f"localhost:{ARGS.control_port}"}
            origin = self.headers.get("Origin", "")
            if not self.server.is_control or self.client_address[0] != "127.0.0.1" or self.headers.get("Host") not in expected_hosts or origin not in {"http://"+h for h in expected_hosts}:
                return self.send_data(403, b'{"error":"Control local solamente"}')
            if path == "/api/config":
                with LOCK:
                    was_auto_enabled = CONFIG["autoReturn"]
                    clean = normalize({**CONFIG, **data})
                    temporary = STATE / "config.tmp"
                    temporary.write_text(json.dumps(clean, indent=2), encoding="utf-8")
                    temporary.replace(STATE / "config.json")
                    CONFIG.clear()
                    CONFIG.update(clean)
                    if "imageIndex" in data:
                        META["imageRevision"] += 1
                    if not was_auto_enabled and clean["autoReturn"]:
                        AUTO["paused"] = False
                return self.send_data(200, json_bytes(clean))
            if path in ["/api/cast", "/api/stop-cast"]:
                with LOCK:
                    if CAST_STATE["state"] == "busy":
                        return self.send_data(409, b'{"error":"Conexion en curso"}')
                    CAST_STATE.update(state="busy")
                threading.Thread(target=cast_worker, args=("start" if path == "/api/cast" else "stop",), daemon=True).start()
                return self.send_data(202, b'{"ok":true}')
            if path == "/api/refresh-gallery":
                return self.send_data(202, json_bytes({"queued": FEEDS.request_refresh()}))
            if path == "/api/shutdown":
                self.send_data(200, b'{"ok":true}')
                STOP.set()
                for server in SERVERS:
                    threading.Thread(target=server.shutdown, daemon=True).start()
                return
            return self.send_data(404, b'{"error":"No encontrado"}')
        except (ValueError, TypeError, KeyError) as error:
            return self.send_data(400, json_bytes({"error": str(error)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True, help="Direccion IPv4 del Nest Hub")
    parser.add_argument("--bind")
    parser.add_argument("--port", type=int, default=19875)
    parser.add_argument("--control-port", type=int, default=19876)
    ARGS = parser.parse_args()
    FEEDS = FeedManager(ROOT, update_gallery)
    update_gallery(FEEDS.items)
    bind = ARGS.bind or local_ip(ARGS.target)
    DISPLAY_URL = f"http://{bind}:{ARGS.port}/"
    for address, port, control in [(bind, ARGS.port, False), ("127.0.0.1", ARGS.control_port, True)]:
        server = ThreadingHTTPServer((address, port), Handler)
        server.daemon_threads = True
        server.is_control = control
        SERVERS.append(server)
    for server in SERVERS:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=auto_return_worker, daemon=True).start()
    threading.Thread(target=FEEDS.run, args=(STOP,), daemon=True).start()
    print(json.dumps({"display": DISPLAY_URL, "control": f"http://127.0.0.1:{ARGS.control_port}/"}), flush=True)
    try:
        STOP.wait()
    except KeyboardInterrupt:
        pass
    finally:
        for server in SERVERS:
            server.server_close()
