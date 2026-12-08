"""YouTube als achtergrond: het nummer uit een link halen, yt-dlp ophalen met controlegetal, de video
opzoeken, en de bewaker die de video in een lus houdt (met een nep-mpv en een nep-klok).

Niets hier gaat het internet op: het ophalen en het opzoeken zijn nagemaakt.
"""
import hashlib
import io
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

from cineplayer import youtube
from cineplayer.youtube import Info, YoutubeFout, kijk_url, video_id
from cineplayer.youtube_speler import LADEN_S, MAX_HERLADEN, MAX_MISLUKT, OUD_S, STIL_S, VERS_S, YoutubeSpeler

YT = "bFivPcgQARo"
URL = "https://www.youtube.com/watch?v=" + YT


# ── het nummer uit een link ─────────────────────────────────────────────
@pytest.mark.parametrize("tekst", [
    YT,
    "  " + YT + "\n",
    URL,
    "http://youtube.com/watch?v=" + YT,
    "www.youtube.com/watch?v=" + YT,
    "https://m.youtube.com/watch?v=" + YT + "&t=30s",
    "https://music.youtube.com/watch?feature=share&v=" + YT,
    "https://www.youtube.com/watch?v=" + YT + "&list=PLabc&index=3",
    "https://youtu.be/" + YT,
    "https://youtu.be/" + YT + "?si=AbCdEfGh",
    "https://www.youtube.com/embed/" + YT,
    "https://www.youtube.com/shorts/" + YT,
    "https://www.youtube.com/live/" + YT + "?feature=share",
    "https://www.youtube-nocookie.com/embed/" + YT,
])
def test_een_link_naar_een_video_geeft_het_nummer(tekst: str) -> None:
    assert video_id(tekst) == YT


@pytest.mark.parametrize("tekst", [
    "", "   ", None, 12345, "korter", YT + "x",
    "https://vimeo.com/" + YT,
    "https://www.youtube.com/",
    "https://www.youtube.com/playlist?list=PLabcdefghij",
    "https://www.youtube.com/watch?v=tekort",
    "https://www.youtube.com/channel/" + YT,
    "https://youtube.com.nep.example/watch?v=" + YT,        # lijkt op YouTube, is het niet
    "https://nep.example/watch?v=" + YT,
    "https://nep.example/?u=https://youtu.be/" + YT,
    "ftp://youtube.com/watch?v=" + YT,
    "javascript:alert(1)//youtu.be/" + YT,
    "--exec=iets " + YT,
    "https://youtu.be/" + YT[:5] + ";" + YT[6:],
])
def test_al_het_andere_is_geen_video(tekst) -> None:
    assert video_id(tekst) is None


def test_het_adres_voor_mpv_komt_alleen_uit_een_nummer() -> None:
    assert kijk_url(YT) == URL
    for fout in ("", "https://nep.example/x", YT + " --iets", "a" * 10):
        with pytest.raises(ValueError):
            kijk_url(fout)


# ── yt-dlp ophalen ──────────────────────────────────────────────────────
def nep_uitgave(monkeypatch, inhoud: bytes, som: str | None = None) -> list[str]:
    """Doet alsof github.com/yt-dlp antwoordt; geeft de opgevraagde adressen terug."""
    gevraagd: list[str] = []
    naam = youtube.ytdlp_naam()
    som = hashlib.sha256(inhoud).hexdigest() if som is None else som
    sommen = f"{'0' * 64}  iets-anders\n{som}  {naam}\n".encode()

    def nep_open(url: str, timeout: float):
        gevraagd.append(url)
        return io.BytesIO(sommen if url.endswith(youtube.SOMMEN) else inhoud)

    monkeypatch.setattr(youtube, "_open", nep_open)
    return gevraagd


def test_ytdlp_ophalen_zet_het_bestand_neer_na_controle(tmp_path: Path, monkeypatch) -> None:
    gevraagd = nep_uitgave(monkeypatch, b"het programma")
    doel = tmp_path / "hulp" / youtube.ytdlp_naam()
    assert youtube.haal_ytdlp_op(doel) == doel
    assert doel.read_bytes() == b"het programma"
    assert all(u.startswith("https://github.com/yt-dlp/yt-dlp/releases/latest/download/") for u in gevraagd)
    assert [p.name for p in doel.parent.iterdir()] == [doel.name]       # geen half bestand achtergelaten
    if sys.platform != "win32":
        assert os.access(doel, os.X_OK)


def test_ytdlp_met_een_verkeerd_controlegetal_komt_er_niet_in(tmp_path: Path, monkeypatch) -> None:
    doel = tmp_path / youtube.ytdlp_naam()
    doel.write_bytes(b"de vorige")
    nep_uitgave(monkeypatch, b"iets anders dan beloofd", som="a" * 64)
    with pytest.raises(YoutubeFout, match="controlegetal"):
        youtube.haal_ytdlp_op(doel)
    assert doel.read_bytes() == b"de vorige"                            # de vorige blijft staan
    assert [p.name for p in tmp_path.iterdir()] == [doel.name]


def test_ytdlp_ophalen_zonder_verbinding_geeft_een_nette_fout(tmp_path: Path, monkeypatch) -> None:
    def geen_net(url, timeout):
        raise OSError("geen verbinding")
    monkeypatch.setattr(youtube, "_open", geen_net)
    with pytest.raises(YoutubeFout, match="ophalen mislukt"):
        youtube.haal_ytdlp_op(tmp_path / "hulp" / youtube.ytdlp_naam())


# ── opzoeken ────────────────────────────────────────────────────────────
def nep_ytdlp(map_: Path, script: str) -> Path:
    """Een programmaatje dat zich gedraagt als yt-dlp (alleen op Mac en Linux te starten)."""
    pad = map_ / "nep-yt-dlp"
    pad.write_text(f"#!{sys.executable}\nimport sys\n{script}\n", encoding="utf-8")
    pad.chmod(0o755)
    return pad


@pytest.mark.skipif(sys.platform == "win32", reason="het nep-programma is een script met een shebang")
def test_zoek_leest_titel_en_lengte(tmp_path: Path) -> None:
    pad = nep_ytdlp(tmp_path, "assert sys.argv[-1] == %r\nprint('10903\\tWarm Cozy Room — Café')" % URL)
    assert youtube.zoek(YT, pad) == Info(YT, "Warm Cozy Room — Café", 10903.0)
    live = nep_ytdlp(tmp_path, "print('NA\\tLive uitzending')")
    assert youtube.zoek(YT, live) == Info(YT, "Live uitzending", 0.0)


@pytest.mark.skipif(sys.platform == "win32", reason="het nep-programma is een script met een shebang")
def test_zoek_geeft_de_fout_van_ytdlp_door_zonder_franje(tmp_path: Path) -> None:
    pad = nep_ytdlp(tmp_path, "sys.stderr.write('WARNING: iets\\nERROR: [youtube] %s: Video unavailable. "
                              "This video has been removed\\n')\nsys.exit(1)" % YT)
    with pytest.raises(YoutubeFout) as e:
        youtube.zoek(YT, pad)
    assert str(e.value) == "Video unavailable. This video has been removed"
    assert youtube.is_definitief(str(e.value)) and youtube.is_definitief("This video is unavailable")
    assert not youtube.is_definitief("Unable to extract player response")
    with pytest.raises(YoutubeFout, match="starten mislukt"):
        youtube.zoek(YT, tmp_path / "bestaat-niet")
    with pytest.raises(ValueError):
        youtube.zoek("geen nummer", pad)


def test_zoeken_haalt_ytdlp_op_als_het_er_niet_is(tmp_path: Path) -> None:
    pad, gemeld, gehaald = tmp_path / "yt-dlp", [], []

    def ophalen(doel):
        gehaald.append(doel)
        doel.write_bytes(b"x")

    info = youtube.zoek_met_ophalen(YT, meld=gemeld.append, pad=pad, ophalen=ophalen,
                                    zoeken=lambda yt, p: Info(yt, "Titel", 60.0))
    assert info.titel == "Titel" and gehaald == [pad] and gemeld == ["ophalen"]
    # staat het er al, dan wordt er niets opgehaald
    youtube.zoek_met_ophalen(YT, meld=gemeld.append, pad=pad, ophalen=ophalen, zoeken=lambda yt, p: Info(yt, "T", 1.0))
    assert gehaald == [pad] and gemeld == ["ophalen"]


def test_een_oude_ytdlp_wordt_bij_een_fout_een_keer_vervangen(tmp_path: Path) -> None:
    pad, gehaald, pogingen = tmp_path / "yt-dlp", [], []
    pad.write_bytes(b"oud")
    oud = time.time() - 3 * 24 * 3600
    os.utime(pad, (oud, oud))

    def ophalen(doel):
        gehaald.append(doel)
        doel.write_bytes(b"nieuw")

    def zoeken(yt, p):
        pogingen.append(p.read_bytes())
        if p.read_bytes() == b"oud":
            raise YoutubeFout("Unable to extract player response")
        return Info(yt, "Titel", 60.0)

    assert youtube.zoek_met_ophalen(YT, pad=pad, ophalen=ophalen, zoeken=zoeken).titel == "Titel"
    assert gehaald == [pad] and pogingen == [b"oud", b"nieuw"]


def test_een_verse_ytdlp_of_een_verdwenen_video_haalt_niets_opnieuw_op(tmp_path: Path) -> None:
    pad, gehaald = tmp_path / "yt-dlp", []
    pad.write_bytes(b"vers")

    def mislukt(fout):
        def zoeken(yt, p):
            raise YoutubeFout(fout)
        return zoeken

    with pytest.raises(YoutubeFout):                                    # jonger dan een dag
        youtube.zoek_met_ophalen(YT, pad=pad, ophalen=gehaald.append, zoeken=mislukt("Unable to extract"))
    oud = time.time() - 3 * 24 * 3600
    os.utime(pad, (oud, oud))
    with pytest.raises(YoutubeFout, match="Video unavailable"):         # ligt aan de video zelf
        youtube.zoek_met_ophalen(YT, pad=pad, ophalen=gehaald.append, zoeken=mislukt("Video unavailable"))
    assert gehaald == []


# ── de bewaker ──────────────────────────────────────────────────────────
class NepCtrl:
    """Wat de bewaker van PlayerController gebruikt."""

    def __init__(self) -> None:
        self.path, self.geladen, self.gestopt, self.ytdlp = "", [], 0, None
        self.pos, self.dur, self.af, self.idle, self.paused, self.ytdl_fout = 0.0, 0.0, False, False, False, ""

    def play(self, path, *, loop=True, start=0.0) -> bool:
        self.path, self.af, self.idle = path, False, False
        self.geladen.append((path, loop, start))
        return True

    def stop(self) -> None:
        self.path = ""
        self.gestopt += 1

    def position(self) -> float:
        return self.pos

    def duur(self) -> float:
        return self.dur

    def einde(self) -> bool:
        return self.af

    def leeg(self) -> bool:
        return self.idle

    def gebruik_ytdlp(self, pad, formaat) -> None:
        self.ytdlp = (pad, formaat)


class Opstelling:
    def __init__(self, antwoord=None) -> None:
        self.app = QApplication.instance() or QApplication([])
        self.ctrl, self.t, self.meldingen, self.gezocht = NepCtrl(), 1000.0, 0, []
        self.antwoord = antwoord or (lambda yt: Info(yt, "Haardvuur", 600.0))
        self.speler = YoutubeSpeler(self.ctrl, zoeker=self._zoek, klok=lambda: self.t, in_draad=False)
        self.speler.veranderd.connect(self._gemeld)

    def _zoek(self, yt, meld=None):
        self.gezocht.append(yt)
        uit = self.antwoord(yt)
        if isinstance(uit, Exception):
            raise uit
        return uit

    def _gemeld(self) -> None:
        self.meldingen += 1

    def seconden(self, n: float, *, pos: float | None = None) -> None:
        """De klok n seconden verder (en de film op `pos`), dan één keer kijken."""
        self.t += n
        if pos is not None:
            self.ctrl.pos = pos
        self.speler._tick()


@pytest.fixture
def op():
    o = Opstelling()
    yield o
    o.speler.sluit()


def test_eerst_opzoeken_dan_pas_spelen(op) -> None:
    assert op.speler.status() == {"kan": True, "wens": None, "speelt": None, "titel": "", "toestand": "", "fout": ""}
    op.speler.wil(YT)
    assert op.gezocht == [YT] and op.meldingen == 1 and op.speler.klaar(YT)
    assert op.ctrl.geladen == []                                        # gevonden, maar nog niets onderbroken
    assert op.speler.status()["toestand"] == "klaar" and op.speler.status()["titel"] == "Haardvuur"
    assert op.speler.start(YT)
    assert op.ctrl.geladen == [(URL, True, 0.0)]                        # de lus doet mpv zelf, zonder onderbreking
    assert op.ctrl.ytdlp == (youtube.ytdlp_pad(), youtube.FORMAAT)
    assert op.speler.status() == {"kan": True, "wens": YT, "speelt": YT, "titel": "Haardvuur",
                                  "toestand": "speelt", "fout": ""}
    op.speler.wil(YT)                                                   # nog eens vragen zoekt niet opnieuw
    assert op.gezocht == [YT]


def ronde(op, dur: float = 600.0) -> None:
    """De video speelt één keer uit en mpv begint zelf opnieuw (de positie springt terug naar het begin)."""
    op.seconden(dur / 2, pos=dur / 2)
    op.seconden(dur / 2 - 1, pos=dur - 1)
    op.seconden(2, pos=1.0)


def test_mpv_herhaalt_zelf_en_na_uren_komt_er_bij_een_nieuwe_ronde_een_vers_adres(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 600.0
    start = op.t
    while op.t - start + 601 < VERS_S:                                  # uren lang: mpv herhaalt, niets herladen
        ronde(op)
    assert len(op.ctrl.geladen) == 1 and op.meldingen == 1 and op.speler.speelt == YT
    ronde(op)                                                           # aan het eind van deze ronde is het adres ouder dan 4,5 uur
    assert op.ctrl.geladen == [(URL, True, 0.0), (URL, True, 0.0)]      # vers adres, precies bij het begin
    assert op.speler.hervat[YT] == 0.0 and op.meldingen == 1            # geen alarm: dit is de lus
    ronde(op)
    assert len(op.ctrl.geladen) == 2                                    # de teller loopt weer vanaf het herladen


def test_een_video_die_langer_duurt_dan_het_adres_geldig_is_gaat_verder_waar_hij_was(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 12 * 3600.0
    op.seconden(OUD_S - 10, pos=OUD_S - 10)
    assert len(op.ctrl.geladen) == 1
    op.seconden(20, pos=OUD_S + 10)
    assert op.ctrl.geladen[-1] == (URL, True, OUD_S + 10) and op.meldingen == 1


def test_stopt_mpv_toch_aan_het_eind_dan_begint_hij_opnieuw(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 600.0
    op.seconden(300, pos=300.0)
    op.ctrl.af = True
    op.seconden(300, pos=599.5)
    assert op.ctrl.geladen == [(URL, True, 0.0), (URL, True, 0.0)]
    assert op.speler.hervat[YT] == 0.0 and op.meldingen == 1


def test_stopt_hij_halverwege_dan_gaat_hij_daar_verder(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 600.0
    op.seconden(200, pos=200.0)
    op.ctrl.af = True                                                   # adres verlopen of verbinding weg
    op.seconden(1)
    assert op.ctrl.geladen[-1] == (URL, True, 200.0)
    op.seconden(100, pos=300.0)                                         # het loopt weer
    assert op.speler.speelt == YT and op.meldingen == 1


def test_blijft_hij_haperen_dan_geeft_hij_op_en_probeert_het_later(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 600.0
    op.seconden(200, pos=200.0)
    for n in range(MAX_HERLADEN):
        op.ctrl.af = True
        op.seconden(2)
        assert op.speler.speelt == YT and len(op.ctrl.geladen) == 2 + n
    op.ctrl.af = True
    op.seconden(2)
    assert op.speler.speelt is None and op.ctrl.gestopt == 1
    assert op.meldingen == 2                                            # het venster mag de films weer spelen
    assert not op.speler.klaar(YT) and "haperen" in op.speler.fout
    assert op.speler.status()["toestand"] == "fout"
    assert op.speler._later.isActive() and op.speler._later.interval() == 30_000
    op.speler.wil(YT)                                                   # het venster vraagt het nog eens: wachten
    assert op.gezocht == [YT]
    op.speler._opnieuw()                                                # de wachttijd is om
    assert op.gezocht == [YT, YT] and op.speler.klaar(YT) and op.meldingen == 3
    assert op.speler.fout == ""
    op.speler.start(YT)
    assert op.ctrl.geladen[-1] == (URL, True, 200.0)                    # terug op de plek waar hij was


def test_laden_mislukt_geeft_op_met_de_reden_van_mpv(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.idle, op.ctrl.ytdl_fout = True, "youtube-dl failed: not found or not enough permissions"
    op.seconden(LADEN_S - 1)
    assert op.speler.speelt == YT                                       # mpv krijgt even de tijd
    op.seconden(2)
    assert op.speler.speelt is None and "afspelen mislukt" in op.speler.fout and "not found" in op.speler.fout


def test_een_minuut_stilstaan_laadt_opnieuw(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.dur = 600.0
    op.seconden(100, pos=100.0)
    op.seconden(STIL_S - 1)
    assert len(op.ctrl.geladen) == 1
    op.seconden(2)
    assert op.ctrl.geladen[-1] == (URL, True, 100.0)


def test_opzoeken_mislukt_wacht_steeds_langer(op) -> None:
    op.antwoord = lambda yt: YoutubeFout("Video unavailable")
    op.speler.wil(YT)
    assert not op.speler.klaar(YT) and op.speler.fout == "YouTube: Video unavailable" and op.meldingen == 0
    assert op.speler.status()["toestand"] == "fout" and op.speler.status()["fout"] == "YouTube: Video unavailable"
    wachttijden = [op.speler._later.interval()]
    for _ in range(6):
        op.speler._later.stop()
        op.speler._opnieuw()
        wachttijden.append(op.speler._later.interval())
    assert wachttijden == [30_000, 60_000, 120_000, 300_000, 600_000, 600_000, 600_000]
    op.speler.wil(None)                                                 # Stoppen op het paneel
    assert not op.speler._later.isActive() and op.speler.status()["fout"] == ""


def test_een_andere_film_in_mpv_laat_de_bewaker_los(op) -> None:
    op.speler.wil(YT)
    op.speler.start(YT)
    op.ctrl.play("/films/a1.mp4")                                       # het venster heeft een film gestart
    op.ctrl.af = True
    op.seconden(5)
    assert op.speler.speelt is None and len(op.ctrl.geladen) == 2       # niets opnieuw geladen
    assert not op.speler._kijk.isActive()


def test_een_onverwachte_fout_in_de_zoeker_raakt_de_speler_niet(op) -> None:
    op.antwoord = lambda yt: RuntimeError("stuk")
    op.speler.wil(YT)
    assert "onverwachte fout" in op.speler.fout and op.speler._later.isActive()


def test_kan_de_laptop_het_niet_afspelen_dan_stopt_het_proberen_tot_iemand_opnieuw_klikt(op) -> None:
    op.speler.wil(YT)
    for poging in range(MAX_MISLUKT):
        assert op.speler.klaar(YT)
        op.speler.start(YT)
        op.ctrl.idle = True                                             # mpv krijgt de video niet geladen
        op.seconden(LADEN_S + 1)
        assert op.speler.speelt is None
        if poging < MAX_MISLUKT - 1:
            assert op.speler._later.isActive()
            op.speler._later.stop()
            op.speler._opnieuw()                                        # opnieuw gezocht en weer gevonden
    assert not op.speler._later.isActive() and "opnieuw aan" in op.speler.fout
    assert op.speler.status()["toestand"] == "opgegeven"
    gezocht = len(op.gezocht)
    op.speler.wil(YT)                                                   # het venster vraagt het nog eens: niets
    op.speler._opnieuw()
    assert len(op.gezocht) == gezocht and not op.speler.klaar(YT)
    op.speler.nog_eens()                                                # klik op het paneel
    op.speler.wil(YT)
    assert len(op.gezocht) == gezocht + 1 and op.speler.klaar(YT) and op.speler.fout == ""


def test_loopt_de_video_weer_dan_telt_een_latere_storing_opnieuw_vanaf_nul(op) -> None:
    op.speler.wil(YT)
    for _ in range(MAX_MISLUKT + 2):                                    # steeds: even gespeeld, dan weg
        op.speler.start(YT)
        op.ctrl.dur = 600.0
        op.seconden(60, pos=op.speler.hervat.get(YT, 0.0) + 60.0)
        op.ctrl.idle = True
        op.seconden(LADEN_S + 1)
        assert op.speler._later.isActive()                              # blijft het proberen
        op.speler._later.stop()
        op.speler._opnieuw()
    assert op.speler.klaar(YT)
