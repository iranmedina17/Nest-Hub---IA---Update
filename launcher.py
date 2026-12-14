"""Inicia o detiene exclusivamente el servicio de este proyecto."""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
BASE = "http://127.0.0.1:19876"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(path, data=None):
    headers = {}
    body = None
    if data is not None:
        body = json.dumps(data).encode()
        headers = {"Content-Type": "application/json", "Origin": BASE}
    with OPENER.open(urllib.request.Request(BASE+path, data=body, headers=headers), timeout=3) as response:
        return json.load(response)


def running():
    try:
        return request("/health").get("app") == "nest-reloj"
    except Exception:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--target", help="IP del Nest; se guarda solo en device.json local")
    args = parser.parse_args()
    if args.stop:
        if running():
            request("/api/stop-cast", {})
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline:
                if request("/api/status")["cast"]["state"] != "busy":
                    break
                time.sleep(.5)
            request("/api/shutdown", {})
            print("Servicio detenido.")
        else:
            print("El servicio no estaba iniciado.")
    else:
        if not running():
            device_file = ROOT / "device.json"
            try:
                device = json.loads(device_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                device = {}
            target = args.target or device.get("target")
            if not target and not args.no_browser:
                target = input("Direccion IP del Nest Hub (visible en Google Home): ").strip()
            try:
                target = str(ipaddress.IPv4Address(target))
            except (ValueError, TypeError, ipaddress.AddressValueError):
                raise SystemExit("Indica una IPv4 valida: python launcher.py --target IP_DEL_NEST")
            device_file.write_text(json.dumps({"target": target}, indent=2), encoding="utf-8")
            state = ROOT / "state"
            state.mkdir(exist_ok=True)
            with (state / "server.log").open("ab") as log:
                flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                subprocess.Popen([sys.executable, str(ROOT / "app.py"), "--target", target], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log, creationflags=flags, start_new_session=os.name != "nt")
            for _ in range(30):
                if running():
                    break
                time.sleep(.2)
            else:
                raise SystemExit("No se pudo iniciar. Consulta state/server.log.")
        print("Controles: "+BASE+"/")
        if not args.no_browser:
            webbrowser.open(BASE+"/")
