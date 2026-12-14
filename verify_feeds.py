"""Prueba la cache y la continuidad sin red; no conecta con un Nest real."""
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from PIL import Image
import feeds


def image_bytes(size=(1600, 900)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "#183b45").save(buffer, "JPEG")
    return buffer.getvalue()


def main():
    with tempfile.TemporaryDirectory(prefix="nest-reloj-test-") as temporary:
        root = Path(temporary).resolve()
        assert root.parent == Path(tempfile.gettempdir()).resolve()
        (root / "state").mkdir()
        (root / "web" / "assets").mkdir(parents=True)
        updates = []
        manager = feeds.FeedManager(root, updates.append)
        def candidate(provider):
            return {"id": provider+"-example", "provider": provider, "title": "Earth from orbit", "credit": "NASA", "url": "https://images-assets.nasa.gov/"+provider+".jpg", "source": "https://images.nasa.gov/"}
        patches = [patch.object(feeds, provider, return_value=[candidate(provider)]) for provider in feeds.PROVIDERS]
        for item in patches:
            item.start()
        try:
            with patch.object(feeds, "fetch", return_value=image_bytes()):
                manager.refresh()
            assert len(manager.items) == 4
            for item in manager.items:
                assert manager.safe_file(item["file"]).is_file()
                with Image.open(manager.safe_file(item["file"])) as image:
                    image.verify()
            restored = feeds.FeedManager(root, lambda items: None)
            assert len(restored.items) == 4, "No recupera la galeria al reiniciar"
            before = {item["id"] for item in manager.items}
            with patch.object(feeds, "fetch", side_effect=OSError("Sin conexion")):
                # URL nueva para que la prueba no se resuelva con la cache anterior.
                for provider in feeds.PROVIDERS:
                    getattr(feeds, provider).return_value = [{**candidate(provider), "url": candidate(provider)["url"]+"?new=1"}]
                manager.refresh()
            assert {item["id"] for item in manager.items} == before
            assert not manager.snapshot()["refreshing"]
            assert all(p["error"] for p in manager.snapshot()["providers"].values())
            with patch.object(feeds, "fetch", return_value=image_bytes((150, 150))):
                assert manager.cache_image({**candidate("nasa"), "url": "https://images-assets.nasa.gov/small.jpg"}) is None
            try:
                manager.safe_file("../private.jpg")
                raise AssertionError("Acepta una ruta fuera de la cache")
            except ValueError:
                pass
        finally:
            for item in patches:
                item.stop()
    try:
        feeds.fetch("http://127.0.0.1/private")
        raise AssertionError("Acepta una fuente no permitida")
    except ValueError:
        pass
    print(json.dumps({"cache_restart": True, "offline_fallback": True, "invalid_images_filtered": True, "paths_and_sources_checked": True}))


if __name__ == "__main__":
    main()
