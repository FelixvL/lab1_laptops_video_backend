"""
CinePlayer — PlayerController: alles rond libmpv, zonder widgets.

- `attach(wid)` koppelt mpv één keer aan het native videovenster
- `play(path)` speelt een bestand in een oneindige herhaling (loop-file)
- `play_list(paths, index)` speelt een speellijst achter elkaar en begint dan opnieuw
  (mpv's eigen playlist met loop-playlist); `step(±1)` gaat naar de vorige/volgende film
- 500 ms-poll → `position_changed(pos, dur, paused)` voor de statusmelding aan het paneel
- `set_speed`, `set_volume`, `duur`: tempo en geluid voor de spotlight (spotlight_laag.py)
- `gebruik_ytdlp`, `einde`, `leeg`: YouTube afspelen (youtube_speler.py). Een YouTube-adres gaat gewoon naar
  `play(adres)`; mpv's ingebouwde ytdl-hook zoekt er met yt-dlp de video bij.
- `set_overlay(QImage)` legt een beeldlaag (BGRA, premultiplied) over het beeld via
  mpv's overlay-add; None haalt hem weg. Na een nieuwe `play()` wordt hij opnieuw gezet.
- `set_afbeelding(QImage, x, y)` legt er een tweede laag onder: de afbeelding van het paneel
  (afbeelding_laag.py), alleen zo groot als de afbeelding zelf, op zijn plek op het scherm.
- geen OSD, geen OSC, geen toetsbindingen: puur beeld en geluid
"""

from __future__ import annotations

import logging
import os

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

_log = logging.getLogger("cineplayer.mpv")

POLL_MS = 500
OVERLAY_ID = 1          # de tekstlaag (en de laag van de spotlight)
AFBEELDING_ID = 0       # de afbeelding van het paneel: mpv tekent een lager nummer eerst, dus onder de tekst


class PlayerController(QObject):
    position_changed = pyqtSignal(float, float, bool)   # pos, dur (0 = onbekend), paused
    file_loaded = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        import mpv
        self.mpv = mpv.MPV(
            log_handler=self._on_log, loglevel="error",
            input_default_bindings=False, input_vo_keyboard=False, osc=False,
            hwdec="no",     # bewust uit: libmpv (juni 2023) crashte met hardware-decoderen, zie CLAUDE.md hoofdstuk 8
        )
        self.mpv["keep-open"] = True
        self.mpv["loop-file"] = "inf"
        self.mpv["osd-level"] = 0
        self.mpv["cursor-autohide"] = "always"
        self.mpv["cache"] = "yes"
        self.path: str = ""
        self.duration: float = 0.0
        self.ytdl_fout = ""             # laatste foutmelding van mpv's ytdl-hook (YouTube), voor het paneel
        self._ytdlp = ""                # het yt-dlp dat mpv nu gebruikt (pad), zie gebruik_ytdlp
        self._pending_start = 0.0       # hervatpositie, toegepast zodra de duur bekend is
        self._list: list[str] = []      # speellijst (leeg = één film in herhaling)
        self._list_offset = 0           # bij welke film de lijst aan mpv is aangeboden
        self._attached = False
        self._overlay = None            # QImage die mpv in gebruik heeft (moet in leven blijven)
        self._overlay_vorige = None     # de vorige, tot mpv zeker de nieuwe heeft
        self._afb = None                # de afbeelding die mpv in gebruik heeft (QImage, moet ook in leven blijven)
        self._afb_vorige = None
        self._afb_xy = (0, 0)
        self._poll = QTimer(self)
        self._poll.setInterval(POLL_MS)
        self._poll.timeout.connect(self._tick)
        self._poll.start()

    def _on_log(self, level: str, component: str, message: str) -> None:
        if level in ("error", "fatal"):
            _log.error("mpv [%s] %s", component, message.rstrip())
            if component == "ytdl_hook":
                self.ytdl_fout = message.strip()[:200]

    # ── koppeling / laden ───────────────────────────────────────────────
    def attach(self, wid: int) -> None:
        if not self._attached:
            self.mpv["wid"] = int(wid)
            self._attached = True

    def play(self, path: str, *, loop: bool = True, start: float = 0.0) -> bool:
        """Bestand laden. `start` > 0: zodra het geladen is daarheen springen (hervatten); tot die
        tijd staat het beeld op pauze zodat je het begin niet even ziet."""
        self.path = path
        self.duration = 0.0
        self.ytdl_fout = ""
        self._list, self._list_offset = [], 0
        self._pending_start = float(start) if start and start > 1.0 else 0.0
        try:
            self.mpv["loop-playlist"] = "no"
            self.mpv["loop-file"] = "inf" if loop else "no"
            self.mpv.play(path)
            self.mpv.pause = self._pending_start > 0
        except Exception as e:  # noqa: BLE001 — mpv-fouten mogen de kiosk niet laten crashen
            _log.error("Laden mislukt (%s): %s", path, e)
            self.error.emit(str(e))
            self.path = ""
            return False
        self.file_loaded.emit(path)
        if self._overlay is not None:
            self._overlay_add(self._overlay)
        if self._afb is not None:
            self._afb_add()
        return True

    def play_list(self, paths: list[str], index: int = 0, start: float = 0.0) -> bool:
        """Speellijst: de films achter elkaar, daarna weer van voren. Begint bij `index` (en `start`
        seconden in die film). mpv krijgt de lijst gedraaid aangeboden (index eerst), zodat hij
        meteen de goede film laadt; de volgorde blijft daardoor gelijk."""
        if not paths:
            return False
        index = index % len(paths)
        order = paths[index:] + paths[:index]
        self.path = order[0]
        self.duration = 0.0
        self._list, self._list_offset = list(paths), index
        self._pending_start = float(start) if start and start > 1.0 else 0.0
        try:
            self.mpv["loop-file"] = "no"
            self.mpv["loop-playlist"] = "inf"
            self.mpv.command("loadfile", order[0], "replace")
            for p in order[1:]:
                self.mpv.command("loadfile", p, "append")
            self.mpv.pause = self._pending_start > 0
        except Exception as e:  # noqa: BLE001
            _log.error("Speellijst laden mislukt: %s", e)
            self.error.emit(str(e))
            self.path = ""
            self._list = []
            return False
        self.file_loaded.emit(order[0])
        if self._overlay is not None:
            self._overlay_add(self._overlay)
        if self._afb is not None:
            self._afb_add()
        return True

    def list_index(self) -> int:
        """Welke film van de speellijst nu speelt (0-gebaseerd, in de oorspronkelijke volgorde); -1 zonder lijst."""
        if not self._list:
            return -1
        try:
            pos = self.mpv.playlist_pos
        except Exception:  # noqa: BLE001
            return -1
        if pos is None or pos < 0:
            return -1
        return (int(pos) + self._list_offset) % len(self._list)

    def step(self, delta: int) -> bool:
        """Vorige/volgende film in de speellijst (loopt rond)."""
        if not self._list:
            return False
        try:
            pos = self.mpv.playlist_pos
            if pos is None or pos < 0:
                return False
            self._pending_start = 0.0
            self.mpv.playlist_pos = (int(pos) + int(delta)) % len(self._list)
            self.mpv.pause = False
            return True
        except Exception as e:  # noqa: BLE001
            _log.warning("speellijst-stap %s: %s", delta, e)
            return False

    def stop(self) -> None:
        try:
            self.mpv.command("stop")
        except Exception:  # noqa: BLE001
            pass
        self.path = ""
        self.duration = 0.0
        self._pending_start = 0.0
        self._list = []

    def seek(self, delta: float) -> bool:
        """Zoveel seconden vooruit (of terug) in het lopende bestand."""
        if not self.path:
            return False
        try:
            # exact: anders springt mpv naar het volgende sleutelbeeld en dat kan seconden schelen
            self.mpv.command("seek", float(delta), "relative+exact")
            return True
        except Exception as e:  # noqa: BLE001
            _log.warning("seek %s: %s", delta, e)
            return False

    def seek_naar(self, seconds: float) -> bool:
        """Naar dit moment in de lopende film springen (seconden vanaf het begin), bijvoorbeeld om
        te kijken wat er aan het eind van een film gebeurt."""
        if not self.path:
            return False
        try:
            self.mpv.command("seek", max(0.0, float(seconds)), "absolute+exact")
            # Gelukt: een nog lopend 'verder waar hij was' mag dit niet meer overschrijven, en de pauze
            # die daarbij hoort moet eraf. Mislukt het (film nog niet geladen), dan blijft dat hervatten staan.
            self._pending_start = 0.0
            self.mpv.pause = False
            return True
        except Exception as e:  # noqa: BLE001
            _log.warning("spring naar %s: %s", seconds, e)
            return False

    # ── YouTube ─────────────────────────────────────────────────────────
    def gebruik_ytdlp(self, pad, formaat: str) -> None:
        """mpv's ytdl-hook aanzetten en vertellen waar yt-dlp staat en welke kwaliteit hij moet kiezen. Pas als
        er een YouTube-video gevraagd wordt: een laptop die dat nooit doet merkt er niets van. De map van
        yt-dlp komt ook in PATH (daar zoekt de hook als hij de instelling niet kent)."""
        pad = str(pad)
        if pad == self._ytdlp:
            return
        self._ytdlp = pad
        map_ = os.path.dirname(pad)
        if map_ and map_ not in os.environ.get("PATH", "").split(os.pathsep):
            os.environ["PATH"] = map_ + os.pathsep + os.environ.get("PATH", "")
        # Volgorde telt: een oudere hook leest zijn instelling één keer, bij het laden (dat is `ytdl` aanzetten).
        # 'append' neemt de tekst letterlijk: een Windows-pad (C:\..., spaties) hoeft dus niet omgezet.
        try:
            self.mpv.command("change-list", "script-opts", "append", "ytdl_hook-ytdl_path=" + pad)
        except Exception as e:  # noqa: BLE001 — dan vindt de hook hem via PATH
            _log.warning("mpv: pad van yt-dlp niet door te geven (%s); hij zoekt dan in PATH", e)
        for naam, waarde in (("ytdl-format", formaat), ("ytdl", True)):
            try:
                self.mpv[naam] = waarde
            except Exception as e:  # noqa: BLE001 — een oude of kale libmpv kent de instelling niet
                _log.warning("mpv kent '%s' niet (%s): YouTube werkt dan misschien niet", naam, e)

    def einde(self) -> bool:
        """Is het bestand afgelopen? (Zonder herhaling blijft mpv dan op het laatste beeld staan.)"""
        try:
            return bool(self.mpv.eof_reached)
        except Exception:  # noqa: BLE001
            return False

    def leeg(self) -> bool:
        """Heeft mpv niets geladen? Na een `play` betekent dat: laden mislukt."""
        try:
            return bool(self.mpv.idle_active)
        except Exception:  # noqa: BLE001
            return False

    # ── tekstlaag ───────────────────────────────────────────────────────
    def set_overlay(self, image) -> None:
        """Beeldlaag over de video (QImage ARGB32_Premultiplied, zelfde maat als het videovenster)."""
        from PyQt6.QtGui import QImage
        if image is None:
            if self._overlay is not None:
                self._overlay_vorige, self._overlay = self._overlay, None
                try:
                    self.mpv.command("overlay-remove", OVERLAY_ID)
                except Exception as e:  # noqa: BLE001
                    _log.warning("overlay-remove: %s", e)
            return
        if image.format() != QImage.Format.Format_ARGB32_Premultiplied:
            image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        self._overlay_vorige, self._overlay = self._overlay, image
        self._overlay_add(image)

    def _overlay_add(self, image) -> None:
        addr = int(image.constBits())
        try:
            self.mpv.command("overlay-add", OVERLAY_ID, 0, 0, f"&{addr}", 0, "bgra",
                             image.width(), image.height(), image.bytesPerLine())
        except Exception as e:  # noqa: BLE001
            _log.warning("overlay-add: %s", e)

    def set_afbeelding(self, image, x: int = 0, y: int = 0) -> None:
        """De afbeelding van het paneel over de video, linksboven op (x, y) in pixels van het videovenster.
        Het beeld is zo groot als de afbeelding zelf (QImage ARGB32_Premultiplied); None haalt hem weg."""
        from PyQt6.QtGui import QImage
        if image is None:
            if self._afb is not None:
                self._afb_vorige, self._afb = self._afb, None
                try:
                    self.mpv.command("overlay-remove", AFBEELDING_ID)
                except Exception as e:  # noqa: BLE001
                    _log.warning("overlay-remove (afbeelding): %s", e)
            return
        if image.format() != QImage.Format.Format_ARGB32_Premultiplied:
            image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
        self._afb_vorige, self._afb, self._afb_xy = self._afb, image, (int(x), int(y))
        self._afb_add()

    def _afb_add(self) -> None:
        image, (x, y) = self._afb, self._afb_xy
        try:
            self.mpv.command("overlay-add", AFBEELDING_ID, x, y, f"&{int(image.constBits())}", 0, "bgra",
                             image.width(), image.height(), image.bytesPerLine())
        except Exception as e:  # noqa: BLE001
            _log.warning("overlay-add (afbeelding): %s", e)

    # ── tempo en geluid (voor de spotlight) ─────────────────────────────
    def set_speed(self, tempo: float) -> None:
        """Afspeeltempo: 1 = gewoon, 0.5 = half zo snel."""
        try:
            self.mpv["speed"] = max(0.1, min(4.0, float(tempo)))
        except Exception as e:  # noqa: BLE001
            _log.warning("tempo %s: %s", tempo, e)

    def set_volume(self, procent: float) -> None:
        """Geluidssterkte van mpv, 0..100 (100 = zoals het bestand is)."""
        try:
            self.mpv["volume"] = max(0.0, min(100.0, float(procent)))
        except Exception as e:  # noqa: BLE001
            _log.warning("volume %s: %s", procent, e)

    def duur(self) -> float:
        """Lengte van het geladen bestand in seconden; 0 zolang die nog niet bekend is."""
        try:
            return float(self.mpv.duration or 0.0)
        except Exception:  # noqa: BLE001
            return self.duration

    def set_paused(self, paused: bool) -> None:
        if self.path:
            try:
                self.mpv.pause = paused
            except Exception:  # noqa: BLE001
                pass

    def terminate(self) -> None:
        self._poll.stop()
        try:
            self.mpv.terminate()
        except Exception:  # noqa: BLE001
            pass

    # ── status ──────────────────────────────────────────────────────────
    @property
    def loaded(self) -> bool:
        return bool(self.path)

    @property
    def paused(self) -> bool:
        try:
            return bool(self.mpv.pause)
        except Exception:  # noqa: BLE001
            return True

    def position(self) -> float:
        try:
            return float(self.mpv.time_pos or 0.0)
        except Exception:  # noqa: BLE001
            return 0.0

    def _tick(self) -> None:
        if not self.path:
            return
        try:
            pos = self.mpv.time_pos
            dur = self.mpv.duration
            paused = bool(self.mpv.pause)
        except Exception:  # noqa: BLE001
            return
        if dur and dur > 0:
            self.duration = float(dur)
            if self._pending_start > 0:
                # hervatten: springen zodra het bestand geladen is; vlak bij het einde gewoon vooraan
                start = self._pending_start if self._pending_start < self.duration - 5 else 0.0
                self._pending_start = 0.0
                try:
                    if start > 0:
                        self.mpv.command("seek", start, "absolute")
                    self.mpv.pause = False
                except Exception as e:  # noqa: BLE001
                    _log.warning("hervatten op %.0f s mislukt: %s", start, e)
                return
        self.position_changed.emit(float(pos or 0.0), self.duration, paused)
