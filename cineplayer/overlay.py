"""
CinePlayer — de tekstlaag over de video, getekend met Qt.

Zelfde opmaak als de lobby-website (index.php), maar zonder de donkere laag van 50 % die de
site over de film legt: de film blijft helemaal schoon en de letterschaduw geeft de
leesbaarheid (wens van de eigenaar, 22 november 2026). Titel in Bebas Neue Bold met witte
onderstreep, daaronder de tabel tijd / titel / zaal met letterschaduw en de highlight-tinten.
Alle maten volgen de CSS van de site, met `vw`/`vh` = 1 % van de schermbreedte/-hoogte en
`rem` = 16 px:

    --basis   = clamp(2rem, 6vw, 5.5rem)        titel = 1,61 × basis, rijen = basis
    main      padding 5vh 6vw                   .lijst margin-top 4.5vh
    h1        line-height 1, padding-bottom .08em, border-bottom .06em
    table     letter-spacing .027em, line-height .98
    td.tijd   padding-right 1.95em   td.titel padding-right .6em   td.zaal padding-left 1.4em
    schaduw   .07em 0 .11em rgba(0,0,0,.68) + .07em 0 .2em rgba(0,0,0,.4)
    tinten    hl0 #fff · hl1 45 % · hl2 33 % · mat 24 % (zonder schaduw)

Daarbovenop de uitlijning uit het beheer van de site (config.json → uitlijning.lobby):
per element een verschuiving x (vw), y (vh) en schaal s (%), voor `geheel` (om het
midden van het tekstvlak), `titel` (lettergrootte + verschuiving) en `lijst`
(lettergrootte + verschuiving). `DEFAULT_UITLIJNING` is de stand van de lobby
op 13 november 2026.

`render_overlay(lijst, w, h)` geeft een QImage (ARGB32 premultiplied, dus BGRA in
geheugen) die één op één als mpv-overlay over het beeld kan.

`render_tekst(tekst, w, h, opmaak)` tekent in plaats van het programma een eigen tekst van het paneel:
groot in het midden, in dezelfde letter en met dezelfde schaduw (wens van de eigenaar, 4 december).
Met `opmaak` (8 december) kiest het paneel de grootte, de plek op het scherm, de kleur, en per regel
een eigen grootte, kleur en letter; zie `eigen_opmaak_van` in config.py.

`render_evenement(kaart, poster, w, h, plek)` tekent één evenement van LAB-1 (16 december): de poster, en ernaast
wanneer het is, de titel en een korte tekst.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QGraphicsBlurEffect, QGraphicsPixmapItem, QGraphicsScene

from .config import DEFAULT_UITLIJNING, eigen_opmaak_van, uitlijning_van  # noqa: F401 — ook voor oude importeurs
from .evenementen import Kaart
from .programma import Lijst

_log = logging.getLogger("cineplayer.overlay")

FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"
REM = 16.0
_family: str | None = None


def font_family() -> str:
    """Bebas Neue uit fonts/ laden (één keer); valt terug op Impact als de bestanden ontbreken."""
    global _family
    if _family is not None:
        return _family
    for name in ("BebasNeue-Bold.ttf", "BebasNeue-Regular.ttf"):
        p = FONTS_DIR / name
        if p.is_file():
            fid = QFontDatabase.addApplicationFont(str(p))
            fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            if fams and _family is None:
                _family = fams[0]
    if _family is None:
        _log.warning("Bebas Neue niet gevonden in %s; Impact als vervanger", FONTS_DIR)
        _family = "Impact"
    return _family


_dun_geladen = False


def _eigen_font(letter: str, px: float) -> QFont:
    """De letter van een regel eigen tekst: 'dik' = Bebas Neue Bold (zoals het programma), 'dun' = Bebas Neue
    Light, 'gewoon' = een gewone schreefloze letter van de computer zelf (Segoe UI op Windows). Bebas Neue
    heeft alleen hoofdletters; 'gewoon' is er voor tekst met kleine letters."""
    global _dun_geladen
    if letter == "gewoon":
        f = QFont()
        f.setFamilies(["Segoe UI", "Helvetica Neue", "Arial"])
        f.setPixelSize(max(1, round(px)))
        f.setWeight(QFont.Weight.Bold)
        return f
    f = _font(px)
    if letter == "dun" and f.family() != "Impact":
        if not _dun_geladen:             # pas laden als iemand hem kiest
            _dun_geladen = True
            licht = FONTS_DIR / "BebasNeue-Light.ttf"
            if not licht.is_file() or QFontDatabase.addApplicationFont(str(licht)) < 0:
                _log.warning("Bebas Neue Light niet gevonden in %s; de dunne letter wordt dik", FONTS_DIR)
        if "Light" in QFontDatabase.styles(f.family()):
            f.setWeight(QFont.Weight.Light)
            f.setStyleName("Light")
    return f


@dataclass
class _Tekst:
    """Eén stuk tekst op het beeld: positie van de baseline, lettertype, kleur, schaduw ja/nee."""
    x: float
    baseline: float
    text: str
    font: QFont
    color: QColor
    shadow: bool


def _font(px: float, letter_spacing_em: float = 0.0) -> QFont:
    f = QFont(font_family())
    f.setPixelSize(max(1, round(px)))
    f.setWeight(QFont.Weight.Bold)
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, letter_spacing_em * px)
    return f


def _baseline(top: float, line_height: float, fm: QFontMetricsF) -> float:
    """CSS: regelbox `line_height` hoog, glyphs gecentreerd met half-leading; baseline = top + leading/2 + ascent."""
    return top + (line_height - (fm.ascent() + fm.descent())) / 2 + fm.ascent()


def _wrap(text: str, fm: QFontMetricsF, width: float) -> list[str]:
    """Woorden afbreken zoals white-space: normal (een enkel te lang woord blijft staan)."""
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        probe = f"{cur} {w}" if cur else w
        if cur and fm.horizontalAdvance(probe) > width:
            lines.append(cur)
            cur = w
        else:
            cur = probe
    if cur:
        lines.append(cur)
    return lines or [""]


def _blurred(src: QImage, radius: float) -> QImage:
    """Gaussisch vervagen via QGraphicsBlurEffect (offscreen)."""
    if radius <= 0.5:
        return src
    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(QPixmap.fromImage(src))
    eff = QGraphicsBlurEffect()
    eff.setBlurRadius(radius)
    eff.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
    item.setGraphicsEffect(eff)
    scene.addItem(item)
    out = QImage(src.size(), QImage.Format.Format_ARGB32_Premultiplied)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    scene.render(p, QRectF(out.rect()), QRectF(src.rect()))
    p.end()
    return out


def _draw_shadow(canvas: QImage, teksten: list[_Tekst], em: float, clip: QRectF | None = None) -> None:
    """text-shadow: .07em 0 .11em rgba(0,0,0,.68), .07em 0 .2em rgba(0,0,0,.4) — voor één lettergrootte."""
    if not teksten:
        return
    mask = QImage(canvas.size(), QImage.Format.Format_ARGB32_Premultiplied)
    mask.fill(Qt.GlobalColor.transparent)
    p = QPainter(mask)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    if clip is not None:
        p.setClipRect(clip)
    p.setPen(QColor(0, 0, 0))
    for t in teksten:
        p.setFont(t.font)
        p.drawText(QPointF(t.x + 0.07 * em, t.baseline), t.text)
    p.end()
    p = QPainter(canvas)
    for radius, alpha in ((0.20 * em, 0.40), (0.11 * em, 0.68)):
        p.setOpacity(alpha)
        p.drawImage(0, 0, _blurred(mask, radius))
    p.end()


def _draw_shadow_strook(canvas: QImage, t: _Tekst, em: float) -> None:
    """Dezelfde schaduw als _draw_shadow, voor één regel, en alleen in de strook rond die regel. De eigen tekst
    kan per regel een andere maat hebben; een heel beeld vervagen per regel duurt op een trage laptop te lang."""
    fm = QFontMetricsF(t.font)
    rand = 0.07 * em + 2.5 * 0.20 * em + 2
    vak = QRectF(t.x - rand, t.baseline - fm.ascent() - rand,
                 fm.horizontalAdvance(t.text) + 2 * rand, fm.ascent() + fm.descent() + 2 * rand)
    vak = vak.intersected(QRectF(canvas.rect())).toAlignedRect()
    if vak.isEmpty():
        return
    mask = QImage(vak.size(), QImage.Format.Format_ARGB32_Premultiplied)
    mask.fill(Qt.GlobalColor.transparent)
    p = QPainter(mask)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setPen(QColor(0, 0, 0))
    p.setFont(t.font)
    p.drawText(QPointF(t.x + 0.07 * em - vak.x(), t.baseline - vak.y()), t.text)
    p.end()
    p = QPainter(canvas)
    for radius, alpha in ((0.20 * em, 0.40), (0.11 * em, 0.68)):
        p.setOpacity(alpha)
        p.drawImage(vak.topLeft(), _blurred(mask, radius))
    p.end()


def met_dekking(laag: QImage, dekking: float) -> QImage:
    """Dezelfde laag, maar doorzichtiger: dekking 1 = ongewijzigd, 0 = onzichtbaar. Voor het faden:
    mpv kan een overlay zelf niet doorzichtig maken, dus de speler zet telkens een nieuwe versie neer."""
    dekking = max(0.0, min(1.0, dekking))
    if dekking >= 0.999:
        return laag
    uit = QImage(laag.size(), QImage.Format.Format_ARGB32_Premultiplied)
    uit.fill(Qt.GlobalColor.transparent)
    p = QPainter(uit)
    p.setOpacity(dekking)
    p.drawImage(0, 0, laag)
    p.end()
    return uit


@dataclass
class Rendered:
    image: QImage
    rects: dict[str, dict[str, float]]      # per element {x, y, w, h} als fractie van het beeld
    schaal: float = 1.0                     # eigen tekst: 1 = op de gevraagde grootte, kleiner = verkleind om te passen
    beelden: list[QImage] = field(default_factory=list)     # stomme film: versies van hetzelfde beeld om af te wisselen


def render_overlay(lijst: Lijst | None, w: int, h: int, *, dim: float = 0.0,
                   uitlijning: dict[str, dict[str, float]] | None = None) -> QImage:
    return render(lijst, w, h, dim=dim, uitlijning=uitlijning).image


def render(lijst: Lijst | None, w: int, h: int, *, dim: float = 0.0,
           uitlijning: dict[str, dict[str, float]] | None = None) -> Rendered:
    """De complete laag voor een beeld van w × h pixels. `lijst` None = een lege, doorzichtige laag.
    `dim` is een zwarte laag over het hele beeld; standaard 0: de film blijft schoon."""
    img = QImage(max(1, w), max(1, h), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(0, 0, 0, round(255 * dim)))
    if lijst is None:
        return Rendered(img, {})
    u = uitlijning or DEFAULT_UITLIJNING
    ug, ut, ul = u["geheel"], u["titel"], u["lijst"]

    vw, vh = w / 100.0, h / 100.0
    basis = min(max(2 * REM, 6 * vw), 5.5 * REM)
    x0, x1 = 6 * vw, w - 6 * vw
    y0, y1 = 5 * vh, h - 5 * vh
    white = QColor(255, 255, 255)

    # ── titel (h1: gecentreerd, line-height 1, onderstreep onder de tekstbreedte) ──
    titel_px = basis * 1.61 * ut["s"] / 100
    tdx, tdy = ut["x"] * vw, ut["y"] * vh            # transform: translate (telt niet mee in de opmaak)
    f_titel = _font(titel_px)
    fm_t = QFontMetricsF(f_titel)
    teksten_titel: list[_Tekst] = []
    base = _baseline(y0, titel_px, fm_t) + tdy
    if lijst.titel_groot is not None:
        f_klein = _font(titel_px * 0.45)
        fm_k = QFontMetricsF(f_klein)
        groot, klein = lijst.titel_groot.upper(), lijst.titel_klein.upper()
        w_groot = fm_t.horizontalAdvance(groot)
        w_spatie = fm_t.horizontalAdvance(" ")
        breedte = w_groot + w_spatie + fm_k.horizontalAdvance(klein)
        tx = (w - breedte) / 2 + tdx
        teksten_titel.append(_Tekst(tx, base, groot, f_titel, white, True))
        teksten_titel.append(_Tekst(tx + w_groot + w_spatie, base, klein, f_klein, white, True))
    else:
        tekst = lijst.titel.upper()
        breedte = fm_t.horizontalAdvance(tekst)
        tx = (w - breedte) / 2 + tdx
        teksten_titel.append(_Tekst(tx, base, tekst, f_titel, white, True))
    lijn = QRectF(tx, y0 + titel_px * 1.08 + tdy, breedte, 0.06 * titel_px)
    titel_onder = y0 + titel_px * 1.14                # zonder translate: zo rekent de flexkolom door

    # ── lijst / melding ─────────────────────────────────────────────────
    teksten_rij: list[_Tekst] = []
    teksten_overig: list[_Tekst] = []
    rij = basis
    ldx, ldy = ul["x"] * vw, ul["y"] * vh
    lijst_clip = QRectF(0, 0, w, y1 + ldy)
    if lijst.melding:
        px = min(max(1.6 * REM, 4 * vw), 3.5 * REM)
        f = _font(px, 0.011)
        fm = QFontMetricsF(f)
        kleur = QColor(255, 255, 255, round(255 * 0.85))
        teksten_overig.append(_Tekst(x0, _baseline(titel_onder + 6 * vh, px * 1.45, fm), lijst.melding.upper(), f, kleur, False))
    else:
        lijst_top = titel_onder + 4.5 * vh + ldy
        tijd_t = [f.tijd for f in lijst.films]
        zaal_t = [f.zaal.upper() for f in lijst.films]
        # --fit: verkleinen tot de vaste kolommen (tijd, zaal) en een redelijke titelkolom passen
        fit = 1.0
        while True:
            rij = basis * ul["s"] / 100 * fit
            f_rij = _font(rij, 0.027)
            fm = QFontMetricsF(f_rij)
            w_tijd = max(fm.horizontalAdvance(t) for t in tijd_t) + 1.95 * rij
            w_zaal = max(fm.horizontalAdvance(z) for z in zaal_t) + 1.4 * rij
            w_titel = (x1 - x0) - w_tijd - w_zaal - 0.6 * rij
            if w_titel >= 8 * rij or fit <= 0.15:
                break
            fit = round(fit - 0.02, 2)
        regel = 0.98 * rij
        y = lijst_top
        tinten = {"hl0": 1.0, "hl1": 0.45, "hl2": 0.33, "mat": 0.24, "": 1.0}
        for film in lijst.films:
            kleur = QColor(255, 255, 255, round(255 * tinten.get(film.klasse, 1.0)))
            schaduw = film.klasse != "mat"
            regels = _wrap(film.titel.upper(), fm, w_titel)
            base = _baseline(y, regel, fm)
            teksten_rij.append(_Tekst(x0 + ldx, base, film.tijd, f_rij, kleur, schaduw))
            for i, r in enumerate(regels):
                teksten_rij.append(_Tekst(x0 + ldx + w_tijd, _baseline(y + i * regel, regel, fm), r, f_rij, kleur, schaduw))
            zaal = film.zaal.upper()
            teksten_rij.append(_Tekst(x1 + ldx - fm.horizontalAdvance(zaal), base, zaal, f_rij, kleur, schaduw))
            y += regel * len(regels)
            if y > y1 + ldy + regel:
                break                                   # .lijst overflow: hidden

    # ── tekenen op een eigen laag: schaduwen (per lettergrootte), tekst, onderstreep ──
    layer = QImage(img.size(), QImage.Format.Format_ARGB32_Premultiplied)
    layer.fill(Qt.GlobalColor.transparent)
    _draw_shadow(layer, [t for t in teksten_titel if t.shadow], titel_px)
    _draw_shadow(layer, [t for t in teksten_rij if t.shadow], rij, lijst_clip)
    p = QPainter(layer)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setClipRect(lijst_clip)
    for t in teksten_rij:
        p.setFont(t.font)
        p.setPen(t.color)
        p.drawText(QPointF(t.x, t.baseline), t.text)
    p.setClipping(False)
    for t in teksten_titel + teksten_overig:
        p.setFont(t.font)
        p.setPen(t.color)
        p.drawText(QPointF(t.x, t.baseline), t.text)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(white)
    p.drawRect(lijn)
    p.end()

    tr = _plaats_geheel(img, layer, ug, QRectF(x0, y0, x1 - x0, y1 - y0))

    # vakken voor het uitlijnen op het paneel (zoals lobbyMeld op de site), in beeldcoördinaten
    def frac(r: QRectF) -> dict[str, float]:
        return _frac(tr, r, w, h)
    rects = {
        "geheel": frac(QRectF(x0, y0, x1 - x0, y1 - y0)),
        "titel": frac(QRectF(tx, y0 + tdy, breedte, titel_px * 1.14)),
    }
    if not lijst.melding:
        rects["lijst"] = frac(QRectF(x0 + ldx, lijst_top, x1 - x0, max(0.0, y1 + ldy - lijst_top)))
    return Rendered(img, rects)


def _plaats_geheel(img: QImage, layer: QImage, ug: dict[str, float], vlak: QRectF) -> QTransform:
    """.geheel: de laag met translate + scale om het midden van het tekstvlak op het beeld zetten."""
    vw, vh = img.width() / 100.0, img.height() / 100.0
    c = vlak.center()
    tr = QTransform()
    tr.translate(c.x() + ug["x"] * vw, c.y() + ug["y"] * vh)
    tr.scale(ug["s"] / 100, ug["s"] / 100)
    tr.translate(-c.x(), -c.y())
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setTransform(tr)
    p.drawImage(0, 0, layer)
    p.end()
    return tr


def _frac(tr: QTransform, r: QRectF, w: int, h: int) -> dict[str, float]:
    m = tr.mapRect(r)
    return {"x": round(m.x() / w, 4), "y": round(m.y() / h, 4), "w": round(m.width() / w, 4), "h": round(m.height() / h, 4)}


def render_tekst(tekst: str, w: int, h: int, opmaak: dict[str, Any] | None = None) -> Rendered:
    """Eigen tekst in plaats van het programma, in Bebas Neue met dezelfde schaduw als de titel. Zonder opmaak:
    in hoofdletters, wit, elke regel gecentreerd en het geheel precies in het midden, op de maat van de titel.

    `opmaak` (zie eigen_opmaak_van) stelt dat bij: de grootte (`s`, procent), de plek (`x`, `y`: -50 = tegen
    de linker-/bovenrand, 0 = midden, 50 = tegen de rechter-/onderrand), de regels links, in het midden of
    rechts (`lijn`), de kleur en de letter, en per regel een eigen grootte, kleur en letter. De plek is een
    deel van de vrije ruimte, geen afstand: zo kan de tekst nooit van het scherm af.

    De tekst blijft altijd binnen 6 % links en rechts en 5 % boven en onder: past hij niet op de gevraagde
    grootte, dan wordt alles in dezelfde verhouding kleiner (`schaal` < 1 in het antwoord, zodat het paneel het
    kan melden); een te lange regel wordt op woorden afgebroken. De uitlijning van het programma telt hier
    niet: 'geheel' staat standaard 7 % omlaag. Er is één vak, `eigen`: het blok tekst, zodat je het op het
    paneel in de miniatuur kunt aantikken (kaart Uitlijnen) om het te verplaatsen of te vergroten."""
    o = eigen_opmaak_van(opmaak)
    img = QImage(max(1, w), max(1, h), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    vw, vh = w / 100.0, h / 100.0
    basis = min(max(2 * REM, 6 * vw), 5.5 * REM)
    x0, x1, y0, y1 = 6 * vw, w - 6 * vw, 5 * vh, h - 5 * vh
    breedte, hoogte = x1 - x0, y1 - y0
    maat = basis * 1.61 * o["s"] / 100               # de maat van de titel, maal de gekozen grootte
    alineas = tekst.split("\n")
    stijlen = []                                     # per regel van de tekst: (grootte ×, kleur, letter)
    for i in range(len(alineas)):
        r = o["regels"][i] if i < len(o["regels"]) else {}
        stijlen.append((float(r.get("s") or 100) / 100, QColor(r.get("kleur") or o["kleur"]),
                        r.get("letter") or o["letter"]))
    fit = 1.0
    while True:
        rijen: list[tuple[str, QFont, QFontMetricsF, float, QColor]] = []     # tekst, letter, maten, regelhoogte, kleur
        for a, (rs, kleur, letter) in zip(alineas, stijlen):
            if not a.strip():                        # een lege regel is een witregel op de gewone maat
                rijen.append(("", QFont(), QFontMetricsF(QFont()), maat * fit * 1.1, kleur))
                continue
            px = maat * fit * rs
            f = _eigen_font(letter, px)
            fm = QFontMetricsF(f)
            for regel in _wrap(a if letter == "gewoon" else a.upper(), fm, breedte):
                rijen.append((regel, f, fm, f.pixelSize() * 1.1, kleur))
        blok_h = sum(r[3] for r in rijen)
        blok_w = max((r[2].horizontalAdvance(r[0]) for r in rijen if r[0]), default=0.0)
        if (blok_h <= hoogte and blok_w <= breedte) or fit <= 0.15:
            break
        fit = round(fit - 0.03, 2)
    links = x0 + (breedte - blok_w) * (0.5 + o["x"] / 100)
    top = y0 + (hoogte - blok_h) * (0.5 + o["y"] / 100)
    teksten: list[_Tekst] = []
    for regel, f, fm, regel_h, kleur in rijen:
        if regel:
            rest = blok_w - fm.horizontalAdvance(regel)
            x = links + {"links": 0.0, "rechts": rest}.get(o["lijn"], rest / 2)
            teksten.append(_Tekst(x, _baseline(top, regel_h, fm), regel, f, kleur, True))
        top += regel_h

    for t in teksten:
        _draw_shadow_strook(img, t, t.font.pixelSize())
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for t in teksten:
        p.setFont(t.font)
        p.setPen(t.color)
        p.drawText(QPointF(t.x, t.baseline), t.text)
    p.end()
    vak = QRectF(links, y0 + (hoogte - blok_h) * (0.5 + o["y"] / 100), blok_w, blok_h)
    return Rendered(img, {"eigen": _frac(QTransform(), vak, max(1, w), max(1, h))} if teksten else {}, schaal=fit)


GOUD = QColor(240, 180, 84)                         # het goud van LAB-1


def render_evenement(kaart: Kaart, poster: QImage | None, w: int, h: int, plek: dict[str, Any]) -> Rendered:
    """Eén evenement: links de poster, rechts wanneer (goud), de titel en een korte tekst, allemaal met de schaduw
    van het programma. Rustig bedoeld: geen vlak achter de tekst en alles links uitgelijnd.

    Het blok is bij elk evenement even groot (`s` procent van de standaard) en staat op dezelfde plek (`x`, `y`:
    -50..50 binnen de vrije ruimte), zodat er bij het wisselen niets verspringt. Past de tekst niet in de hoogte van
    de poster, dan wordt hij kleiner. Er is één vak: `evenement`."""
    img = QImage(max(1, w), max(1, h), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    vw, vh = w / 100.0, h / 100.0
    x0, x1, y0, y1 = 5 * vw, w - 5 * vw, 6 * vh, h - 6 * vh
    maat = min(float(plek["s"]) / 100, (x1 - x0) / (72 * vw), (y1 - y0) / (44 * vh))
    blok_w, blok_h = 72 * vw * maat, 44 * vh * maat
    links = x0 + (x1 - x0 - blok_w) * (0.5 + plek["x"] / 100)
    top = y0 + (y1 - y0 - blok_h) * (0.5 + plek["y"] / 100)

    tekst_x = links
    if poster is not None and not poster.isNull():
        schaal = min(blok_h / poster.height(), 0.34 * blok_w / poster.width())
        pw, ph = poster.width() * schaal, poster.height() * schaal
        vak = QRectF(links, top + (blok_h - ph) / 2, pw, ph)
        _schaduw_vlak(img, vak, 0.035 * blok_h)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(vak.toRect(), poster.scaled(max(1, round(pw)), max(1, round(ph)), Qt.AspectRatioMode.IgnoreAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation))
        p.end()
        tekst_x = vak.right() + 2.4 * vw * maat
    breedte = links + blok_w - tekst_x

    # (tekst, letter, grootte als deel van het blok, regelhoogte, ruimte erna, kleur)
    stukken = [(kaart.wanneer.upper(), "dik", 0.125, 1.05, 0.02, GOUD),
               (kaart.titel.upper(), "dik", 0.215, 0.98, 0.05, QColor(255, 255, 255)),
               (kaart.tekst, "gewoon", 0.078, 1.32, 0.0, QColor(255, 255, 255))]
    fit = 1.0
    while True:
        rijen: list[tuple[str, QFont, QFontMetricsF, float, float, QColor]] = []
        for tekst, letter, deel, hoogte, ruimte, kleur in stukken:
            if not tekst:
                continue
            f = _eigen_font(letter, blok_h * deel * fit)
            if letter == "gewoon":
                f.setWeight(QFont.Weight.DemiBold)
            fm = QFontMetricsF(f)
            regels = _wrap(tekst, fm, breedte)
            for i, regel in enumerate(regels):
                rijen.append((regel, f, fm, f.pixelSize() * hoogte, ruimte * blok_h * fit if i + 1 == len(regels) else 0.0, kleur))
        hoog = sum(r[3] + r[4] for r in rijen)
        breed = max((r[2].horizontalAdvance(r[0]) for r in rijen), default=0.0)
        if (hoog <= blok_h and breed <= breedte) or fit <= 0.3:
            break
        fit = round(fit - 0.03, 2)
    y = top + (blok_h - hoog) / 2
    teksten: list[_Tekst] = []
    for regel, f, fm, regel_h, ruimte, kleur in rijen:
        teksten.append(_Tekst(tekst_x, _baseline(y, regel_h, fm), regel, f, kleur, True))
        y += regel_h + ruimte
    for t in teksten:
        em = t.font.pixelSize()
        _draw_shadow_strook(img, t, em)
        if em < 0.15 * blok_h:                      # kleine en gouden letters: nog eens, ook leesbaar op een lichte film
            _draw_shadow_strook(img, t, em)
            _draw_shadow_strook(img, t, 1.8 * em)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for t in teksten:
        p.setFont(t.font)
        p.setPen(t.color)
        p.drawText(QPointF(t.x, t.baseline), t.text)
    p.end()
    return Rendered(img, {"evenement": _frac(QTransform(), QRectF(links, top, blok_w, blok_h), max(1, w), max(1, h))})


def _schaduw_vlak(canvas: QImage, vak: QRectF, straal: float) -> None:
    """Een zachte schaduw rond een rechthoek (de poster), zodat hij loskomt van de film."""
    rand = 3 * straal
    buiten = vak.adjusted(-rand, -rand, rand, rand).intersected(QRectF(canvas.rect())).toAlignedRect()
    if buiten.isEmpty():
        return
    mask = QImage(buiten.size(), QImage.Format.Format_ARGB32_Premultiplied)
    mask.fill(Qt.GlobalColor.transparent)
    p = QPainter(mask)
    p.fillRect(vak.translated(-buiten.x(), -buiten.y()), QColor(0, 0, 0))
    p.end()
    p = QPainter(canvas)
    p.setOpacity(0.55)
    p.drawImage(buiten.topLeft(), _blurred(mask, straal))
    p.end()
