"""
CinePlayer — Spotlight tekenen: per scène de beeldlaag die over de trailer komt.

`Tekenaar(film, w, h).beeld(scene, t, stand)` geeft een QImage (ARGB32 premultiplied, net als de
tekstlaag) voor moment t in die scène. Alles wat rekentijd kost (schaduwen vervagen, de poster met
gloed, het logo) wordt één keer gemaakt en bewaard als los plaatje; per beeld worden die plaatjes
alleen nog verschoven en doorzichtiger of dekkender neergezet. Zo kan het 25 keer per seconde.

De scènes (zie spotlight.draaiboek):
    opening   zwart, het LAB-1-logo loopt vol in de kleur van de poster, "presenteert"
    titel     de titel komt letter voor letter in beeld, lijn eronder, kopregel, eerstvolgende voorstelling
    trailer   de trailer schoon, met onderin een smalle balk: titel en eerstvolgende voorstelling
    cast      poster links, de namen komen één voor één, daaronder de regie
    agenda    groot het LAB-1-logo, daarnaast alle komende dagen met tijden en zalen
    pers      perscitaten, één tegelijk, groot in goud
    verhaal   een paar zinnen over de film, regel voor regel, en de feiten (genre, duur, taal)
    wanneer   de eerstvolgende voorstelling groot, met aftellen, en de dagen daarna
    slot      poster, titel, QR-code naar de tickets en het logo
    fotos     (alleen als de spotlight foto's heeft) de foto's als losse kaarten die in beeld vallen

Bij een evenement zijn het dezelfde scènes met andere opschriften (film.labels), en kan er confetti
vallen (film.confetti): een knal uit de twee onderhoeken bij de titel en de slotkaart, regen over de foto's.

Het logo komt vaak terug (wens van de eigenaar): groot in de opening en de agenda, in de hoek van elk
beeld, als contour die bij elke overgang even oplicht in het zwart, en als groot, vaag watermerk
(alleen de contour) achter de cast, de perscitaten en het verhaal.

Kleuren: wit, het goud van LAB-1, en een accentkleur die uit de poster wordt gehaald.
Letters: Bebas Neue en (voor de kleine labels) Unibody 8 Pro, allebei van de lobby-website.
De QR-code staat als blokjes in film.json ("qr"); staat hij daar niet, dan maakt het pakket `segno`
hem, en ontbreekt ook dat, dan staat er alleen het adres.
"""

from __future__ import annotations

import logging
import math
import random
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QLinearGradient, QPainter,
                         QPainterPath, QRadialGradient, QTransform)

from .overlay import FONTS_DIR, _blurred, _draw_shadow, _font, _Tekst, _wrap, font_family
from .spotlight import UIT_S, IN_S, Film, Scene, Stand

_log = logging.getLogger("cineplayer.spotlight")

LOGO = Path(__file__).resolve().parent.parent / "beeld" / "lab1-logo.png"
WIT = QColor(255, 255, 255)
GOUD = QColor(240, 180, 84)
# tot wanneer er in een scène iets beweegt (seconden); daarna staat het beeld stil tot het uitfaden
ANIM_TOT = {"opening": 3.8, "titel": 4.4, "trailer": 1.6, "cast": 5.2, "fotos": 5.5, "agenda": 3.6, "verhaal": 5.4,
            "wanneer": 3.8, "slot": 3.8}
DIM = {"titel": 0.50, "cast": 0.64, "fotos": 0.70, "agenda": 0.74, "pers": 0.72, "verhaal": 0.66, "wanneer": 0.68}
# confetti (alleen als de spotlight kleuren opgeeft): scène → het moment van de knal uit de onderhoeken; None = alleen regen
CONFETTI: dict[str, float | None] = {"titel": 1.7, "fotos": None, "slot": 1.3}
# watermerk: de contour van het logo, groot en vaag achter de kaart: (hoogte, midden x, midden y, dekking) in delen van het beeld
WATERMERK = {"cast": (1.55, 0.80, 0.62, 0.075), "pers": (1.30, 0.20, 0.55, 0.07), "verhaal": (1.05, 0.50, 0.52, 0.06)}
LOGO_H = 0.38           # het logo in de opening, en de contour die bij elke overgang oplicht (zelfde plek en maat)
LOGO_Y = 0.46

_pixel: str | None = None


def pixel_family() -> str:
    """Unibody 8 Pro uit fonts/ (de kleine blokletters van de lobby-website); anders Bebas Neue."""
    global _pixel
    if _pixel is None:
        _pixel = ""
        for name in ("Unibody8Pro-Regular.otf", "Unibody8Pro-Bold.otf"):
            p = FONTS_DIR / name
            if p.is_file():
                fid = QFontDatabase.addApplicationFont(str(p))
                fams = QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
                if fams and not _pixel:
                    _pixel = fams[0]
    return _pixel or font_family()


def _pixelfont(px: float, spatie_em: float = 0.14) -> QFont:
    f = QFont(pixel_family())
    maat = max(8, round(px / 8) * 8)            # een pixellettertype is alleen scherp op veelvouden van 8
    f.setPixelSize(maat)
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spatie_em * maat)
    return f


def _klem(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def fase(t: float, start: float, duur: float) -> float:
    """0 voor `start`, 1 na `start + duur`, daartussen recht evenredig."""
    return _klem((t - start) / duur) if duur > 0 else float(t >= start)


def uit(x: float) -> float:
    """Snel beginnen, zacht landen."""
    x = _klem(x)
    return 1 - (1 - x) ** 3


def zacht(x: float) -> float:
    x = _klem(x)
    return x * x * (3 - 2 * x)


def terug(x: float) -> float:
    """Landen met een kleine doorschieter (voor de foto's die in beeld vallen)."""
    x = _klem(x) - 1
    return 1 + 2.70158 * x ** 3 + 1.70158 * x ** 2


def zwart(t: float, duur: float) -> float:
    """Hoe zwart het beeld is door de overgang: elke scène komt uit zwart en gaat naar zwart."""
    if t < IN_S:
        return 1 - zacht(t / IN_S)
    if t > duur - UIT_S:
        return zacht((t - (duur - UIT_S)) / UIT_S)
    return 0.0


def accent_van(poster: QImage) -> QColor:
    """Een heldere accentkleur uit de poster: de kleur die er het meest en het felst in zit."""
    if poster.isNull():
        return QColor(GOUD)
    klein = poster.scaled(24, 32, Qt.AspectRatioMode.IgnoreAspectRatio,
                          Qt.TransformationMode.SmoothTransformation).convertToFormat(QImage.Format.Format_RGB32)
    hx = hy = ss = sw = 0.0
    for y in range(klein.height()):
        for x in range(klein.width()):
            c = klein.pixelColor(x, y)
            h, s, v = c.hsvHueF(), c.hsvSaturationF(), c.valueF()
            if h < 0 or s < 0.18 or v < 0.18:
                continue
            g = s * v
            hx += math.cos(2 * math.pi * h) * g
            hy += math.sin(2 * math.pi * h) * g
            ss += s * g
            sw += g
    if sw < 8 or math.hypot(hx, hy) < 0.15 * sw:      # grijze of bonte poster: geen duidelijke kleur
        return QColor(GOUD)
    h = (math.atan2(hy, hx) / (2 * math.pi)) % 1.0
    return QColor.fromHsvF(h, min(0.62, max(0.40, ss / sw)), 0.93)


def qr_matrix(url: str) -> list[list[bool]] | None:
    """De blokjes van een QR-code voor dit adres; None zonder adres of zonder het pakket segno."""
    if not url:
        return None
    try:
        import segno
        return [[bool(b) for b in rij] for rij in segno.make(url, error="m", micro=False).matrix]
    except Exception as e:  # noqa: BLE001 — pakket ontbreekt of adres te lang
        _log.info("geen QR-code (%s)", e)
        return None


@dataclass
class Sprite:
    """Een stuk tekst als los plaatje (met schaduw), plus wat nodig is om het neer te zetten."""
    img: QImage
    pad: int
    w: float        # breedte van de tekst
    asc: float      # van de bovenkant van het regelvak tot de voetlijn
    cap: float      # hoogte van een hoofdletter


class Tekenaar:
    def __init__(self, film: Film, w: int, h: int) -> None:
        self.film = film
        self.w, self.h = max(16, int(w)), max(9, int(h))
        self.mx = 0.06 * self.w
        self.poster = QImage(str(film.poster)) if film.poster else QImage()
        self.accent = QColor(film.accent) if film.accent else accent_van(self.poster)
        self.logo_bron = QImage(str(LOGO)) if LOGO.is_file() else QImage()
        self.qr = film.qr or qr_matrix(film.url)
        self.L = film.labels
        self.fotos = [f for f in (QImage(str(b)) for b in film.fotos) if not f.isNull()]
        self.snipperkleuren = [(QColor(k), QColor(k).darker(140)) for k in film.confetti]
        self._regen, self._knal = self._maak_snippers() if self.snipperkleuren else ([], [])
        self._cache: dict = {}
        self._live: dict = {}       # tekst die elke seconde verandert (aftellen): klein houden

    # ── bouwstenen ──────────────────────────────────────────────────────
    def _tekst(self, tekst: str, px: float, kleur: QColor = WIT, *, spatie: float = 0.02,
               pixel: bool = False, schaduw: bool = True, live: bool = False) -> Sprite:
        key = (tekst, round(px), kleur.rgba(), spatie, pixel, schaduw)
        kast = self._live if live else self._cache
        s = kast.get(key)
        if s is not None:
            return s
        f = _pixelfont(px) if pixel else _font(px, spatie)
        fm = QFontMetricsF(f)
        tw, th = fm.horizontalAdvance(tekst), fm.height()
        pad = math.ceil(px * 0.5) if schaduw else 3
        img = QImage(math.ceil(tw) + 2 * pad, math.ceil(th) + 2 * pad, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        base = pad + fm.ascent()
        if schaduw:
            _draw_shadow(img, [_Tekst(pad, base, tekst, f, kleur, True)], px)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setFont(f)
        p.setPen(kleur)
        p.drawText(QPointF(pad, base), tekst)
        p.end()
        s = Sprite(img, pad, tw, fm.ascent(), fm.capHeight())
        if live and len(kast) > 12:
            kast.clear()
        kast[key] = s
        return s

    @staticmethod
    def _zet(p: QPainter, s: Sprite, x: float, y: float, a: float = 1.0) -> None:
        """Tekst neerzetten: x = linkerkant, y = bovenkant van de hoofdletters, a = dekking."""
        if a <= 0.004:
            return
        p.setOpacity(_klem(a))
        p.drawImage(QPointF(x - s.pad, y - (s.asc - s.cap) - s.pad), s.img)

    def _breedte(self, tekst: str, px: float, spatie: float = 0.02) -> float:
        return QFontMetricsF(_font(px, spatie)).horizontalAdvance(tekst)

    def _pas(self, tekst: str, px: float, breedte: float, spatie: float = 0.02) -> float:
        """De lettergrootte waarbij deze tekst binnen `breedte` past (niet groter dan px)."""
        while px > 10 and self._breedte(tekst, px, spatie) > breedte:
            px *= 0.96
        return px

    def _logo(self, hoogte: float, kleur: QColor = WIT) -> QImage | None:
        if self.logo_bron.isNull():
            return None
        key = ("logo", round(hoogte), kleur.rgba())
        img = self._cache.get(key)
        if img is None:
            img = self.logo_bron.scaledToHeight(max(8, round(hoogte)), Qt.TransformationMode.SmoothTransformation)
            img = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
            if kleur != WIT:
                q = QPainter(img)
                q.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
                q.fillRect(img.rect(), kleur)
                q.end()
            self._cache[key] = img
        return img

    def _contour(self, hoogte: float, dikte: float) -> tuple[QImage, int] | None:
        """Alleen de omtrek van het logo, als lijn van `dikte` pixels: (plaatje, marge rondom)."""
        logo = self._logo(hoogte)
        if logo is None:
            return None
        key = ("contour", round(hoogte), round(dikte * 10))
        hit = self._cache.get(key)
        if hit is None:
            m = math.ceil(dikte) + 2
            img = QImage(logo.width() + 2 * m, logo.height() + 2 * m, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            q = QPainter(img)
            for k in range(16):                         # het logo rondom iets verschoven: zo wordt het dikker ...
                hoek = 2 * math.pi * k / 16
                q.drawImage(QPointF(m + dikte * math.cos(hoek), m + dikte * math.sin(hoek)), logo)
            q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
            q.drawImage(QPointF(m, m), logo)            # ... en het logo zelf eruit: de rand blijft over
            q.end()
            hit = self._cache[key] = (img, m)
        return hit

    def _poster(self, hoogte: float) -> tuple[QImage, int, int] | None:
        """De poster op deze hoogte met gloed in de accentkleur en een schaduw: (plaatje, marge, breedte)."""
        if self.poster.isNull():
            return None
        key = ("poster", round(hoogte))
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        ph = max(8, round(hoogte))
        pw = max(6, round(ph * self.poster.width() / self.poster.height()))
        pad = round(ph * 0.10)
        maat = (pw + 2 * pad, ph + 2 * pad)

        def vlak(kleur: QColor, dy: float) -> QImage:
            laag = QImage(*maat, QImage.Format.Format_ARGB32_Premultiplied)
            laag.fill(Qt.GlobalColor.transparent)
            q = QPainter(laag)
            q.fillRect(QRectF(pad, pad + dy, pw, ph), kleur)
            q.end()
            return laag

        img = QImage(*maat, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setOpacity(0.50)
        p.drawImage(0, 0, _blurred(vlak(self.accent, 0), ph * 0.075))
        p.setOpacity(0.85)
        p.drawImage(0, 0, _blurred(vlak(QColor(0, 0, 0), ph * 0.014), ph * 0.035))
        p.setOpacity(1.0)
        p.drawImage(QRectF(pad, pad, pw, ph), self.poster)
        p.setPen(QColor(255, 255, 255, 60))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(pad + 0.5, pad + 0.5, pw - 1, ph - 1))
        p.end()
        self._cache[key] = (img, pad, pw)
        return self._cache[key]

    def _foto(self, i: int, hoogte: float, hoek: float) -> QImage:
        """Foto i als kaart: witte rand, schaduw, een paar graden gedraaid. Het midden van het plaatje is het midden van de foto."""
        key = ("foto", i, round(hoogte), round(hoek * 10))
        img = self._cache.get(key)
        if img is not None:
            return img
        bron = self.fotos[i]
        fh = max(8, round(hoogte))
        fw = max(8, round(fh * bron.width() / bron.height()))
        rand, pad = max(3, round(fh * 0.035)), round(fh * 0.12)
        kw, kh = fw + 2 * rand, fh + 2 * rand
        maat = (kw + 2 * pad, kh + 2 * pad)
        schaduw = QImage(*maat, QImage.Format.Format_ARGB32_Premultiplied)
        schaduw.fill(Qt.GlobalColor.transparent)
        q = QPainter(schaduw)
        q.fillRect(QRectF(pad, pad + fh * 0.03, kw, kh), QColor(0, 0, 0))
        q.end()
        kaart = QImage(*maat, QImage.Format.Format_ARGB32_Premultiplied)
        kaart.fill(Qt.GlobalColor.transparent)
        q = QPainter(kaart)
        q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        q.setOpacity(0.8)
        q.drawImage(0, 0, _blurred(schaduw, fh * 0.045))
        q.setOpacity(1.0)
        q.fillRect(QRectF(pad, pad, kw, kh), WIT)
        q.drawImage(QRectF(pad + rand, pad + rand, fw, fh), bron)
        q.end()
        img = kaart.transformed(QTransform().rotate(hoek), Qt.TransformationMode.SmoothTransformation)
        self._cache[key] = img = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        return img

    def _maak_snippers(self) -> tuple[list[tuple], list[tuple]]:
        """De snippers van de confetti: vaste willekeur, zodat elke ronde er hetzelfde uitziet."""
        r, n = random.Random(11), len(self.snipperkleuren)
        def vorm() -> tuple:    # (beginhoek, draaien per seconde, kantelen per seconde, maat, verhouding, kleur)
            return (r.uniform(0, 6.28), r.uniform(-3.5, 3.5), r.uniform(2.5, 7.0), r.uniform(0.011, 0.021),
                    r.uniform(0.45, 1.0), r.randrange(n))
        # regen: (x, y aan het begin, valsnelheid, zwaai, zwaaitempo) + vorm; alles in delen van het beeld
        regen = [(r.random(), r.random(), r.uniform(0.09, 0.22), r.uniform(0.004, 0.02), r.uniform(0.5, 1.5)) + vorm()
                 for _ in range(80)]
        # knal: (kant 0/1, snelheid opzij, snelheid omhoog, rem, vertraging) + vorm; in beeldhoogten per seconde
        knal = [(k, r.uniform(0.2, 1.1), r.uniform(-1.85, -0.75), r.uniform(1.3, 1.9), r.uniform(0, 0.15)) + vorm()
                for k in (0, 1) for _ in range(70)]
        return regen, knal

    def _confetti(self, p: QPainter, t: float, soort: str) -> None:
        w, h = self.w, self.h
        kleuren = self.snipperkleuren
        p.setPen(Qt.PenStyle.NoPen)

        def snipper(x: float, y: float, tt: float, v: tuple, a: float) -> None:
            if y < -0.05 * h or y > 1.05 * h:
                return
            hoek0, draai, kantel, maat, verh, kleur = v
            kant = math.cos(kantel * tt + hoek0)            # de snipper kantelt: smaller, en de achterkant is donkerder
            b, hh = maat * h, maat * h * verh * max(0.18, abs(kant))
            p.save()
            p.translate(x, y)
            p.rotate(math.degrees(hoek0 + draai * tt))
            p.setOpacity(a)
            p.fillRect(QRectF(-b / 2, -hh / 2, b, hh), kleuren[kleur][0 if kant >= 0 else 1])
            p.restore()

        knal_t = CONFETTI.get(soort)
        regen = self._regen if knal_t is None else self._regen[:30]
        for x0, y0, val, zwaai, tempo, *v in regen:
            y = ((y0 + val * t) % 1.1 - 0.05) * h
            snipper((x0 + zwaai * math.sin(v[0] + tempo * t)) * w, y, t, tuple(v), 0.9)
        if knal_t is None or t < knal_t:
            return
        zwaarte = 0.5
        for kant, vx, vy, rem, wacht, *v in self._knal:
            tt = t - knal_t - wacht
            if tt <= 0:
                continue
            e = (1 - math.exp(-rem * tt)) / rem            # met luchtweerstand: snel omhoog, dan dwarrelt het omlaag
            x = (vx * e) * h
            y = h * 1.02 + ((vy - zwaarte / rem) * e + zwaarte / rem * tt) * h
            snipper(x if kant == 0 else w - x, y, tt, tuple(v), 0.95)

    def _achter(self, soort: str) -> QImage | None:
        """De ondergrond van een scène: donkerder gemaakte trailer met een vignet, of helemaal dicht."""
        if soort == "trailer":
            return None
        key = ("achter", soort)
        img = self._cache.get(key)
        if img is not None:
            return img
        w, h = self.w, self.h
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        if soort == "opening":
            img.fill(QColor(0, 0, 0))
        elif soort == "slot":
            hue, sat = max(0.0, self.accent.hsvHueF()), self.accent.hsvSaturationF()
            p = QPainter(img)
            g = QLinearGradient(0, 0, w, h)
            g.setColorAt(0.0, QColor.fromHsvF(hue, min(0.8, sat + 0.2), 0.36))
            g.setColorAt(0.55, QColor.fromHsvF(hue, min(0.8, sat + 0.25), 0.13))
            g.setColorAt(1.0, QColor(4, 5, 7))
            p.fillRect(img.rect(), g)
            p.end()
        else:
            img.fill(QColor(0, 0, 0, round(255 * DIM.get(soort, 0.6))))
        if soort != "opening":
            p = QPainter(img)
            r = QRadialGradient(QPointF(w / 2, h / 2), math.hypot(w, h) / 2)
            r.setColorAt(0.0, QColor(0, 0, 0, 0))
            r.setColorAt(0.55, QColor(0, 0, 0, 0))
            r.setColorAt(1.0, QColor(0, 0, 0, 150))
            p.fillRect(img.rect(), r)
            merk = WATERMERK.get(soort)
            contour = self._contour(h * merk[0], max(2.0, h * 0.0035)) if merk else None
            if merk and contour is not None:            # zit in de ondergrond zelf: kost per beeld niets extra
                cimg, _ = contour
                p.setOpacity(merk[3])
                p.drawImage(QPointF(w * merk[1] - cimg.width() / 2, h * merk[2] - cimg.height() / 2), cimg)
            p.end()
        self._cache[key] = img
        return img

    def _band(self) -> QImage:
        """Donker verloop onderin, achter de balk van de trailerscènes."""
        key = ("band",)
        img = self._cache.get(key)
        if img is None:
            bh = round(self.h * 0.27)
            img = QImage(self.w, bh, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            p = QPainter(img)
            g = QLinearGradient(0, 0, 0, bh)
            g.setColorAt(0.0, QColor(0, 0, 0, 0))
            g.setColorAt(0.55, QColor(0, 0, 0, 150))
            g.setColorAt(1.0, QColor(0, 0, 0, 225))
            p.fillRect(img.rect(), g)
            p.end()
            self._cache[key] = img
        return img

    # ── het beeld ───────────────────────────────────────────────────────
    def beeld(self, scene: Scene, t: float, stand: Stand) -> QImage:
        basis = self._achter(scene.soort)
        if basis is None:
            img = QImage(self.w, self.h, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
        else:
            img = basis.copy()
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        snippers = bool(self.snipperkleuren) and scene.soort in CONFETTI
        if snippers and scene.soort != "fotos":                   # achter de tekst
            self._confetti(p, t, scene.soort)
        getattr(self, "_s_" + scene.soort)(p, t, scene, stand)
        if snippers and scene.soort == "fotos":                   # over de foto's heen
            self._confetti(p, t, scene.soort)
        if scene.soort not in ("opening", "agenda", "slot"):      # die drie hebben het logo zelf al groot
            self._hoeklogo(p, uit(fase(t, 0.3, 0.8)))
        z = zwart(t, scene.duur)
        if z > 0.004:
            p.setOpacity(1.0)
            p.fillRect(img.rect(), QColor(0, 0, 0, round(255 * z)))
            self._overgang(p, z)
        p.end()
        return img

    def _overgang(self, p: QPainter, z: float, a: float | None = None) -> None:
        """In het zwart tussen twee scènes licht de contour van het logo even op (z = hoe zwart het is)."""
        contour = self._contour(self.h * LOGO_H, max(2.0, self.h * 0.003))
        if contour is None:
            return
        img, m = contour
        dekking = 0.7 * _klem((z - 0.4) / 0.6) ** 1.5 if a is None else a
        if dekking > 0.004:
            p.setOpacity(dekking)
            p.drawImage(QPointF((self.w - img.width()) / 2, self.h * LOGO_Y - img.height() / 2), img)

    def sleutel(self, index: int, scene: Scene, t: float, stand: Stand) -> tuple:
        """Verandert deze sleutel niet, dan is het beeld hetzelfde als het vorige en hoeft er niets te gebeuren."""
        if (scene.soort == "pers" or (self.snipperkleuren and scene.soort in CONFETTI)
                or t < ANIM_TOT.get(scene.soort, 4.0) or t > scene.duur - UIT_S - 0.08):
            return index, int(t * 1000)
        return index, "stil", stand.regel, stand.aftel if scene.soort == "wanneer" else ""

    def warm(self, scenes: list[Scene], stand: Stand) -> None:
        """Alle plaatjes alvast maken (kost een seconde of twee), zodat het daarna soepel loopt."""
        for s in scenes:
            for deel in range(1, 8, 2):                 # een paar momenten per scène (elk perscitaat komt zo langs)
                self.beeld(s, s.duur * deel / 8, stand)

    def _hoeklogo(self, p: QPainter, a: float) -> None:
        logo = self._logo(self.h * 0.092)
        if logo is not None and a > 0:
            p.setOpacity(0.92 * a)
            p.drawImage(QPointF(self.w - self.mx - logo.width(), self.h * 0.018), logo)

    # ── scènes ──────────────────────────────────────────────────────────
    def _s_opening(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        logo = self._logo(h * LOGO_H)
        label = self._tekst("PRESENTEERT", h * 0.024, GOUD, pixel=True, schaduw=False)
        if logo is None:
            groot = self._tekst("LAB-1", h * 0.2)
            self._zet(p, groot, (w - groot.w) / 2, h * 0.36, uit(fase(t, 0.2, 0.8)))
            self._zet(p, label, (w - label.w) / 2, h * 0.60, fase(t, 2.7, 0.6))
            return
        x, y = (w - logo.width()) / 2, h * LOGO_Y - logo.height() / 2
        a = 1.0
        # de contour staat er al (hij lichtte op in het zwart van de vorige scène) en blijft staan
        self._overgang(p, 1.0, 0.7 * (1 - zacht(fase(t, 2.6, 0.5))))
        vol = zacht(fase(t, 0.7, 1.9))                  # het logo loopt van onder naar boven vol
        if vol > 0:
            hoogte = logo.height() * vol
            p.save()
            p.setClipRect(QRectF(x, y + logo.height() - hoogte, logo.width(), hoogte))
            p.setOpacity(a)
            p.drawImage(QPointF(x, y), self._logo(h * LOGO_H, self.accent))
            p.restore()
        p.setOpacity(zacht(fase(t, 2.6, 0.5)))          # en licht dan wit op
        p.drawImage(QPointF(x, y), logo)
        self._zet(p, label, (w - label.w) / 2, y + logo.height() + h * 0.05, fase(t, 2.9, 0.6))

    def _s_titel(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        titel = self.film.titel.upper()
        px = self._pas(titel, h * 0.40, w * 0.84)
        f = _font(px, 0.02)
        fm = QFontMetricsF(f)
        tw, cap = fm.horizontalAdvance(titel), fm.capHeight()
        x0, y0 = (w - tw) / 2, h * 0.47 - cap / 2
        label = self._tekst(self.L["titel"] if stand.eerst else self.L["geen"], h * 0.024, GOUD, pixel=True)
        self._zet(p, label, (w - label.w) / 2, y0 - h * 0.055 - label.cap, fase(t, 0.3, 0.6))
        n = len(titel)
        for i, ch in enumerate(titel):
            if ch == " ":
                continue
            a = uit(fase(t, 0.5 + i * 0.07, 0.5))
            if a <= 0:
                continue
            s = self._tekst(ch, px, WIT, spatie=0.02)
            self._zet(p, s, x0 + fm.horizontalAdvance(titel[:i]), y0 + (1 - a) * px * 0.16, a)
        t_lijn = 0.5 + n * 0.07 + 0.2
        e = uit(fase(t, t_lijn, 0.7))
        y_lijn = y0 + cap + h * 0.032
        if e > 0:
            p.setOpacity(1.0)
            p.fillRect(QRectF(w / 2 - tw * e / 2, y_lijn, tw * e, max(3.0, h * 0.007)), self.accent)
        y = y_lijn + h * 0.045
        if self.film.kop:
            kop = self.film.kop.upper()
            s = self._tekst(kop, self._pas(kop, h * 0.052, w * 0.8, 0.10), WIT, spatie=0.10)
            a = uit(fase(t, t_lijn + 0.45, 0.7))
            self._zet(p, s, (w - s.w) / 2, y + (1 - a) * h * 0.012, a)
        if stand.regel:
            s = self._tekst(stand.regel, self._pas(stand.regel, h * 0.058, w * 0.8, 0.05), GOUD, spatie=0.05)
            self._zet(p, s, (w - s.w) / 2, h * 0.79, fase(t, t_lijn + 1.1, 0.7))

    def _s_trailer(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        e = uit(fase(t, 0.5, 0.8))
        dy = (1 - e) * h * 0.025
        p.setOpacity(e)
        band = self._band()
        p.drawImage(QPointF(0, h - band.height()), band)
        x = self.mx + w * 0.012
        y = h * 0.886 + dy
        p.fillRect(QRectF(self.mx, y - h * 0.004, max(4.0, w * 0.0035), h * 0.086), self.accent)
        titel = self._tekst(self.film.titel.upper(), h * 0.064, WIT, spatie=0.03)
        self._zet(p, titel, x, y, e)
        regel = stand.regel or self.L["geen"]
        self._zet(p, self._tekst(regel, h * 0.036, GOUD, spatie=0.06), x, y + titel.cap + h * 0.016, e)
        tag = self._tekst(self.L["trailer"], h * 0.022, WIT, pixel=True)
        self._zet(p, tag, self.mx, h * 0.052, 0.75 * e)

    def _s_cast(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        namen = [n.upper() for n in self.film.cast[:6]]
        regie = self.film.regie.upper()
        kol_x = self.mx
        ps = self._poster(h * 0.74)
        if ps is not None:
            img, pad, pw = ps
            e = uit(fase(t, 0.4, 0.9))
            px0 = w * 0.09
            p.setOpacity(e)
            p.drawImage(QPointF(px0 - (1 - e) * w * 0.035 - pad, (h - h * 0.74) / 2 - pad), img)
            kol_x = px0 + pw + w * 0.065
        kol_b = w - self.mx - kol_x
        # zo groot als kan: alle namen (en de regie) moeten in de kolom passen
        px, blok = h * 0.135, 0.0
        while px > 14:
            cap = 0.7 * px
            blok = h * 0.075 + len(namen) * cap * 1.42 + (h * 0.085 + cap * 0.8 if regie else 0)
            breedste = max([self._breedte(n, px) for n in namen] + [self._breedte(regie, px * 0.8)])
            if blok <= h * 0.72 and breedste <= kol_b:
                break
            px *= 0.95
        cap = 0.7 * px
        y = (h - blok) / 2
        if namen:
            self._zet(p, self._tekst(self.L["cast"], h * 0.024, GOUD, pixel=True), kol_x, y, fase(t, 0.8, 0.5))
        y += h * 0.075
        for i, naam in enumerate(namen):
            a = uit(fase(t, 1.0 + i * 0.32, 0.55))
            self._zet(p, self._tekst(naam, px), kol_x + (1 - a) * w * 0.03, y, a)
            y += cap * 1.42
        if regie:
            a = uit(fase(t, 1.2 + len(namen) * 0.32, 0.7))
            y += h * 0.012
            p.setOpacity(a)
            p.fillRect(QRectF(kol_x, y, min(kol_b, w * 0.09) * a, max(2.0, h * 0.004)), self.accent)
            lab = self._tekst(self.L["regie"], h * 0.024, GOUD, pixel=True)
            self._zet(p, lab, kol_x, y + h * 0.03, a)
            x_naam = kol_x + lab.w + w * 0.02
            self._zet(p, self._tekst(regie, px * 0.8), x_naam, y + h * 0.073 - cap * 0.8, a)

    def _s_fotos(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        """De foto's van de website als losse kaarten: ze vallen één voor één in beeld, elk een beetje scheef."""
        w, h = self.w, self.h
        n = len(self.fotos)
        if not n:
            return
        label = self._tekst(self.L["fotos"], h * 0.024, GOUD, pixel=True)
        self._zet(p, label, (w - label.w) / 2, h * 0.105, fase(t, 0.3, 0.5))
        hoogte = h * (0.54, 0.46, 0.40, 0.34)[n - 1]
        stap = (0.0, 0.34, 0.27, 0.215)[n - 1]              # afstand tussen de middens, in beeldbreedten
        for i, hoek in zip(range(n), (-5.0, 3.0, -3.5, 4.5)):
            e = fase(t, 0.6 + i * 0.8, 0.75)
            if e <= 0:
                continue
            img = self._foto(i, hoogte, hoek)
            cx = w * (0.5 + (i - (n - 1) / 2) * stap)
            cy = h * (0.465 + (0.02 if i % 2 else -0.012))
            p.setOpacity(_klem(e * 3))
            p.drawImage(QPointF(cx - img.width() / 2, cy - img.height() / 2 + (1 - terug(e)) * h * 0.5), img)
        a = fase(t, 0.9 + n * 0.8, 0.6)
        if self.film.fotos_tekst:
            tekst = self.film.fotos_tekst.upper()
            s = self._tekst(tekst, self._pas(tekst, h * 0.066, w * 0.84, 0.08), WIT, spatie=0.08)
            self._zet(p, s, (w - s.w) / 2, h * 0.775, a)
        if stand.regel:
            s = self._tekst(stand.regel, self._pas(stand.regel, h * 0.042, w * 0.8, 0.06), GOUD, spatie=0.06)
            self._zet(p, s, (w - s.w) / 2, h * 0.865, a)

    def _s_agenda(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        """Wanneer de film in LAB-1 te zien is: links het logo groot, rechts elke dag met zijn tijden en zalen."""
        w, h = self.w, self.h
        kol_x = self.mx
        logo = self._logo(h * 0.42)
        if logo is not None:
            e = uit(fase(t, 0.3, 0.9))
            lx, ly = w * 0.095, (h - logo.height()) / 2 - h * 0.035
            p.setOpacity(e)
            p.drawImage(QPointF(lx, ly + (1 - e) * h * 0.02), logo)
            lab = self._tekst(self.L["agenda_logo"], h * 0.024, GOUD, pixel=True)
            self._zet(p, lab, lx + (logo.width() - lab.w) / 2, ly + logo.height() + h * 0.05, fase(t, 0.9, 0.6))
            kol_x = lx + logo.width() + w * 0.075
        kb = w - self.mx - kol_x
        titel = self.film.titel.upper()
        rijen = stand.agenda
        n = max(1, len(rijen))
        rh = min(h * (0.108 if n > 3 else 0.135), h * 0.60 / n)     # hoogte van één dag (weinig dagen: groter)
        px_t = self._pas(titel, h * 0.115, kb)
        cap_t = 0.7 * px_t
        blok = h * 0.06 + cap_t + h * 0.07 + (n * rh if rijen else h * 0.2)
        y = (h - blok) / 2
        a = fase(t, 0.5, 0.6)
        self._zet(p, self._tekst(self.L["agenda"] if rijen else self.L["geen"], h * 0.024, GOUD, pixel=True), kol_x, y, a)
        y += h * 0.06
        a = uit(fase(t, 0.6, 0.7))
        self._zet(p, self._tekst(titel, px_t), kol_x + (1 - a) * w * 0.02, y, a)
        y += cap_t + h * 0.03
        p.setOpacity(1.0)
        p.fillRect(QRectF(kol_x, y, kb * uit(fase(t, 0.8, 0.8)), max(3.0, h * 0.005)), self.accent)
        y += h * 0.04
        if not rijen:
            regel = self.L["geen_tijden"]
            self._zet(p, self._tekst(regel, self._pas(regel, h * 0.05, kb, 0.05), WIT, spatie=0.05), kol_x, y + h * 0.03,
                      fase(t, 1.2, 0.7))
            return
        # maten: daglabel links, daarnaast per voorstelling een vakje met de tijd en de zaal
        px_d, px_u, px_z = rh * 0.60, rh * 0.56, rh * 0.30
        vak_h, tussen = rh * 0.76, rh * 0.22
        def vak_b(tijd: str, zaal: str) -> float:
            return rh * 0.30 + self._breedte(tijd, px_u, 0.03) + (rh * 0.22 + self._breedte(zaal, px_z, 0.06) if zaal else 0) + rh * 0.30
        kol_d = max(self._breedte(dag, px_d, 0.03) for dag, _ in rijen) + rh * 0.5
        breedst = max(sum(vak_b(u, z) + tussen for u, z in tijden) for _, tijden in rijen)
        if kol_d + breedst > kb:                         # veel voorstellingen op één dag: de zaal laten vervallen
            rijen = [(dag, [(u, "") for u, _ in tijden]) for dag, tijden in rijen]
        donker = QColor(26, 20, 8)
        eerste = True
        for i, (dag, tijden) in enumerate(rijen):
            a = uit(fase(t, 1.0 + i * 0.17, 0.6))
            dx = (1 - a) * w * 0.02
            midden = y + rh / 2
            self._zet(p, self._tekst(dag, px_d, WIT, spatie=0.03), kol_x + dx, midden - 0.35 * px_d, a * (1.0 if i == 0 else 0.82))
            x = kol_x + kol_d + dx
            for uur, zaal in tijden:
                b = vak_b(uur, zaal)
                vak = QRectF(x, midden - vak_h / 2, b, vak_h)
                p.setOpacity(a)
                if eerste:                               # de eerstvolgende voorstelling: gevuld, in goud
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(GOUD)
                    kleur, kleur_z, schaduw = donker, donker, False
                else:
                    pen = p.pen()
                    pen.setColor(QColor(255, 255, 255, 130))
                    pen.setWidthF(max(1.5, h * 0.002))
                    pen.setStyle(Qt.PenStyle.SolidLine)
                    p.setPen(pen)
                    p.setBrush(QColor(0, 0, 0, 90))
                    kleur, kleur_z, schaduw = WIT, QColor(255, 255, 255, 170), True
                p.drawRoundedRect(vak, vak_h * 0.16, vak_h * 0.16)
                s = self._tekst(uur, px_u, kleur, spatie=0.03, schaduw=schaduw)
                self._zet(p, s, x + rh * 0.30, midden - 0.35 * px_u, a)
                if zaal:
                    self._zet(p, self._tekst(zaal, px_z, kleur_z, spatie=0.06, schaduw=False),
                              x + rh * 0.30 + s.w + rh * 0.22, midden - 0.35 * px_z, a)
                eerste = False
                x += b + tussen
            y += rh

    def _s_pers(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        citaten = self.film.citaten
        if not citaten:
            return
        per = (scene.duur - 0.2) / len(citaten)
        i = min(len(citaten) - 1, int(t / per))
        tl = t - i * per
        a_in = uit(fase(tl, 0.15, 0.55))
        a = a_in * (1 - fase(tl, per - 0.45, 0.35) if i < len(citaten) - 1 else 1.0)
        tekst, bron = citaten[i]
        tekst = "“" + tekst.upper() + "”" if self.film.aanhaling else tekst.upper()
        px = h * 0.26
        while True:                                     # hooguit twee regels binnen 82 % van de breedte
            regels = _wrap(tekst, QFontMetricsF(_font(px, 0.02)), w * 0.82)
            if px <= 16 or (len(regels) <= 2 and all(self._breedte(r, px) <= w * 0.82 for r in regels)):
                break
            px *= 0.94
        cap = 0.7 * px
        y = h * 0.47 - (len(regels) * cap * 1.3 - cap * 0.3) / 2 + (1 - a_in) * h * 0.02
        for r in regels:
            s = self._tekst(r, px, GOUD)
            self._zet(p, s, (w - s.w) / 2, y, a)
            y += cap * 1.3
        if bron:
            y += h * 0.012
            p.setOpacity(a)
            p.fillRect(QRectF(w / 2 - w * 0.02, y, w * 0.04, max(2.0, h * 0.004)), WIT)
            s = self._tekst(bron.upper(), h * 0.03, WIT, pixel=True)
            self._zet(p, s, (w - s.w) / 2, y + h * 0.035, a)

    def _s_verhaal(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        tekst = self.film.tekst.upper()
        px = h * 0.082
        while True:
            regels = _wrap(tekst, QFontMetricsF(_font(px, 0.03)), w * 0.74)
            if px <= 14 or len(regels) * 0.7 * px * 1.5 <= h * 0.50:
                break
            px *= 0.95
        cap = 0.7 * px
        stap = cap * 1.5
        feiten = "  ·  ".join(f.upper() for f in self.film.feiten)
        blok = len(regels) * stap - cap * 0.5 + (h * 0.10 if feiten else 0)
        y = (h - blok) / 2 + h * 0.01
        label = self._tekst(self.L["verhaal"], h * 0.024, GOUD, pixel=True)
        self._zet(p, label, (w - label.w) / 2, y - h * 0.07, fase(t, 0.4, 0.5))
        for i, r in enumerate(regels):
            a = uit(fase(t, 0.7 + i * 0.4, 0.7))
            s = self._tekst(r, px, WIT, spatie=0.03)
            self._zet(p, s, (w - s.w) / 2, y + (1 - a) * h * 0.018, a)
            y += stap
        if feiten:
            a = fase(t, 0.9 + len(regels) * 0.4, 0.7)
            y += h * 0.02
            p.setOpacity(a)
            p.fillRect(QRectF(w / 2 - w * 0.03, y, w * 0.06, max(2.0, h * 0.004)), self.accent)
            s = self._tekst(feiten, self._pas(feiten, h * 0.038, w * 0.84, 0.08), GOUD, spatie=0.08)
            self._zet(p, s, (w - s.w) / 2, y + h * 0.04, a)

    def _s_wanneer(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        rechts = w - self.mx
        ps = self._poster(h * 0.66)
        if ps is not None:
            img, pad, pw = ps
            e = uit(fase(t, 0.4, 0.9))
            rechts = w - self.mx - pw
            p.setOpacity(e)
            p.drawImage(QPointF(rechts + (1 - e) * w * 0.035 - pad, (h - h * 0.66) / 2 - pad), img)
            rechts -= w * 0.05
        x, kb = self.mx, rechts - self.mx
        if stand.eerst is None:
            groot = "BINNENKORT"
            px = self._pas(groot, h * 0.24, kb)
            a = uit(fase(t, 0.6, 0.7))
            self._zet(p, self._tekst(groot, px), x, h * 0.36, a)
            regel = self.L["geen_tijden"]
            self._zet(p, self._tekst(regel, self._pas(regel, h * 0.05, kb, 0.05), GOUD, spatie=0.05),
                      x, h * 0.36 + 0.7 * px + h * 0.06, fase(t, 1.2, 0.7))
            return
        # hoogte van het blok bepalen, dan verticaal in het midden zetten
        px = h * 0.21
        while px > 20 and self._breedte(stand.kop, px) + 0.28 * px + self._breedte(stand.tijd, px) > kb:
            px *= 0.96
        cap = 0.7 * px
        px2, px3 = h * 0.058, h * 0.056
        rijen = stand.daarna
        blok = h * 0.065 + cap + h * 0.05 + 0.7 * px2 + (h * 0.13 + len(rijen) * 0.7 * px3 * 1.6 if rijen else 0)
        y = (h - blok) / 2
        self._zet(p, self._tekst(self.L["wanneer"], h * 0.024, GOUD, pixel=True), x, y, fase(t, 0.5, 0.5))
        y += h * 0.065
        a = uit(fase(t, 0.7, 0.7))
        kop = self._tekst(stand.kop, px)
        self._zet(p, kop, x + (1 - a) * -w * 0.02, y, a)
        a = uit(fase(t, 1.0, 0.7))
        self._zet(p, self._tekst(stand.tijd, px, GOUD), x + kop.w + 0.28 * px + (1 - a) * w * 0.02, y, a)
        y += cap + h * 0.05
        a = fase(t, 1.5, 0.6)
        xx = x
        if stand.zaal:
            zaal = self._tekst(stand.zaal, px2, WIT, spatie=0.05)
            self._zet(p, zaal, xx, y, a * 0.85)
            xx += zaal.w + px2 * 0.5
        if stand.aftel:
            if stand.zaal:
                punt = self._tekst("·", px2, WIT, spatie=0.05)
                self._zet(p, punt, xx, y, a * 0.6)
                xx += punt.w + px2 * 0.5
            if stand.aftel.startswith("BEGINT OVER "):     # de klok apart: die verspringt elke seconde
                vast = self._tekst("BEGINT OVER", px2, GOUD, spatie=0.05)
                self._zet(p, vast, xx, y, a)
                klok = stand.aftel.replace("BEGINT OVER", "").strip()
                self._zet(p, self._tekst(klok, px2, GOUD, spatie=0.05, live=True), xx + vast.w + px2 * 0.3, y, a)
            else:                                           # NOG 84 DAGEN
                self._zet(p, self._tekst(stand.aftel, px2, GOUD, spatie=0.05), xx, y, a)
        if rijen:
            y += 0.7 * px2 + h * 0.075
            a = fase(t, 1.9, 0.5)
            p.setOpacity(a)
            p.fillRect(QRectF(x, y - h * 0.03, min(kb, w * 0.09), max(2.0, h * 0.004)), self.accent)
            self._zet(p, self._tekst(self.L["daarna"], h * 0.024, GOUD, pixel=True), x, y, a)
            y += h * 0.055
            kol = max(self._breedte(d, px3, 0.04) for d, _ in rijen) + w * 0.03
            for i, (dag, tijden) in enumerate(rijen):
                a = uit(fase(t, 2.1 + i * 0.22, 0.6))
                self._zet(p, self._tekst(dag, px3, WIT, spatie=0.04), x, y, a * 0.62)
                self._zet(p, self._tekst("   ".join(tijden), px3, WIT, spatie=0.04), x + kol, y, a)
                y += 0.7 * px3 * 1.6

    def _s_slot(self, p: QPainter, t: float, scene: Scene, stand: Stand) -> None:
        w, h = self.w, self.h
        kol_x = self.mx
        ps = self._poster(h * 0.78)
        if ps is not None:
            img, pad, pw = ps
            e = uit(fase(t, 0.3, 0.9))
            p.setOpacity(e)
            p.drawImage(QPointF(w * 0.10 - pad, (h - h * 0.78) / 2 + (1 - e) * h * 0.03 - pad), img)
            kol_x = w * 0.10 + pw + w * 0.07
        kb = w - self.mx - kol_x
        logo = self._logo(h * 0.17)
        titel = self.film.titel.upper()
        px = self._pas(titel, h * 0.19, kb)
        cap = 0.7 * px
        y = h * 0.11                                    # gelijk met de bovenkant van de poster
        a = uit(fase(t, 0.6, 0.7))
        self._zet(p, self._tekst(titel, px), kol_x + (1 - a) * w * 0.02, y, a)
        y += cap + h * 0.03
        e = uit(fase(t, 0.9, 0.7))
        p.setOpacity(1.0)
        p.fillRect(QRectF(kol_x, y, kb * 0.5 * e, max(3.0, h * 0.006)), self.accent)
        y += h * 0.04
        if self.film.kop:
            kop = self.film.kop.upper()
            s = self._tekst(kop, self._pas(kop, h * 0.042, kb, 0.08), self.accent.lighter(125), spatie=0.08)
            self._zet(p, s, kol_x, y, fase(t, 1.1, 0.6))
            y += s.cap + h * 0.035
        if self.film.cast:
            namen = "  ·  ".join(n.upper() for n in self.film.cast[:6])
            s = self._tekst(namen, self._pas(namen, h * 0.034, kb, 0.06), WIT, spatie=0.06)
            self._zet(p, s, kol_x, y, fase(t, 1.25, 0.6) * 0.8)
            y += s.cap + h * 0.05
        regel = stand.regel or self.L["geen"]
        s = self._tekst(regel, self._pas(regel, h * 0.066, kb, 0.04), GOUD, spatie=0.04)
        self._zet(p, s, kol_x, y, fase(t, 1.4, 0.6))
        if stand.daarna:                                # en de dagen daarna, klein eronder
            y += s.cap + h * 0.04
            verder = "     ".join(f"{dag}  {' · '.join(tijden)}" for dag, tijden in stand.daarna[:3])
            s = self._tekst(verder, self._pas(verder, h * 0.036, kb, 0.05), WIT, spatie=0.05)
            self._zet(p, s, kol_x, y, fase(t, 1.6, 0.6) * 0.85)
        # QR-code naar de tickets, met het adres ernaast; rechtsonder het logo
        a = uit(fase(t, 1.8, 0.8))
        q = h * 0.29
        qy = h * 0.89 - q
        tx = kol_x
        if self.qr is not None:
            n = len(self.qr)
            m = max(2, int(q // (n + 4)))               # hele pixels per blokje, anders leest een telefoon hem slecht
            kant = m * (n + 4)
            qy = h * 0.89 - kant
            p.setOpacity(a)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(WIT)
            p.drawRoundedRect(QRectF(kol_x, qy + (1 - a) * h * 0.02, kant, kant), m * 1.5, m * 1.5)
            pad = QPainterPath()
            oy = qy + (1 - a) * h * 0.02
            for r, rij in enumerate(self.qr):
                for c, aan in enumerate(rij):
                    if aan:
                        pad.addRect(QRectF(kol_x + (c + 2) * m, oy + (r + 2) * m, m, m))
            p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            p.fillPath(pad, QColor(0, 0, 0))
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            tx = kol_x + kant + w * 0.025
        ruimte = w - self.mx - tx - (logo.width() + w * 0.03 if logo is not None else 0)
        adres = self.film.url.split("://")[-1].rstrip("/").upper() or "LAB-1.NL"
        self._zet(p, self._tekst(self.L["tickets"] if self.qr is not None else "TICKETS", h * 0.024, GOUD, pixel=True),
                  tx, qy + h * 0.02, a)
        self._zet(p, self._tekst(adres, self._pas(adres, h * 0.05, ruimte, 0.04), WIT, spatie=0.04), tx, qy + h * 0.075, a)
        kassa = self.L["kassa"]
        self._zet(p, self._tekst(kassa, self._pas(kassa, h * 0.04, ruimte, 0.06), WIT, spatie=0.06),
                  tx, qy + h * 0.145, a * 0.65)
        if logo is not None:
            p.setOpacity(uit(fase(t, 2.2, 0.8)))
            p.drawImage(QPointF(w - self.mx - logo.width(), h * 0.89 - logo.height()), logo)
