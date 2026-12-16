"""
CinePlayer — de evenementen als tussentitel van een stomme film (wens van de eigenaar, 16 december 2026: "een
variant die dat lettertype en de verschijningsvorm heeft van de stomme film. alleen het evenement en de datum, niet
de poster").

`render_stom(kaart, w, h)` tekent één kaart zo groot als het scherm: bijna zwart, een sierlijst, de naam en wanneer het
is, in Della Respira (fonts/, vrije licentie SIL OFL; naar een letter uit 1902 die veel op tussentitels stond). Het
geeft een paar versies van hetzelfde beeld, elk met andere korrel, stofjes en een tikje lichter of donkerder; de
tekstlaag wisselt ze af, zodat de kaart leeft zoals een projectie van toen. Duur is alleen het tekenen vooraf.

`via_zwart(beeld, dekking)` is het in- en uitfaden: eerst gaat de film naar zwart, dan komen de letters op.
"""

from __future__ import annotations

import logging
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath, QPen,
                         QRadialGradient)

from .evenementen import Kaart
from .overlay import FONTS_DIR, Rendered, _blurred, _wrap

_log = logging.getLogger("cineplayer.stomme_film")

BEELDEN = 8                                 # zoveel versies van één kaart
LETTERS = QColor(241, 235, 222)             # warm wit, zoals oud filmmateriaal
_familie: str | None = None
_korrel: QImage | None = None

# tekens die Della Respira niet heeft: liever de gewone vorm dan een losse letter uit een ander lettertype
_VERVANG = str.maketrans({"’": "'", "‘": "'", "‚": "'", "“": '"', "”": '"', "„": '"', "…": "..."})


def familie() -> str:
    """Della Respira uit fonts/ laden (één keer); ontbreekt het bestand, dan een schreefletter van de computer."""
    global _familie
    if _familie is None:
        fid = QFontDatabase.addApplicationFont(str(FONTS_DIR / "DellaRespira-Regular.ttf"))
        namen = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
        if not namen:
            _log.warning("Della Respira niet gevonden in %s; Palatino als vervanger", FONTS_DIR)
        _familie = namen[0] if namen else "Palatino Linotype"
    return _familie


def _letter(px: float) -> QFont:
    f = QFont(familie())
    f.setPixelSize(max(1, round(px)))
    return f


def _regels(tekst: str, fm: QFontMetricsF, breedte: float) -> list[str]:
    """Afbreken in zo min mogelijk regels, en die regels ongeveer even lang (mooier in het midden van een kaart)."""
    regels = _wrap(tekst, fm, breedte)
    if len(regels) > 1:
        smal = breedte
        while smal > breedte * 0.3:
            smal -= breedte * 0.02
            probeer = _wrap(tekst, fm, smal)
            if len(probeer) > len(regels) or max(map(fm.horizontalAdvance, probeer)) > smal:
                break
            regels = probeer
    return regels


def _ruit(p: QPainter, x: float, y: float, r: float) -> None:
    pad = QPainterPath(QPointF(x, y - r))
    for dx, dy in ((r, 0), (0, r), (-r, 0)):
        pad.lineTo(x + dx, y + dy)
    pad.closeSubpath()
    p.fillPath(pad, LETTERS)


def _pen(dik: float) -> QPen:
    return QPen(LETTERS, dik, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)


def _sierlijst(p: QPainter, w: int, h: int, e: float) -> None:
    """Een dubbele lijn rondom met holle hoeken, en in elke hoek een ruitje en twee krullen."""
    m, r, b = 0.05 * e, 0.066 * e, 0.0135 * e
    for rand, dik in ((m, 0.0054 * e), (m + b, 0.0019 * e)):
        p.setPen(_pen(dik))
        p.drawLine(QPointF(rand + r, rand), QPointF(w - rand - r, rand))
        p.drawLine(QPointF(rand + r, h - rand), QPointF(w - rand - r, h - rand))
        p.drawLine(QPointF(rand, rand + r), QPointF(rand, h - rand - r))
        p.drawLine(QPointF(w - rand, rand + r), QPointF(w - rand, h - rand - r))
    krul = QPainterPath(QPointF(1.44, 0.66))            # in maten van r; de tweede krul is dezelfde, gespiegeld
    krul.cubicTo(2.23, 0.66, 2.48, 1.08, 2.08, 1.18)
    krul.cubicTo(1.78, 1.22, 1.74, 0.90, 2.00, 0.92)
    hol = QPainterPath(QPointF(1.0, 0.0))
    hol.quadTo(0.98, 0.98, 0.0, 1.0)
    hol2 = hol.translated(b / r, b / r)
    for x, y, sx, sy in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        p.save()
        p.translate(x, y)
        p.scale(sx * r, sy * r)
        for pad, dik in ((hol, 0.0054), (hol2, 0.0019), (krul, 0.0034)):
            p.strokePath(pad, _pen(dik * e / r))
        p.rotate(90)
        p.scale(1, -1)
        p.strokePath(krul, _pen(0.0034 * e / r))
        p.restore()
        _ruit(p, x + sx * 0.36 * r, y + sy * 0.36 * r, 0.15 * r)


def _kaart(kaart: Kaart, w: int, h: int) -> QImage:
    """De schone kaart, zonder korrel en stof."""
    e = min(h, 0.7 * w)                                 # de maat waar alles mee meegroeit (ook op een staand scherm)
    breedte, hoogte = 0.78 * w if w > h else 0.72 * w, h - 0.34 * e
    stukken = [kaart.titel.translate(_VERVANG), kaart.wanneer.translate(_VERVANG)]
    fit = 1.0
    while True:
        rijen: list[tuple[str, QFont, QFontMetricsF, float]] = []
        for i, (tekst, maat, regel_h) in enumerate(zip(stukken, (0.150, 0.064), (1.06, 1.16))):
            f = _letter(e * maat * (fit if i == 0 else max(fit, 0.62)))
            fm = QFontMetricsF(f)
            rijen += [(t, f, fm, f.pixelSize() * regel_h) for t in _regels(tekst, fm, breedte)]
            if i == 0:
                titels = len(rijen)
        streep = 0.125 * e
        hoog = sum(r[3] for r in rijen) + streep
        breed = max(r[2].horizontalAdvance(r[0]) for r in rijen)
        if (hoog <= hoogte and breed <= breedte and titels <= 3) or fit <= 0.3:
            break
        fit = round(fit - 0.03, 2)

    beeld = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    licht = QRadialGradient(QPointF(w / 2, h / 2), 0.62 * max(w, h))
    licht.setColorAt(0.0, QColor(40, 36, 31))
    licht.setColorAt(1.0, QColor(9, 8, 7))
    teksten, y = [], (h - hoog) / 2
    for i, (t, f, fm, regel_h) in enumerate(rijen):
        if i == titels:
            midden = y + 0.46 * streep
            y += streep
        teksten.append((QPointF((w - fm.horizontalAdvance(t)) / 2, y + (regel_h - fm.height()) / 2 + fm.ascent()), t, f))
        y += regel_h

    def letters(p: QPainter) -> None:
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(LETTERS)
        for plek, t, f in teksten:
            p.setFont(f)
            p.drawText(plek, t)

    # een zachte gloed rond de letters, zoals licht door het filmmateriaal lekt (klein getekend: dat scheelt rekenen)
    gloed = QImage(max(1, w // 4), max(1, h // 4), QImage.Format.Format_ARGB32_Premultiplied)
    gloed.fill(Qt.GlobalColor.transparent)
    p = QPainter(gloed)
    p.scale(gloed.width() / w, gloed.height() / h)
    letters(p)
    p.end()
    gloed = _blurred(gloed, 0.0125 * e / 4 * 2)

    p = QPainter(beeld)
    p.fillRect(beeld.rect(), QColor(9, 8, 7))
    p.fillRect(beeld.rect(), QBrush(licht))
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setOpacity(0.42)
    p.drawImage(QRectF(beeld.rect()), gloed, QRectF(gloed.rect()))
    p.setOpacity(1.0)
    letters(p)
    _sierlijst(p, w, h, e)
    p.setPen(_pen(0.0026 * e))                          # de streep met ruitjes tussen de naam en de datum
    for kant in (-1, 1):
        p.drawLine(QPointF(w / 2 + kant * 0.042 * e, midden), QPointF(w / 2 + kant * 0.245 * e, midden))
        _ruit(p, w / 2 + kant * 0.030 * e, midden, 0.0055 * e)
    _ruit(p, w / 2, midden, 0.0135 * e)
    p.end()
    return beeld


def _ruis() -> QImage:
    """Een tegel met filmkorrel (één keer maken)."""
    global _korrel
    if _korrel is None:
        n = 192
        _korrel = QImage(random.Random(1).randbytes(n * n), n, n, n, QImage.Format.Format_Grayscale8).copy()
    return _korrel


def render_stom(kaart: Kaart, w: int, h: int) -> Rendered:
    """De kaart in BEELDEN versies (`beelden`), de eerste is ook `image`. Het vak `evenement` is het hele scherm."""
    w, h = max(1, w), max(1, h)
    schoon = _kaart(kaart, w, h)
    toeval = random.Random(kaart.titel)
    grof = max(1.0, h / 620)                            # zo groot is een korrel: ook van een afstand nog te zien
    kras = toeval.uniform(0.12, 0.88) * w
    beelden = []
    for i in range(BEELDEN):
        beeld = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(beeld)
        p.fillRect(beeld.rect(), QColor(9, 8, 7))
        stap = max(1, round(h / 1080))                  # de film hangt niet helemaal stil: hooguit een puntje
        p.drawImage(toeval.choice((0, 0, stap, -stap)), toeval.choice((0, stap, -stap)), schoon)
        p.fillRect(beeld.rect(), QColor(0, 0, 0, toeval.choice((0, 6, 12, 18, 26))))        # het flakkeren van de lamp
        korrel = QBrush(_ruis())
        p.setOpacity(0.075)
        p.save()
        p.scale(grof, grof)
        p.setBrushOrigin(toeval.randrange(192), toeval.randrange(192))
        p.fillRect(QRectF(0, 0, w / grof, h / grof), korrel)
        p.restore()
        p.setOpacity(1.0)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if i % 4:                                       # een kras die een beetje heen en weer loopt
            x = kras + toeval.uniform(-2, 2) * h / 1080
            p.setPen(QPen(QColor(235, 228, 214, toeval.randint(22, 48)), max(1.0, 0.0012 * h)))
            p.drawLine(QPointF(x, 0), QPointF(x + toeval.uniform(-3, 3), h))
        p.setPen(Qt.PenStyle.NoPen)
        for _ in range(toeval.randint(2, 6)):           # stofjes
            p.setBrush(QColor(235, 228, 214, toeval.randint(50, 130)))
            r = toeval.uniform(0.0008, 0.0026) * h
            p.drawEllipse(QPointF(toeval.random() * w, toeval.random() * h), r, r * toeval.uniform(0.6, 1.6))
        if i in (2, 5):                                 # en af en toe een haartje
            x, y, d = toeval.random() * w, toeval.random() * h, 0.03 * h
            haar = QPainterPath(QPointF(x, y))
            haar.cubicTo(x + d * toeval.uniform(-1, 1), y + d, x + d, y + d * toeval.uniform(-1, 1), x + d * 1.4, y + d * 0.6)
            p.strokePath(haar, QPen(QColor(235, 228, 214, 90), max(1.0, 0.0014 * h)))
        p.end()
        beelden.append(beeld)
    return Rendered(beelden[0], {"evenement": {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}}, beelden=beelden)


def via_zwart(beeld: QImage, dekking: float) -> QImage:
    """Faden zoals in een oude film: de eerste helft gaat de film naar zwart, de tweede helft komt de kaart op."""
    dekking = max(0.0, min(1.0, dekking))
    if dekking >= 0.999:
        return beeld
    uit = QImage(beeld.size(), QImage.Format.Format_ARGB32_Premultiplied)
    uit.fill(QColor(0, 0, 0, round(255 * min(1.0, 2 * dekking))))
    if dekking > 0.5:
        p = QPainter(uit)
        p.setOpacity(2 * dekking - 1)
        p.drawImage(0, 0, beeld)
        p.end()
    return uit
