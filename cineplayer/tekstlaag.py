"""
CinePlayer — de tekstlaag (filmprogramma over de video) bijhouden.

Houdt bij of de laag aan staat (opdracht van het paneel), haalt het programma op
in een eigen thread (elke minuut, zoals de site), tekent de laag opnieuw als de
minuut verspringt (de highlight hangt van de klok af), de uitlijning verandert of
het beeldformaat verandert, en zet hem via de PlayerController in mpv. Buiten
videomodus wordt de laag weggehaald.

Drie standen: uit, aan, en 'af en toe' (ritme.py): de film speelt 30 seconden helemaal
schoon, de tekst faadt in beeld, blijft 30 seconden staan en faadt weer weg, steeds opnieuw.
Wordt er een film of speellijst gestart, dan begint het ritme met het schone stuk; bij de
overgang naar de volgende film binnen een speellijst (dat regelt mpv zelf) en bij het herhalen
van een film loopt het ritme gewoon door. mpv kan een overlay zelf niet doorzichtig
maken; daarom zet de speler de laag tijdens het faden twintig keer per seconde opnieuw neer,
telkens iets dekkender of doorzichtiger (overlay.met_dekking).

Eigen tekst: staat er op het paneel een eigen tekst, dan toont de laag die (groot, in het midden)
in plaats van het programma, met dezelfde stand (aan / af en toe / uit). Leeg = weer het programma.
De uitlijning geldt alleen voor het programma; de eigen tekst heeft zijn eigen opmaak (`eigen_opmaak`:
grootte, plek, kleur, en per regel anders). Zonder opmaak staat hij wit en groot precies in het midden.
Past hij niet op de gevraagde grootte, dan tekent de speler hem kleiner en meldt dat als `eigen_schaal`.
Het vak van de eigen tekst gaat als `rects.eigen` mee, zodat het paneel hem in de miniatuur kan aanwijzen.

Voor het uitlijnen op het paneel stuurt de status na elke hertekening een
miniatuur mee (JPEG, base64) plus de vakken van geheel/titel/lijst, zodat je op
het paneel ziet wat er op het scherm staat en erop kunt tikken. Dat werkt ook als de
laag bij 'af en toe' op dat moment niet in beeld is.

De afbeelding over de film is een eigen laag (afbeelding_laag.py) die niets met de stand van de tekst
te maken heeft. Hij staat wel in dezelfde miniatuur (onder de tekst), met zijn vak als `rects.afbeelding`,
ook als de tekst uit staat. Verandert alleen de afbeelding, dan wordt de tekst niet opnieuw getekend.
"""

from __future__ import annotations

import base64
import logging
import time
from datetime import datetime

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QThread, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter

from . import ritme
from .config import parse_overlay, uitlijning_van
from .overlay import met_dekking, render, render_tekst
from .programma import Dag, haal_programma, stel_lijst_samen

_log = logging.getLogger("cineplayer.tekstlaag")

FEED_MS = 60_000      # programma opnieuw ophalen
TICK_MS = 5_000       # kijken of de minuut verspringt
FADE_TICK_MS = 50     # 'af en toe': zo vaak kijken of de dekking verandert (20 beelden per seconde)
PREVIEW_W = 480       # miniatuur voor het paneel
PREVIEW_FRESH_S = 8   # zo lang na een hertekening gaat de miniatuur mee in de status (± 2 polls)


class _FeedWorker(QThread):
    klaar = pyqtSignal(list)

    def __init__(self, url: str, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.url = url

    def run(self) -> None:
        self.klaar.emit(haal_programma(self.url))


class Tekstlaag(QObject):
    def __init__(self, ctrl, programma_url: str, uitlijning=None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.ctrl = ctrl
        self.url = programma_url
        self.basis_uitlijning = uitlijning_van(uitlijning)      # standaard uit settings.json (of de site)
        self.instellingen: dict = parse_overlay(None, self.basis_uitlijning)
        self.dagen: list[Dag] | None = None     # None = nog nooit opgehaald
        self.opgehaald = 0.0
        self.titel = ""
        self.aantal = 0
        self.rects: dict = {}
        self._eigen_schaal = 1.0                # eigen tekst: 1 = op de gevraagde grootte, lager = verkleind om te passen
        self.afbeelding = None                  # de Afbeeldinglaag (het hoofdvenster zet hem hier): voor miniatuur en status
        self._preview_b64 = ""
        self._preview_at = 0.0
        self._actief = False
        self._w = self._h = 0
        self._minuut = ""
        self._laag: QImage | None = None        # de laatst getekende laag, volledig dekkend (None = niets te tonen)
        self._getoond = False                   # staat er nu iets van de laag in mpv (dekking > 0)
        self._dekking = 0.0                     # hoe dekkend wat er nu in mpv staat is
        self._klok = time.monotonic             # voor het ritme van 'af en toe' (in tests te vervangen)
        self._cyclus_t0 = 0.0                   # waar de cyclus van 'af en toe' begon
        self._fase = ""                         # verborgen / in / zichtbaar / uit (alleen bij 'af en toe')
        self._fase_rest = 0.0
        self._uitgesteld = False                # een hertekening die op het eind van een fade wacht
        self._worker: _FeedWorker | None = None
        self._feed_timer = QTimer(self)
        self._feed_timer.setInterval(FEED_MS)
        self._feed_timer.timeout.connect(self.haal_op)
        self._tick = QTimer(self)
        self._tick.setInterval(TICK_MS)
        self._tick.timeout.connect(self._op_tick)
        self._cyclus_timer = QTimer(self)
        self._cyclus_timer.setInterval(FADE_TICK_MS)
        self._cyclus_timer.timeout.connect(self._cyclus_tick)

    # ── aansturing ──────────────────────────────────────────────────────
    @property
    def aan(self) -> bool:
        return bool(self.instellingen.get("aan"))

    @property
    def af_en_toe(self) -> bool:
        return self.aan and bool(self.instellingen.get("af_en_toe"))

    @property
    def eigen_tekst(self) -> str:
        return str(self.instellingen.get("eigen_tekst") or "")

    @property
    def stand_naam(self) -> str:
        return "af en toe" if self.af_en_toe else ("aan" if self.aan else "uit")

    def configure(self, instellingen: dict) -> None:
        instellingen = parse_overlay(instellingen, self.basis_uitlijning)
        if instellingen == self.instellingen:
            return
        zonder = lambda d: {k: v for k, v in d.items() if k != "afbeelding"}   # noqa: E731
        if zonder(instellingen) == zonder(self.instellingen):
            self.instellingen = instellingen    # alleen de afbeelding is anders: dat regelt zijn eigen laag
            return
        was_af_en_toe = self.af_en_toe
        ander_ritme = instellingen["ritme"] != self.instellingen.get("ritme")
        self.instellingen = instellingen
        _log.info("tekstlaag: %s%s, modus %s, geschiedenis %d min, uitlijning %s%s", self.stand_naam,
                  f" ({instellingen['ritme']['tekst']} s tekst, {instellingen['ritme']['schoon']} s schoon)"
                  if self.af_en_toe else "",
                  instellingen["modus"], instellingen["geschiedenis"], instellingen["uitlijning"],
                  f", eigen tekst {self.eigen_tekst!r} met opmaak {instellingen['eigen_opmaak']}" if self.eigen_tekst else "")
        if self.aan:
            if not self._feed_timer.isActive():
                self._feed_timer.start()
                self._tick.start()
            if self.dagen is None or time.time() - self.opgehaald > 60:
                self.haal_op()
        else:
            self._feed_timer.stop()
            self._tick.stop()
        if self.af_en_toe:
            if not was_af_en_toe or ander_ritme:
                # van uit naar 'af en toe': eerst een schoon stuk. Van aan naar 'af en toe' (of andere seconden
                # terwijl de tekst er staat): de tekst blijft eerst staan en gaat dan weg, zonder schok.
                self._cyclus_start(zichtbaar_nu=self._getoond)
        else:
            self._cyclus_timer.stop()
            self._fase, self._fase_rest = "", 0.0
        self.refresh()

    def set_actief(self, actief: bool, w: int = 0, h: int = 0) -> None:
        """Videomodus met beeld op het scherm ja/nee, en de maat van het videovenster in pixels."""
        veranderd = actief != self._actief or (w and (w, h) != (self._w, self._h))
        nu_actief = actief and not self._actief
        self._actief = actief
        if w:
            self._w, self._h = int(w), int(h)
        if nu_actief and self.af_en_toe:
            self._cyclus_start(zichtbaar_nu=False)      # een film of speellijst start: eerst weer het schone stuk
        if veranderd:
            self.refresh()

    def stop(self) -> None:
        self._feed_timer.stop()
        self._tick.stop()
        self._cyclus_timer.stop()
        if self._worker is not None and self._worker.isRunning():
            self._worker.wait(2000)

    # ── programma ───────────────────────────────────────────────────────
    def haal_op(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._worker = _FeedWorker(self.url, self)
        self._worker.klaar.connect(self._op_feed)
        self._worker.start()

    def _op_feed(self, dagen: list) -> None:
        self.opgehaald = time.time()
        if dagen or self.dagen is None:
            self.dagen = list(dagen)
        if dagen:
            _log.info("programma: %d dagen, vandaag %d films", len(dagen), len(dagen[0].films))
        if not self.eigen_tekst:                # een eigen tekst hangt niet van het programma af
            self.refresh(uitstellen=True)

    def _op_tick(self) -> None:
        if not self.eigen_tekst and datetime.now().strftime("%H:%M") != self._minuut:
            self.refresh(uitstellen=True)

    # ── ritme van 'af en toe' ───────────────────────────────────────────
    def _cyclus_start(self, zichtbaar_nu: bool) -> None:
        """De cyclus opnieuw beginnen: bij het schone stuk, of (als de tekst al in beeld staat)
        bij het stuk waarin hij volledig zichtbaar is."""
        t0 = self._klok()
        if zichtbaar_nu:
            t0 -= self.instellingen["ritme"]["schoon"] + ritme.FADE_S
        self._cyclus_t0 = t0
        self._fase = ritme.FASE_ZICHTBAAR if zichtbaar_nu else ritme.FASE_VERBORGEN
        self._fase_rest = 0.0
        if not self._cyclus_timer.isActive():
            self._cyclus_timer.start()

    def _stand(self) -> ritme.Stand:
        """Waar in het ritme we nu zijn, met de seconden die op het paneel zijn ingesteld."""
        r = self.instellingen["ritme"]
        return ritme.stand_op(self._klok() - self._cyclus_t0, verborgen=r["schoon"], zichtbaar=r["tekst"])

    def _cyclus_tick(self) -> None:
        """Elke 50 ms: hoort de tekst nu meer of minder in beeld te zijn? Zo ja, zet hem zo neer."""
        if not self.af_en_toe:
            self._cyclus_timer.stop()
            return
        st = self._stand()
        self._fase, self._fase_rest = st.fase, st.rest
        if self._uitgesteld and st.fase not in (ritme.FASE_IN, ritme.FASE_UIT):
            self.refresh()              # de hertekening die tijdens de fade moest wachten (zet de laag zelf neer)
            return
        if self._laag is None:
            return
        if abs(st.dekking - self._dekking) >= 0.01 or (st.dekking in (0.0, 1.0) and st.dekking != self._dekking):
            self._zet(st.dekking)

    def _doel_dekking(self) -> float:
        """Hoe zichtbaar de laag nu hoort te zijn: bij 'af en toe' volgens het ritme, anders helemaal."""
        if not self.af_en_toe:
            return 1.0
        st = self._stand()
        self._fase, self._fase_rest = st.fase, st.rest
        return st.dekking

    def _zet(self, dekking: float) -> None:
        """De laag met deze dekking in mpv zetten; 0 haalt hem weg."""
        if self._laag is None or dekking <= 0.001:
            if self._getoond:
                self.ctrl.set_overlay(None)
            self._getoond = False
            self._dekking = 0.0
            return
        self.ctrl.set_overlay(met_dekking(self._laag, dekking))
        self._getoond = True
        self._dekking = min(1.0, dekking)

    # ── tekenen ─────────────────────────────────────────────────────────
    def refresh(self, uitstellen: bool = False) -> None:
        """De laag opnieuw tekenen en neerzetten. `uitstellen`: niet midden in een fade (tekenen kost
        even en dan stottert het faden); het gebeurt dan zodra de fade klaar is."""
        if uitstellen and self.af_en_toe and self._fase in (ritme.FASE_IN, ritme.FASE_UIT):
            self._uitgesteld = True
            return
        self._uitgesteld = False
        if not (self.aan and self._actief and self._w > 0):
            self._laag = None
            self._zet(0.0)
            self._maak_preview(None)            # staat er een afbeelding, dan die alleen
            return
        self._minuut = datetime.now().strftime("%H:%M")
        t = time.perf_counter()
        if self.eigen_tekst:
            # eigen tekst van het paneel in plaats van het programma (ook als dat nog niet binnen is)
            uit = render_tekst(self.eigen_tekst, self._w, self._h, self.instellingen.get("eigen_opmaak"))
            self._eigen_schaal = uit.schaal
        elif self.dagen is None:
            # het programma wordt nog opgehaald: er is nog niets te tonen (de film blijft schoon)
            self._laag = None
            self.rects = {}
            self._zet(0.0)
            self._maak_preview(None)
            return
        else:
            lijst = stel_lijst_samen(self.dagen, modus=self.instellingen["modus"], nu=self._minuut,
                                     geschiedenis=int(self.instellingen["geschiedenis"]))
            self.titel, self.aantal = lijst.titel, len(lijst.films)
            uit = render(lijst, self._w, self._h, uitlijning=self.instellingen["uitlijning"])
        self._laag = uit.image
        self.rects = uit.rects
        self._zet(self._doel_dekking())
        self._maak_preview(uit.image)
        _log.debug("tekstlaag getekend %dx%d in %.0f ms", self._w, self._h, (time.perf_counter() - t) * 1000)

    def _afbeelding_in_beeld(self) -> bool:
        return self.afbeelding is not None and self.afbeelding.rect is not None

    def afbeelding_veranderd(self) -> None:
        """De afbeelding is erbij gekomen, weg of verplaatst: een nieuwe miniatuur (de tekst blijft zoals hij is)."""
        self._maak_preview(self._laag)

    def _maak_preview(self, image: QImage | None) -> None:
        """Miniatuur voor het paneel: een grijze achtergrond, daarop de afbeelding en daarop de tekstlaag,
        als JPEG in base64. Zonder tekstlaag (None) alleen de afbeelding; is die er ook niet, dan niets."""
        if image is None and not self._afbeelding_in_beeld():
            return
        try:
            bw, bh = (image.width(), image.height()) if image is not None else (self._w, self._h)
            h = max(1, round(PREVIEW_W * bh / max(1, bw)))
            mini = QImage(PREVIEW_W, h, QImage.Format.Format_RGB32)
            mini.fill(QColor(96, 104, 112))
            p = QPainter(mini)
            if self._afbeelding_in_beeld():
                self.afbeelding.teken_in(p, PREVIEW_W, h)
            if image is not None:
                p.drawImage(0, 0, image.scaled(PREVIEW_W, h, Qt.AspectRatioMode.IgnoreAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation))
            p.end()
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            mini.save(buf, "JPEG", 80)
            data: QByteArray = buf.data()
            self._preview_b64 = base64.b64encode(bytes(data)).decode("ascii")
            self._preview_at = time.time()
        except Exception as e:  # noqa: BLE001 — een miniatuur mag nooit de speler hinderen
            _log.warning("miniatuur mislukt: %s", e)

    # ── status richting paneel ──────────────────────────────────────────
    def status(self) -> dict:
        if self.dagen is None:
            programma = "laden" if self.aan else ""
        else:
            programma = "ok" if self.dagen else "fout"
        klaar = self._laag is not None
        ritme_loopt = self.af_en_toe and klaar      # zonder film of zonder programma is er geen ritme te melden
        st = {**self.instellingen, "programma": programma, "films": self.aantal if self.dagen else 0,
              "titel": self.titel if self.dagen else "", "opgehaald": int(self.opgehaald),
              "zichtbaar": self._getoond,           # staat er nu tekst op het scherm
              "klaar": klaar,                       # is de laag getekend (dan kloppen rects en miniatuur)
              "fase": self._fase if ritme_loopt else "",
              "fase_rest": int(round(self._fase_rest)) if ritme_loopt else 0,
              "rects": dict(self.rects) if klaar else {},
              "preview_at": int(self._preview_at)}
        if self.eigen_tekst and klaar:
            # 100 = op de gevraagde grootte; lager = zoveel procent ervan, omdat hij anders niet op het scherm past
            st["eigen_schaal"] = int(round(self._eigen_schaal * 100))
        afb = self._afbeelding_in_beeld()
        if self.afbeelding is not None:
            st["afbeelding_staat"] = self.afbeelding.status()   # ophalen / klaar / toont / fout, met de reden
            if afb:
                st["rects"]["afbeelding"] = self.afbeelding.rect
        if (klaar or afb) and self._preview_b64 and time.time() - self._preview_at < PREVIEW_FRESH_S:
            st["preview"] = self._preview_b64
        return st
