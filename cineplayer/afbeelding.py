"""
CinePlayer — een afbeelding over de film, het deel zonder Qt (wens van de eigenaar, 8 december 2026:
"ook wil ik een afbeelding kunnen plaatsen als overlay. met als het een png is transparantie").

De afbeelding wordt op het paneel geüpload en staat daar in `data/afbeeldingen/`. De opdracht noemt alleen
de naam van het bestand: de eerste 16 tekens van het controlegetal (SHA-256) van de inhoud plus de extensie,
bijvoorbeeld `3f2a9c0d1b7e4a55.png`. De laptop haalt het bestand zelf op bij het paneel (met de API-sleutel,
`api.php?action=afbeelding_bestand&naam=…`), kijkt of de inhoud bij de naam hoort en bewaart het in
`afbeeldingen/` (niet in git). Dezelfde naam is dus altijd dezelfde afbeelding: wat er al staat hoeft nooit
opnieuw opgehaald, en van buiten kan er geen ander pad of ander bestand in komen.

`plek()` rekent uit waar de afbeelding komt: `s` is hoe groot (procent van het scherm: de afbeelding past
binnen dat deel van de breedte én van de hoogte, 100 = zo groot als op het scherm past), `x` en `y` de plek
binnen de vrije ruimte (-50 = tegen de linker- of bovenrand, 0 = midden, 50 = tegen de rechter- of
onderrand). Net als bij de eigen tekst kan hij zo nooit van het scherm af.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Iterable

_log = logging.getLogger("cineplayer.afbeelding")

MAP = Path(__file__).resolve().parent.parent / "afbeeldingen"
MAX_BYTES = 12 * 1024 * 1024        # ruimer dan het paneel toelaat (8 MB); meer wordt niet binnengehaald
BEWAAR = 20                         # zoveel afbeeldingen blijven op de laptop staan; de oudste gaan weg
_NAAM = re.compile(r"[0-9a-f]{16}\.(png|jpg|gif|webp)")


class AfbeeldingFout(Exception):
    """Ophalen mislukt; de tekst is bedoeld voor het paneel."""


def naam_ok(naam: object) -> bool:
    """Is dit een naam zoals het paneel ze uitgeeft? (Zelfde regel als clean_afbeelding_naam() in php/lib.php.)"""
    return isinstance(naam, str) and _NAAM.fullmatch(naam) is not None


def soort_van(data: bytes) -> str | None:
    """png, jpg, gif of webp, afgelezen aan het begin van het bestand (niet aan de naam); None = iets anders."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def naam_voor(data: bytes) -> str:
    """De naam die het paneel dit bestand geeft (zoals afbeelding_bewaar() in php/lib.php). ValueError als het
    geen afbeelding van een bekende soort is."""
    soort = soort_van(data)
    if soort is None:
        raise ValueError("geen PNG, JPG, GIF of WebP")
    return f"{hashlib.sha256(data).hexdigest()[:16]}.{soort}"


def pad_van(naam: str, map_: Path | None = None) -> Path:
    if not naam_ok(naam):
        raise ValueError(f"geen naam van een afbeelding: {naam!r}")
    return (map_ or MAP) / naam


def bestand_url(server_url: str, naam: str) -> str:
    """Het adres van de afbeelding op het paneel: hetzelfde api.php als waar de speler zich meldt."""
    if not naam_ok(naam):
        raise ValueError(f"geen naam van een afbeelding: {naam!r}")
    u = urllib.parse.urlsplit(server_url)
    if u.scheme not in ("http", "https") or not u.netloc:
        raise AfbeeldingFout("geen adres van het paneel ingesteld")
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path, f"action=afbeelding_bestand&naam={naam}", ""))


def haal_op(server_url: str, api_key: str, naam: str, doel: Path | None = None, *, timeout: float = 20.0) -> Path:
    """De afbeelding ophalen bij het paneel en bewaren. Pas als de inhoud bij de naam hoort komt hij op zijn
    plek; anders blijft er niets achter."""
    doel = doel or pad_van(naam)
    url = bestand_url(server_url, naam)
    req = urllib.request.Request(url, headers={"X-Api-Key": api_key, "User-Agent": "CinePlayer/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise AfbeeldingFout("de afbeelding staat niet meer op het paneel") from e
        if e.code in (401, 403):
            raise AfbeeldingFout("het paneel weigert de API-sleutel") from e
        raise AfbeeldingFout(f"het paneel geeft een fout (HTTP {e.code})") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise AfbeeldingFout("geen verbinding met het paneel") from e
    if len(data) > MAX_BYTES:
        raise AfbeeldingFout("de afbeelding is te groot")
    if hashlib.sha256(data).hexdigest()[:16] != naam[:16]:
        raise AfbeeldingFout("het bestand van het paneel klopt niet met de naam")
    tmp = doel.with_name(doel.name + ".nieuw")
    try:
        doel.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(data)
        os.replace(tmp, doel)
    except OSError as e:
        tmp.unlink(missing_ok=True)
        raise AfbeeldingFout(f"bewaren op de laptop mislukt: {e}") from e
    _log.info("afbeelding opgehaald: %s (%.1f MB)", naam, len(data) / 1e6)
    return doel


def ruim_op(map_: Path | None = None, houd: str | Iterable[str] = "", maximum: int = BEWAAR) -> int:
    """Oude afbeeldingen weggooien: de nieuwste `maximum` blijven, en `houd` (één naam of meer) altijd. Geeft het
    aantal terug."""
    houd = {houd} if isinstance(houd, str) else set(houd)
    map_ = map_ or MAP
    try:
        bestanden = sorted((p for p in map_.iterdir() if p.is_file() and naam_ok(p.name)),
                           key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return 0
    weg = 0
    for p in bestanden[maximum:]:
        if p.name in houd:
            continue
        try:
            p.unlink()
            weg += 1
        except OSError:
            pass
    return weg


def plek(w: int, h: int, bw: int, bh: int, s: float, x: float, y: float) -> tuple[int, int, int, int]:
    """Waar de afbeelding (bw × bh) komt op een scherm van w × h: (links, boven, breedte, hoogte) in pixels."""
    if min(w, h, bw, bh) <= 0:
        return 0, 0, 0, 0
    deel = max(1.0, min(100.0, float(s))) / 100.0
    schaal = min(w * deel / bw, h * deel / bh)
    tw, th = max(1, min(w, round(bw * schaal))), max(1, min(h, round(bh * schaal)))
    links = round((w - tw) * (0.5 + max(-50.0, min(50.0, float(x))) / 100.0))
    boven = round((h - th) * (0.5 + max(-50.0, min(50.0, float(y))) / 100.0))
    return links, boven, tw, th
