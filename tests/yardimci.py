"""Testlerin ortak yardımcıları (test değildir)."""
import json
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

import requests

from kg import ana, ortak

KOK = Path(__file__).resolve().parent.parent


class Yanit:
    def __init__(self, kod, govde=None):
        self.status_code, self._g = kod, govde
    def json(self): return self._g
    def raise_for_status(self):
        if self.status_code >= 400: raise RuntimeError(self.status_code)


def gemini_govde(veri):
    return {"candidates": [{"content": {"parts": [{"text": json.dumps(veri)}]}}]}


def gemini_girdisi(k: dict) -> list:
    """Sahte Gemini'ye gönderilen istekteki haber listesini çıkarır (özet isteğinde boş liste)."""
    metin = k["json"]["contents"][0]["parts"][0]["text"]
    return json.loads(metin.split("işle):\n", 1)[1]) if "işle):" in metin else []


def _fixture_getir(url, dosya=None):
    p = ortak.FIXTURE / (dosya or "")
    if p.is_file():
        return p.read_bytes()
    raise FileNotFoundError(dosya)


def calistir_yz(post, ortam: dict) -> Path:
    """Canlı mod gibi (DEMO kapalı) ama internetsiz: kaynaklar örnek dosyalardan, Gemini sahte `post` ile."""
    veri = Path(tempfile.mkdtemp())
    with mock.patch.object(ortak, "VERI", veri), mock.patch.object(ortak, "DEMO", False), \
         mock.patch.object(ortak, "getir", _fixture_getir), mock.patch.object(requests, "post", post), \
         mock.patch.object(time, "sleep", lambda s: None), mock.patch.dict("os.environ", ortam, clear=False):
        ana.calistir()
    return veri


def demo_calistir() -> Path:
    veri = Path(tempfile.mkdtemp())
    with mock.patch.object(ortak, "VERI", veri), mock.patch.object(ortak, "DEMO", True):
        ana.calistir()
    return veri


@contextmanager
def demo_modu():
    with mock.patch.object(ortak, "DEMO", True):
        yield


def oku(veri: Path, ad: str):
    return json.loads((veri / ad).read_text(encoding="utf-8"))
