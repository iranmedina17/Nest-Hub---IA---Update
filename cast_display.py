"""Carga la pantalla mediante DashCast. No modifica el firmware del Nest."""
import argparse
import json
import threading
import time
import urllib.request
import uuid

import pychromecast
from pychromecast.controllers.dashcast import DashCastController


def receiver_state(target):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f"http://{target}:8008/setup/eureka_info", timeout=3) as response:
        info = json.load(response)
    identifier = uuid.UUID(info["ssdp_udn"].replace("uuid:", ""))
    cast = pychromecast.get_chromecast_from_host((target, 8009, identifier, "Google Nest Hub", info.get("name")), tries=1, timeout=5)
    try:
        cast.wait(timeout=7)
        return {"app_id": cast.status.app_id, "name": cast.status.display_name, "standby": cast.status.is_stand_by}
    finally:
        cast.disconnect(timeout=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--url")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--confirm-url", default="http://127.0.0.1:19876/api/status")
    args = parser.parse_args()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(f"http://{args.target}:8008/setup/eureka_info", timeout=5) as response:
        info = json.load(response)
    identifier = info.get("ssdp_udn", "").replace("uuid:", "")
    if not identifier:
        raise RuntimeError("No se pudo identificar el Nest")
    cast = pychromecast.get_chromecast_from_host((args.target, 8009, uuid.UUID(identifier), "Google Nest Hub", info.get("name", "Nest Hub")), tries=2, retry_wait=2, timeout=10)
    try:
        cast.wait(timeout=12)
        print(json.dumps({"connected": True, "name": cast.name, "app_before": cast.status.app_id}), flush=True)
        if args.stop:
            cast.quit_app(timeout=10)
            print(json.dumps({"stopped": True}), flush=True)
            return
        if not args.url:
            raise ValueError("Falta la direccion de la pantalla")
        if cast.status.app_id == "84912283":
            cast.quit_app(timeout=10)
            time.sleep(.7)
        controller = DashCastController()
        cast.register_handler(controller)
        completed = threading.Event()
        outcome = {}
        def callback(success, response):
            outcome.update(success=bool(success))
            completed.set()
        launched_at = time.time()
        controller.load_url(args.url, force=True, callback_function=callback)
        # La navegacion directa abandona el canal de respuesta de DashCast.
        # La prueba fiable es el aviso enviado por nuestra pagina desde el Nest.
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            try:
                with opener.open(args.confirm_url, timeout=2) as response:
                    status = json.load(response)
                nest = status.get("nest")
                if nest and nest.get("ip") == args.target and nest.get("lastSeen", 0) >= launched_at:
                    print(json.dumps({"sent": True, "confirmed_by": "nest_page_heartbeat", "viewport": [nest.get("width"), nest.get("height")], "clockSize": nest.get("clockSize")}), flush=True)
                    return
            except (OSError, ValueError):
                pass
            time.sleep(.4)
        raise RuntimeError("No se recibio confirmacion de carga de la pantalla desde el Nest")
    finally:
        cast.disconnect(timeout=5)


if __name__ == "__main__":
    main()
