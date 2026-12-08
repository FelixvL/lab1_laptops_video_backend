"""
CinePlayer — YouTube als achtergrond, het deel zonder Qt.

Het paneel stuurt alleen het nummer van een YouTube-video (11 tekens, bijvoorbeeld `bFivPcgQARo`). De
laptop maakt daar zelf het adres van; er komt dus nooit een vrij adres of een vrije opdracht van buiten.

mpv speelt YouTube af met zijn ingebouwde ytdl-hook, en die heeft het hulpprogramma **yt-dlp** nodig.
De speler haalt dat zelf op (keuze van de eigenaar, 8 december 2026: "Speler haalt het zelf op"):

    hulp/yt-dlp.exe      van https://github.com/yt-dlp/yt-dlp/releases/latest/download/

met controle van het controlegetal (SHA-256) uit het bestand SHA2-256SUMS van dezelfde uitgave. De map
`hulp/` staat niet in git. YouTube verandert geregeld iets waardoor een oude yt-dlp niet meer werkt:
lukt het opzoeken niet en is het bestand ouder dan een dag, dan wordt het één keer vervangen door de
nieuwste en opnieuw geprobeerd.

`zoek(nummer)` vraagt yt-dlp om de titel en de lengte, zonder iets te downloaden. De speler doet dat
vóór hij de film die speelt onderbreekt: bestaat de video niet of is er geen verbinding, dan blijft de
film gewoon doorspelen en staat de reden op het paneel.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

_log = logging.getLogger("cineplayer.youtube")

HULP_DIR = Path(__file__).resolve().parent.parent / "hulp"
RELEASE_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
SOMMEN = "SHA2-256SUMS"
# Hooguit 1080p en liefst H.264 (avc1): dat decodeert de processor van een oude laptop zonder haperen
# (hardware-decoderen staat uit, zie CLAUDE.md hoofdstuk 8). Is er geen H.264, dan wat er wel is.
FORMAAT = "bestvideo[height<=?1080][vcodec^=avc1]+bestaudio/bestvideo[height<=?1080]+bestaudio/best"
BIJWERKEN_NA_S = 24 * 3600          # een yt-dlp die jonger is wordt bij een fout niet opnieuw opgehaald
_ID = re.compile(r"[A-Za-z0-9_-]{11}")
# meldingen van yt-dlp waarbij een nieuwere yt-dlp niets oplost: de video zelf is er niet
_DEFINITIEF = ("video unavailable", "video is unavailable", "private video", "has been removed",
               "is not available", "members-only", "incomplete youtube id", "is not a valid url")


class YoutubeFout(Exception):
    """Opzoeken of ophalen mislukt; de tekst is bedoeld voor het paneel."""


@dataclass(frozen=True)
class Info:
    id: str
    titel: str
    duur: float          # seconden; 0 = onbekend (bijvoorbeeld een live-uitzending)


def video_id(tekst: object) -> str | None:
    """Het nummer van een YouTube-video uit een link (youtube.com/watch?v=…, youtu.be/…, /shorts/…,
    /embed/…, /live/…) of uit het nummer zelf. None als het geen YouTube-video is. Zelfde regels als
    youtube_id() in php/lib.php."""
    if not isinstance(tekst, str):
        return None
    t = tekst.strip()
    if _ID.fullmatch(t):
        return t
    try:
        u = urllib.parse.urlsplit(t if "://" in t else "https://" + t)
        host = (u.hostname or "").lower()
    except ValueError:
        return None
    if u.scheme not in ("http", "https"):
        return None
    for voor in ("www.", "m.", "music."):
        if host.startswith(voor):
            host = host[len(voor):]
            break
    delen = [d for d in u.path.split("/") if d]
    if host == "youtu.be":
        kandidaat = delen[0] if delen else ""
    elif host in ("youtube.com", "youtube-nocookie.com"):
        if delen[:1] == ["watch"]:
            kandidaat = (urllib.parse.parse_qs(u.query).get("v") or [""])[0]
        elif len(delen) >= 2 and delen[0] in ("embed", "shorts", "live", "v"):
            kandidaat = delen[1]
        else:
            kandidaat = ""
    else:
        return None
    return kandidaat if _ID.fullmatch(kandidaat) else None


def kijk_url(yt: str) -> str:
    """Het adres dat mpv krijgt. Alleen voor een nummer dat door video_id() is gekomen."""
    if not _ID.fullmatch(yt):
        raise ValueError(f"geen YouTube-nummer: {yt!r}")
    return "https://www.youtube.com/watch?v=" + yt


# ── yt-dlp zelf ─────────────────────────────────────────────────────────
def ytdlp_naam() -> str:
    """Zo heet het losse programma van yt-dlp voor deze computer (geen Python of ffmpeg nodig)."""
    if sys.platform == "win32":
        return "yt-dlp.exe"
    if sys.platform == "darwin":
        return "yt-dlp_macos"
    return "yt-dlp_linux"


def ytdlp_pad() -> Path:
    return HULP_DIR / ytdlp_naam()


def _open(url: str, timeout: float):
    req = urllib.request.Request(url, headers={"User-Agent": "LAB-1 Lobby speler"})
    return urllib.request.urlopen(req, timeout=timeout)


def haal_ytdlp_op(doel: Path | None = None, *, timeout: float = 30.0) -> Path:
    """De nieuwste yt-dlp ophalen bij de makers en naast de vorige zetten; pas na controle van het
    controlegetal komt hij op zijn plek. Bij een fout blijft de vorige staan."""
    doel = doel or ytdlp_pad()
    naam = ytdlp_naam()
    tmp = doel.with_name(doel.name + ".nieuw")
    try:
        doel.parent.mkdir(parents=True, exist_ok=True)
        with _open(RELEASE_URL + SOMMEN, timeout) as r:
            sommen = r.read(1 << 20).decode("utf-8", "replace")
        verwacht = next((d[0].lower() for d in (regel.split() for regel in sommen.splitlines())
                         if len(d) == 2 and d[1].lstrip("*") == naam), None)
        if not verwacht:
            raise YoutubeFout(f"yt-dlp ophalen: geen controlegetal voor {naam}")
        som = hashlib.sha256()
        with _open(RELEASE_URL + naam, timeout) as r, open(tmp, "wb") as f:
            while True:
                blok = r.read(1 << 16)
                if not blok:
                    break
                f.write(blok)
                som.update(blok)
        if som.hexdigest() != verwacht:
            raise YoutubeFout("yt-dlp ophalen: het bestand klopt niet met het controlegetal")
        if sys.platform != "win32":
            tmp.chmod(0o755)
        os.replace(tmp, doel)
    except YoutubeFout:
        tmp.unlink(missing_ok=True)
        raise
    except (OSError, urllib.error.URLError, ValueError) as e:
        tmp.unlink(missing_ok=True)
        raise YoutubeFout(f"yt-dlp ophalen mislukt: {e}") from e
    _log.info("yt-dlp opgehaald: %s (%.1f MB)", doel, doel.stat().st_size / 1e6)
    return doel


def _nette_fout(stderr: str) -> str:
    """De laatste foutregel van yt-dlp, zonder de vaste voorvoegsels, voor op het paneel."""
    regels = [r.strip() for r in stderr.splitlines() if r.strip()]
    fouten = [r for r in regels if r.startswith("ERROR:")] or regels[-1:]
    tekst = fouten[-1] if fouten else "onbekende fout"
    tekst = re.sub(r"^ERROR:\s*", "", tekst)
    tekst = re.sub(r"^\[[^\]]+\]\s*([A-Za-z0-9_-]{11}:\s*)?", "", tekst)
    return tekst[:200]


def zoek(yt: str, pad: Path | None = None, *, timeout: float = 90.0) -> Info:
    """Titel en lengte van de video opvragen met yt-dlp (downloadt niets). YoutubeFout als de video niet
    af te spelen is: bestaat niet, privé, geen verbinding, of yt-dlp werkt niet (meer)."""
    pad = pad or ytdlp_pad()
    args = [str(pad), "--ignore-config", "--no-playlist", "--no-warnings", "--encoding", "utf-8",
            "-f", FORMAAT, "--print", "%(duration)s\t%(title)s", kijk_url(yt)]
    extra = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {}   # geen zwart venster
    try:
        uit = subprocess.run(args, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL, **extra)
    except subprocess.TimeoutExpired as e:
        raise YoutubeFout("YouTube antwoordt niet (te lang gewacht)") from e
    except OSError as e:
        raise YoutubeFout(f"yt-dlp starten mislukt: {e}") from e
    if uit.returncode != 0:
        raise YoutubeFout(_nette_fout(uit.stderr.decode("utf-8", "replace")))
    regel = next((r for r in uit.stdout.decode("utf-8", "replace").splitlines() if "\t" in r), "")
    duur, _, titel = regel.partition("\t")
    try:
        seconden = max(0.0, float(duur))
    except ValueError:
        seconden = 0.0                   # 'NA': een live-uitzending
    return Info(yt, titel.strip() or yt, seconden)


def is_definitief(fout: str) -> bool:
    """Ligt het aan de video zelf (weg, privé)? Dan helpt een nieuwere yt-dlp niet."""
    laag = fout.lower()
    return any(d in laag for d in _DEFINITIEF)


def zoek_met_ophalen(yt: str, *, meld: Callable[[str], None] | None = None,
                     pad: Path | None = None, zoeken=zoek, ophalen=haal_ytdlp_op) -> Info:
    """Wat de speler doet voor een video van het paneel: yt-dlp ophalen als het er nog niet is, de video
    opzoeken, en als dat mislukt met een yt-dlp van meer dan een dag oud: de nieuwste ophalen en het nog
    één keer proberen. `meld("ophalen")` laat het paneel zien dat er even gewacht wordt."""
    pad = pad or ytdlp_pad()
    if not pad.is_file():
        if meld:
            meld("ophalen")
        ophalen(pad)
    try:
        return zoeken(yt, pad)
    except YoutubeFout as e:
        try:
            oud = time.time() - pad.stat().st_mtime > BIJWERKEN_NA_S
        except OSError:
            oud = True
        if is_definitief(str(e)) or not oud:
            raise
        _log.warning("YouTube %s: %s; yt-dlp is ouder dan een dag, de nieuwste ophalen", yt, e)
        if meld:
            meld("ophalen")
        try:
            ophalen(pad)
        except YoutubeFout as e2:
            raise YoutubeFout(f"{e} ({e2})") from e2
        return zoeken(yt, pad)
