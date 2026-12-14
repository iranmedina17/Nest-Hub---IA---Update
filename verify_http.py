"""Verifica el control local y el visor en puertos temporales, sin Cast ni Internet."""
import json
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import urllib.error
import urllib.request

import app


def main():
    class QuietHandler(app.Handler):
        def log_message(self, *args):
            pass

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    servers = []
    with tempfile.TemporaryDirectory(prefix="nest-reloj-http-") as temporary:
        assert Path(temporary).resolve().parent == Path(tempfile.gettempdir()).resolve()
        app.STATE = Path(temporary)
        app.FEEDS = SimpleNamespace(snapshot=lambda: {"providers": {}})
        for control in [False, True]:
            server = app.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler)
            server.is_control = control
            servers.append(server)
            threading.Thread(target=server.serve_forever, daemon=True).start()
        display, control = ["http://127.0.0.1:"+str(s.server_port) for s in servers]
        app.ARGS = SimpleNamespace(target="192.0.2.1", control_port=servers[1].server_port)
        app.DISPLAY_URL = display+"/"

        def request(base, path, body=None, origin=None):
            headers = {}
            if body is not None:
                headers["Content-Type"] = "application/json"
                body = json.dumps(body).encode()
            if origin:
                headers["Origin"] = origin
            try:
                with opener.open(urllib.request.Request(base+path, data=body, headers=headers), timeout=3) as response:
                    return response.status, response.read()
            except urllib.error.HTTPError as error:
                return error.code, error.read()
        try:
            assert request(display, "/")[0] == 200
            assert request(control, "/")[0] == 200
            assert request(display, "/api/config")[0] == 200
            for path in ["/control.html", "/control.js", "/state/config.json", "/app.py", "/assets/../app.py"]:
                assert request(display, path)[0] == 404, path
            assert request(display, "/api/cast", {}, display)[0] == 403
            assert request(control, "/api/cast", {})[0] == 403
            assert request(control, "/api/config", {}, "https://example.com")[0] == 403
            code, body = request(control, "/api/config", {"clockSize": 168, "randomOrder": True}, control)
            assert code == 200 and json.loads(body)["clockSize"] == 168
            assert request(control, "/api/config", {"position": "invalid"}, control)[0] == 400
            assert request(control, "/api/config", {"clockSize": "big"}, control)[0] == 400
            assert json.loads(request(control, "/api/status")[1])["nest"] is None
        finally:
            for server in servers:
                server.shutdown()
                server.server_close()
    print(json.dumps({"display_and_control": True, "private_files_hidden": True, "control_origin_required": True, "config_validation": True}))


if __name__ == "__main__":
    main()
