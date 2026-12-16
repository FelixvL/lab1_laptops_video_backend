"""
CinePlayer — de evenementen van LAB-1 voor de komende twee weken, het deel zonder Qt (wens van de eigenaar,
16 december 2026: "een rustige weergave waarin hij de evenementen van de aankomende twee weken weergeeft. zoek ook
op lab1.nl de bijbehorende pagina erbij en neem wat informatie van de website mee").

Drie bronnen, alle drie van lab-1.nl:
  - `list3`: alle evenementen met al hun data (zonder tijden). De dag van vandaag staat er niet bij.
  - de voorpagina: bij elk evenement de link naar zijn pagina, de poster en de eerstvolgende datum (vandaag wél).
  - de pagina van het evenement: de tijden (Zaal open, Aanvang show, Einde show) en een korte tekst.

`haal_evenementen()` haalt alles op en bewaart het in `evenementen-cache.json`, de posters in `evenementen/` (beide
niet in git). Lukt het niet, dan geldt wat er bewaard was. `kies()` maakt daar op elk moment de lijst van voor het
scherm: alleen wat er vanaf nu tot en met twee weken is, met de datum in woorden.

Alles van de site is tekst van buiten: het wordt alleen getekend, en een link of poster telt alleen als hij op
lab-1.nl zelf staat.
"""

from __future__ import annotations

import hashlib
import html
import json
import logging
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

_log = logging.getLogger("cineplayer.evenementen")

SITE = "https://www.lab-1.nl"
LIJST_URL = SITE + "/list3"
DAGEN = 14                          # vandaag en de twee weken erna
VERS_S = 3 * 3600                   # zo lang is wat er bewaard is goed genoeg; daarna opnieuw ophalen
OPNIEUW_S = 5 * 60                  # ophalen mislukt: zo lang wachten
TEKST_MAX = 170                     # tekens; het blijft bij een of twee zinnen
MAX_BYTES = 12 * 1024 * 1024
_ROOT = Path(__file__).resolve().parent.parent
CACHE_FILE = _ROOT / "evenementen-cache.json"
MAP = _ROOT / "evenementen"

DAGNAMEN = ("maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag")
MAANDEN = ("januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
           "november", "december")
_MND = {m[:3]: i for i, m in enumerate(MAANDEN, 1)} | {"mrt": 3}
_WEEKDAG = {n: i for i, n in enumerate(DAGNAMEN)} | {
    n: i for i, n in enumerate(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"))}
_RE_DATUM = re.compile(r"^(?:ma|di|wo|do|vr|za|zo)\s+(\d{1,2})\s+([a-z]{3})[a-z]*\.?\s+(\d{4})$", re.I)
_RE_TIJD = re.compile(r"^([01]?\d|2[0-3])[:.]([0-5]\d)$")


@dataclass
class Evenement:
    titel: str
    data: list[str] = field(default_factory=list)   # jjjj-mm-dd, op volgorde
    url: str = ""
    poster: str = ""                # bestandsnaam in de map evenementen/, of leeg
    aanvang: str = ""               # uu:mm, of leeg
    einde: str = ""
    tekst: str = ""


@dataclass(frozen=True)
class Kaart:
    """Wat er van één evenement op het scherm komt."""
    titel: str
    wanneer: str                    # "Donderdag 17, 24 en 31 december, 19:00"
    tekst: str
    poster: str


# ── lezen ───────────────────────────────────────────────────────────────
def _kaal(t: str) -> str:
    """HTML weg, tekens goed, spaties samengevoegd."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t.replace("﻿", " ").replace("​", "")).strip()


def sleutel(titel: str) -> str:
    """Dezelfde naam, anders geschreven (’ of ', – of -, hoofdletters), geeft dezelfde sleutel."""
    t = unicodedata.normalize("NFKD", html.unescape(titel)).lower().replace("ı", "i")
    return " ".join(re.findall(r"[a-z0-9]+", "".join(c for c in t if not unicodedata.combining(c))))


def lees_lijst(tekst: str) -> dict[str, list[date]]:
    """list3: een naam, daaronder zijn data ("do 17 dec 2026"), dan het volgende evenement."""
    uit: dict[str, list[date]] = {}
    naam = ""
    for regel in re.split(r"\r\n|\r|\n", html.unescape(tekst)):
        regel = re.sub(r"\s+", " ", regel).strip()
        if not regel:
            continue
        m = _RE_DATUM.match(regel)
        if m is None:
            naam = regel[:120]
            uit.setdefault(naam, [])
        elif naam and m.group(2).lower() in _MND:
            try:
                uit[naam].append(date(int(m.group(3)), _MND[m.group(2).lower()], int(m.group(1))))
            except ValueError:
                pass
    return {n: sorted(set(d)) for n, d in uit.items() if d}


_RE_KAART = re.compile(r'<div data-index="(\d{8})\d*"[^>]*class="slideitem[^>]*?href="([^"]+)"[^>]*?data-src="([^"]*)"'
                       r'.*?<div class="txt"><span[^>]*>(.*?)<br', re.S)


def lees_voorpagina(tekst: str) -> dict[str, tuple[str, str, str, date | None]]:
    """De evenementen op de voorpagina: sleutel → (naam, link, poster, eerstvolgende datum)."""
    uit: dict[str, tuple[str, str, str, date | None]] = {}
    for m in _RE_KAART.finditer(tekst):
        link = _eigen_url(m.group(2))
        if "/event/" not in link:
            continue
        naam = _kaal(m.group(4))
        try:
            eerst: date | None = datetime.strptime(m.group(1), "%Y%m%d").date()
        except ValueError:
            eerst = None
        if naam:
            uit.setdefault(sleutel(naam), (naam[:120], link, _eigen_url(m.group(3)), eerst))
    return uit


def _eigen_url(url: str) -> str:
    """Een volledig adres op lab-1.nl, of leeg als het ergens anders heen wijst."""
    u = urllib.parse.urlsplit(urllib.parse.urljoin(SITE, html.unescape(url.strip())))
    if u.scheme not in ("http", "https") or u.hostname not in ("www.lab-1.nl", "lab-1.nl"):
        return ""
    return urllib.parse.urlunsplit(("https", "www.lab-1.nl", urllib.parse.quote(u.path, safe="/%"), "", ""))


def lees_pagina(tekst: str, titel: str, weekdagen: set[int] | None = None) -> tuple[str, str, str]:
    """De pagina van een evenement: (aanvang, einde, korte tekst)."""
    schoon = re.sub(r"<(script|style|svg|noscript)\b.*?</\1>", " ", tekst, flags=re.S | re.I)

    def veld(naam: str) -> str:
        m = re.search(rf"<label>\s*{naam}\s*:?\s*</label>\s*<span>(.*?)</span>", schoon, re.S | re.I)
        t = _RE_TIJD.match(_kaal(m.group(1))) if m else None
        return f"{int(t.group(1)):02d}:{t.group(2)}" if t else ""

    eind = schoon.find("<label>Regie")
    blokken = re.split(r'<div[^>]*class="[^"]*wpb_text_column', schoon[:eind] if eind > 0 else schoon)[1:]
    alineas: list[str] = []
    for blok in blokken:
        blok = blok.partition(">")[2]           # de rest van de openingstag van het blok
        # niet elke pagina zet zijn tekst in <p>: elke blokgrens, <br> of witregel is een nieuwe alinea
        blok = re.sub(r"</?(?:p|h[1-6]|li|ul|ol|div|br)\b[^>]*>|\n\s*\n", "\x00", blok, flags=re.I)
        blok = re.sub(r"</?(?:strong|b|em|i|u|span|a)\b[^>]*>", "", blok, flags=re.I)      # midden in een zin: geen spatie
        alineas += [re.sub(r"\b(?:TICKETS|RESERVE)\b(?: \d{1,2} [A-Z]{3}\b)?", "", _kaal(x)).strip() for x in blok.split("\x00")]
    meta = re.search(r'<meta[^>]+property="og:description"[^>]*content="([^"]*)"', tekst)
    kort = korte_tekst(alineas, titel, weekdagen) or korte_tekst([_kaal(meta.group(1))] if meta else [], titel, weekdagen)
    return veld("Aanvang show") or veld("Zaal open"), veld("Einde show"), kort


def korte_tekst(alineas: list[str], titel: str, weekdagen: set[int] | None = None, maximum: int = TEKST_MAX) -> str:
    """De eerste zin of zinnen die iets over het evenement zeggen, samen hooguit `maximum` tekens. Wat niet helpt op
    een scherm valt weg: de titel zelf, kopjes (geen punt aan het eind), de rij met data, regels met emoji of een
    adres, en een zin die een andere dag noemt dan waarop het is (op de site staat bij de donderdag soms de tekst
    van de zondag)."""
    zinnen: list[str] = []
    for a in alineas:
        a = re.sub(r"([.!?])(?=[A-ZÀ-Ý][a-zà-ÿ])", r"\1 ", a)          # "in LAB-1.We welcome"
        zinnen += [z.strip() for z in re.split(r"(?<=[.!?…])\s+(?=[^a-z])", a) if z.strip()]
    goed: list[str] = []
    for z in zinnen:
        dagen = {_WEEKDAG[w] for w in re.findall(r"[a-z]+", z.lower().replace("days", "day")) if w in _WEEKDAG}
        if (sleutel(z) == sleutel(titel) or len(z.split()) < 4 or z[-1] not in ".!?…" or z.isupper() or re.search(r"https?:|www\.|@", z)
                or any(unicodedata.category(c) in ("So", "Cs") for c in z)
                or (weekdagen is not None and dagen and not dagen <= weekdagen)):
            if goed:
                break                       # wat erna komt hoort niet meer bij het begin
            continue
        if goed and len(" ".join(goed + [z])) > maximum:
            break
        goed.append(z)
        if len(" ".join(goed)) >= maximum * 0.6:
            break
    t = " ".join(goed)
    if len(t) <= maximum:
        return t
    return re.sub(r"[\s,;:–-]+$", "", t[:maximum].rsplit(" ", 1)[0]) + "…"


# ── wat er op het scherm komt ───────────────────────────────────────────
def _en(delen: list[str]) -> str:
    return delen[0] if len(delen) == 1 else ", ".join(delen[:-1]) + " en " + delen[-1]


def wanneer_tekst(data: list[date], vandaag: date, aanvang: str = "", vensterdagen: int = DAGEN) -> str:
    """De data in woorden: "Vrijdag 18 december, 20:00", "Donderdag 17, 24 en 31 december", "Elke dag"."""
    if len(data) >= vensterdagen - 1:
        t = "elke dag"
    else:
        rest = list(data)
        delen = []
        if rest and rest[0] == vandaag:
            delen.append("vandaag")
            rest = rest[1:]
        elif rest and rest[0] == vandaag + timedelta(days=1):
            delen.append("morgen")
            rest = rest[1:]
        rest = rest[:3]                                      # meer dan drie leest niemand
        for i, d in enumerate(rest):
            dag = "" if i and d.weekday() == rest[i - 1].weekday() else DAGNAMEN[d.weekday()] + " "
            maand = "" if i + 1 < len(rest) and rest[i + 1].month == d.month else " " + MAANDEN[d.month - 1]
            delen.append(f"{dag}{d.day}{maand}")
        t = _en(delen)
    t = t[:1].upper() + t[1:]
    return f"{t}, {aanvang}" if aanvang else t


def _voorbij(e: Evenement, nu: datetime) -> bool:
    """Is het evenement van vandaag al afgelopen? Loopt het door tot na middernacht, of is het einde onbekend: nee."""
    if not e.einde or (e.aanvang and e.einde <= e.aanvang):
        return False
    return nu.strftime("%H:%M") >= e.einde


def kies(evenementen: list[Evenement], nu: datetime, dagen: int = DAGEN) -> list[Kaart]:
    """De kaarten voor het scherm: alles van nu tot en met `dagen` dagen verder, wat het eerst komt eerst. Iets dat er
    elke dag is staat achteraan: dat is geen nieuws."""
    vandaag, tot = nu.date(), nu.date() + timedelta(days=dagen)
    gekozen = []
    for e in evenementen:
        data = [d for d in map(date.fromisoformat, e.data) if vandaag <= d <= tot]
        if data and data[0] == vandaag and _voorbij(e, nu):
            data = data[1:]
        if data:
            gekozen.append((len(data) >= dagen - 1, data[0], e.aanvang or "99", e, data))
    gekozen.sort(key=lambda g: (*g[:3], g[3].titel))
    return [Kaart(e.titel, wanneer_tekst(data, vandaag, e.aanvang, dagen), e.tekst, e.poster)
            for _, _, _, e, data in gekozen]


# ── ophalen en bewaren ──────────────────────────────────────────────────
def _haal(url: str, timeout: float = 15.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "LAB-1 Lobby speler"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("te groot")
    return data


def _poster(url: str, haal: Callable[[str], bytes], map_: Path) -> str:
    """De poster bewaren en zijn bestandsnaam geven; leeg als het niet lukt. Op de voorpagina staat een kleine versie
    ("-420x594"): eerst wordt de grote geprobeerd."""
    if not url:
        return ""
    soort = Path(urllib.parse.urlsplit(url).path).suffix.lower()
    if soort not in (".jpg", ".jpeg", ".png", ".webp"):
        return ""
    naam = hashlib.sha256(url.encode()).hexdigest()[:16] + soort
    if (map_ / naam).is_file():
        return naam
    for adres in dict.fromkeys((re.sub(r"-\d+x\d+(?=\.\w+$)", "", url), url)):
        try:
            data = haal(adres)
            map_.mkdir(parents=True, exist_ok=True)
            tmp = map_ / (naam + ".tmp")
            tmp.write_bytes(data)
            os.replace(tmp, map_ / naam)
            return naam
        except Exception as e:  # noqa: BLE001 — netwerk, schijf: dan de kleine, of zonder poster
            _log.info("poster niet opgehaald (%s): %s", adres, e)
    return ""


def lees_cache(cache: Path = CACHE_FILE) -> tuple[list[Evenement], float]:
    """Wat er bewaard is en van wanneer (seconden sinds 1970); ([], 0) als er niets bruikbaars staat."""
    try:
        d = json.loads(cache.read_text(encoding="utf-8"))
        uit = [Evenement(**{k: e[k] for k in Evenement.__dataclass_fields__}) for e in d["evenementen"]]
        for e in uit:
            for x in e.data:
                date.fromisoformat(x)
        return uit, float(d["opgehaald"])
    except (OSError, ValueError, KeyError, TypeError):
        return [], 0.0


def haal_evenementen(nu: datetime | None = None, *, cache: Path = CACHE_FILE, map_: Path = MAP,
                     haal: Callable[[str], bytes] = _haal) -> tuple[list[Evenement], str]:
    """Alles ophalen en bewaren. Geeft (evenementen, foutmelding); bij een fout is het wat er bewaard was."""
    nu = nu or datetime.now()
    vandaag, tot = nu.date(), nu.date() + timedelta(days=DAGEN)
    oud = {sleutel(e.titel): e for e in lees_cache(cache)[0]}
    try:
        lijst = lees_lijst(haal(LIJST_URL).decode("utf-8", "replace"))
        if not lijst:
            raise ValueError("de lijst is leeg of onleesbaar")
    except Exception as e:  # noqa: BLE001 — netwerk, http, onleesbaar
        _log.warning("evenementen niet opgehaald: %s", e)
        return list(oud.values()), "De evenementen van lab-1.nl zijn niet op te halen"
    try:
        voor = lees_voorpagina(haal(SITE + "/").decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001 — dan zonder pagina's: alleen naam en data
        _log.warning("voorpagina van lab-1.nl niet opgehaald: %s", e)
        voor = {}
    data: dict[str, tuple[str, set[date]]] = {sleutel(n): (n, set(d)) for n, d in lijst.items()}
    for s, (naam, _, _, eerst) in voor.items():             # list3 laat vandaag weg; de voorpagina niet
        if eerst == vandaag:
            data.setdefault(s, (naam, set()))[1].add(eerst)
    for s, e in oud.items():                                # en wat gisteren nog voor vandaag in de lijst stond
        if vandaag.isoformat() in e.data:
            data.setdefault(s, (e.titel, set()))[1].add(vandaag)
    uit = []
    for s, (naam, dagen) in data.items():
        straks = sorted(d for d in dagen if vandaag <= d <= tot + timedelta(days=DAGEN))     # ruim, voor een paar dagen zonder internet
        if not straks:
            continue
        e, was = Evenement(naam, [d.isoformat() for d in straks]), oud.get(s)
        if was is not None:
            e.url, e.poster, e.aanvang, e.einde, e.tekst = was.url, was.poster, was.aanvang, was.einde, was.tekst
        if s in voor and straks[0] <= tot:
            _, e.url, poster, _ = voor[s]
            try:
                pagina = haal(e.url).decode("utf-8", "replace")
                e.aanvang, e.einde, e.tekst = lees_pagina(pagina, naam, {d.weekday() for d in dagen})
            except Exception as fout:  # noqa: BLE001 — dan met wat we al wisten
                _log.info("pagina niet opgehaald (%s): %s", e.url, fout)
            e.poster = _poster(poster, haal, map_) or e.poster
        uit.append(e)
    _bewaar(uit, cache, map_)
    _log.info("evenementen: %d opgehaald, %d in de komende %d dagen", len(uit), len(kies(uit, nu)), DAGEN)
    return uit, ""


def _bewaar(evenementen: list[Evenement], cache: Path, map_: Path) -> None:
    try:
        tmp = cache.with_name(cache.name + ".tmp")
        tmp.write_text(json.dumps({"opgehaald": time.time(), "evenementen": [asdict(e) for e in evenementen]},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, cache)
        houd = {e.poster for e in evenementen}
        for p in map_.iterdir() if map_.is_dir() else ():
            if p.is_file() and p.name not in houd:
                p.unlink()
    except OSError as e:
        _log.warning("evenementen niet bewaard: %s", e)
