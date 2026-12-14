"""Fuentes publicas, creditos y cache acotada para la pantalla personal."""
from __future__ import annotations

import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, urljoin, urlsplit
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from PIL import Image, ImageOps

PROVIDERS = {"bing": "Bing · fondo diario", "nasa": "NASA · la Tierra", "hubble": "ESA/Hubble · universo", "apod": "NASA · astronomía del día"}
ALLOWED = {"www.bing.com", "images-api.nasa.gov", "images-assets.nasa.gov", "science.nasa.gov", "assets.science.nasa.gov", "esahubble.org", "www.esahubble.org", "cdn.esahubble.org"}
REFRESH_SECONDS = 12 * 3600
LIMITS = {"bing": 24, "nasa": 30, "hubble": 18, "apod": 12}
TECHNICAL = re.compile(r"spectrum|spectra|chart|diagram|annotated|compass|artist|over time|image comparison|and Webb MIRI images", re.I)


def fetch(url, limit=8_000_000):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED or parsed.username or parsed.password:
        raise ValueError("Fuente fuera de la lista permitida")
    # curl usa los certificados del sistema en Windows; no se omite la verificacion TLS.
    result = subprocess.run(["curl.exe" if os.name == "nt" else "curl", "--fail", "--silent", "--show-error", "--location", "--proto", "=https", "--proto-redir", "=https", "--connect-timeout", "8", "--max-time", "30", "--max-filesize", str(limit), url], capture_output=True, timeout=35)
    if result.returncode or len(result.stdout) > limit:
        raise RuntimeError("La fuente no respondió o excedió el tamaño permitido")
    return result.stdout


def text(value):
    return " ".join(BeautifulSoup(str(value or ""), "html.parser").get_text(" ").split())


def bing():
    data = json.loads(fetch("https://www.bing.com/HPImageArchive.aspx?format=js&idx=0&n=8&mkt=es-ES"))
    result = []
    for item in data.get("images", []):
        # Solo fondos que Bing marca como descargables. No se elude una restriccion.
        if item.get("wp") is not True:
            continue
        url = urljoin("https://www.bing.com", item["url"])
        stable = re.search(r"OHR\.([^_&]+)", item["url"])
        result.append({"id": "bing-" + (stable[1] if stable else item["startdate"]), "title": item.get("title") or "Paisaje del día", "credit": item["copyright"], "url": url, "source": item.get("copyrightlink") or "https://www.bing.com/", "category": "Paisajes", "provider": "bing", "published": item["startdate"], "requiresCredit": True, "license": "Fondo personal · Bing"})
    return result


def nasa():
    result = []
    for query in ["earth horizon ISS", "aurora space station", "earth observation ocean"]:
        selected = 0
        url = "https://images-api.nasa.gov/search?" + urlencode({"q": query, "media_type": "image", "page_size": 35})
        for item in json.loads(fetch(url))["collection"]["items"]:
            data = item["data"][0]
            title = text(data.get("title"))
            if re.search(r"insignia|logo|patch|portrait|crew pose|astronaut.*(?:works|poses|spacewalk)|press conference|illustration|artist.s", title, re.I):
                continue
            # ISS y observaciones de NASA; se excluyen obras con copyright ajeno indicado.
            if re.search(r"copyright|©|getty|shutterstock", data.get("description", ""), re.I):
                continue
            links = [x for x in item.get("links", []) if x.get("render") == "image" and 1100 <= x.get("width", 0) <= 2000 and x.get("width", 0) >= x.get("height", 1) * 1.15]
            if not links:
                continue
            image = min(links, key=lambda x: abs(x["width"]-1920))
            credit = "NASA" + (" / " + text(data["photographer"]) if data.get("photographer") else " / " + data.get("center", "ISS"))
            result.append({"id": "nasa-"+data["nasa_id"], "title": title, "credit": credit, "url": image["href"], "source": "https://images.nasa.gov/details/"+data["nasa_id"], "category": "Tierra", "provider": "nasa", "published": data.get("date_created", ""), "requiresCredit": True, "license": "NASA · uso de imágenes"})
            selected += 1
            if selected >= 8:
                break
    return list({item["id"]: item for item in result}.values())[:24]


def hubble():
    root = ET.fromstring(fetch("https://esahubble.org/images/feed/"))
    candidates = [item for item in root.findall("./channel/item") if not TECHNICAL.search(item.findtext("title") or "")][:18]
    def details(item):
        enclosure = item.find("enclosure")
        if enclosure is None:
            return None
        source = item.findtext("link")
        page = BeautifulSoup(fetch(source), "html.parser")
        credit = page.select_one(".credit")
        if not credit:
            return None
        credit_text = credit.get_text(" ", strip=True)
        return {"id": "hubble-"+source.rstrip("/").split("/")[-1], "title": item.findtext("title"), "credit": credit_text, "url": enclosure.attrib["url"], "source": source, "category": "Astronomía", "provider": "hubble", "published": item.findtext("pubDate"), "requiresCredit": True, "license": "CC BY 4.0 · encuadre adaptado", "licenseUrl": "https://creativecommons.org/licenses/by/4.0/"}
    result = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for future in [pool.submit(details, item) for item in candidates]:
            try:
                item = future.result()
                if item:
                    result.append(item)
            except Exception:
                continue
    if candidates and not result:
        raise RuntimeError("No se pudieron leer los créditos de Hubble")
    return result


def apod():
    result = []
    for item in json.loads(fetch("https://science.nasa.gov/wp-json/wp/v2/apod-basic?per_page=25")):
        if item.get("media_type") != "image" or item.get("copyright"):
            continue
        credit = text(item.get("credit"))
        if not re.search(r"NASA|ESA|STScI|JPL|NOIRLab", credit, re.I):
            continue
        url = item.get("hdurl", "")
        if urlsplit(url).hostname not in ALLOWED:
            continue
        result.append({"id": "apod-"+item["date"], "title": text(item["title"]), "credit": credit, "url": url, "source": item.get("permalink") or item["url"], "category": "Astronomía", "provider": "apod", "published": item["date"], "requiresCredit": True, "license": "NASA · uso de imágenes"})
    return result[:8]


class FeedManager:
    def __init__(self, root: Path, on_change):
        self.root, self.on_change = root, on_change
        self.assets, self.state = root / "web" / "assets", root / "state"
        self.lock, self.wake = threading.RLock(), threading.Event()
        self.running = False
        self.status = {"refreshing": False, "lastRefresh": None, "nextRefresh": None, "providers": {key: {"name": name, "count": 0, "error": None} for key, name in PROVIDERS.items()}}
        self.items = []
        try:
            cache = json.loads((self.state / "gallery-cache.json").read_text(encoding="utf-8"))
            self.items = [i for i in cache["items"] if self.safe_file(i.get("file", "")).is_file()]
            self.status.update(cache["status"], refreshing=False)
        except (OSError, ValueError, KeyError):
            pass

    def safe_file(self, filename):
        path = (self.assets / filename).resolve()
        if not filename.startswith("remote-") or path.parent != self.assets.resolve():
            raise ValueError("Nombre de cache no valido")
        return path

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.status))

    def request_refresh(self):
        with self.lock:
            if self.running:
                return False
            self.wake.set()
            return True

    def cache_image(self, item):
        filename = "remote-"+hashlib.sha256(item["url"].encode()).hexdigest()[:24]+".jpg"
        path = self.safe_file(filename)
        if not path.is_file():
            data = fetch(item["url"], 12_000_000)
            with Image.open(io.BytesIO(data)) as original:
                minimum_ratio = .8 if item["provider"] == "hubble" else 1.1
                if original.width < 900 or original.height < 500 or original.width / original.height < minimum_ratio or original.width * original.height > 40_000_000:
                    return None
                original.load()
                image = ImageOps.exif_transpose(original).convert("RGB")
                image.thumbnail((1920, 1280), Image.Resampling.LANCZOS)
                temporary = path.with_suffix(".tmp")
                image.save(temporary, "JPEG", quality=88, optimize=True)
                temporary.replace(path)
        return {**item, "file": filename, "src": "/assets/"+filename, "position": "center", "cachedAt": time.time()}

    def refresh(self):
        with self.lock:
            if self.running:
                return
            self.running = True
            self.status["refreshing"] = True
        try:
            for key, collector in [("bing", bing), ("nasa", nasa), ("hubble", hubble), ("apod", apod)]:
                try:
                    candidates = collector()
                    with ThreadPoolExecutor(max_workers=4) as pool:
                        futures = [pool.submit(self.cache_image, item) for item in candidates]
                        fresh = []
                        failed = 0
                        for future in futures:
                            try:
                                image = future.result()
                                if image:
                                    fresh.append(image)
                            except Exception:
                                failed += 1
                    if candidates and not fresh:
                        raise RuntimeError("Sin imágenes compatibles; se conserva la última colección")
                    with self.lock:
                        previous = [i for i in self.items if i["provider"] == key and (key != "hubble" or not TECHNICAL.search(i["title"]))]
                        fresh_ids = {i["id"] for i in fresh}
                        merged = (fresh + [i for i in previous if i["id"] not in fresh_ids])[:LIMITS[key]]
                        self.items = [i for i in self.items if i["provider"] != key] + merged
                        self.status["providers"][key].update(count=len(merged), error=(f"{failed} descargas omitidas" if failed else None), note=("Sin novedades de uso público compatibles" if not candidates else None), lastSuccess=time.time())
                        self.publish()
                except Exception as error:
                    with self.lock:
                        self.status["providers"][key]["error"] = str(error)[:180]
                        self.publish()
            with self.lock:
                now = time.time()
                self.status.update(lastRefresh=now, nextRefresh=now+REFRESH_SECONDS)
                self.cleanup()
        finally:
            with self.lock:
                self.running = False
                self.status["refreshing"] = False
                self.publish()

    def publish(self):
        temporary = self.state / "gallery-cache.tmp"
        temporary.write_text(json.dumps({"items": self.items, "status": self.status}, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.state / "gallery-cache.json")
        self.on_change(list(self.items))

    def cleanup(self):
        keep = {i["file"] for i in self.items}
        for path in self.assets.glob("remote-*.jpg"):
            # Margen para paginas que aun estan terminando de mostrar la tanda previa.
            if path.name not in keep and time.time()-path.stat().st_mtime > 86400:
                self.safe_file(path.name).unlink(missing_ok=True)

    def run(self, stop):
        while not stop.is_set():
            due = self.status.get("nextRefresh") or 0
            if self.wake.is_set() or time.time() >= due:
                self.wake.clear()
                self.refresh()
            self.wake.wait(5)
