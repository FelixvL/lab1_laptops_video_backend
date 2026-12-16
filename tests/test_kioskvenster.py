"""Het kioskvenster met een nep-mpv: doorspelen door de map, willekeurige start, Volgende en springen.

Alles wat het venster wegschrijft (state.json) gaat naar een tijdelijke map, niet naar het project.
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen echt scherm nodig

import sys
import types
from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

FILMS = ["a1.mp4", "a2.mp4", "Map B/b1.mp4", "Map B/b2.mp4", "Map C/c1.mp4"]    # zoals scan_videos ze sorteert


class FakeMPV:
    """Doet alsof hij libmpv is: onthoudt opdrachten en houdt een speellijst bij zoals mpv."""

    def __init__(self, **opts):
        self.props, self.cmds, self.lijst = {}, [], []
        self.pause, self.time_pos, self.duration, self.playlist_pos = False, 0.0, 0.0, None

    def __setitem__(self, k, v):
        self.props[k] = v

    def play(self, path):
        self.cmds.append(("play", path))

    def command(self, *a):
        self.cmds.append(a)
        if a[0] == "loadfile":
            if a[2] == "replace":
                self.lijst, self.playlist_pos = [a[1]], 0
            else:
                self.lijst.append(a[1])

    def terminate(self):
        pass


@pytest.fixture
def venster(tmp_path: Path, monkeypatch):
    monkeypatch.setitem(sys.modules, "mpv", types.SimpleNamespace(MPV=FakeMPV))
    app = QApplication.instance() or QApplication([])
    from cineplayer import main_window
    from cineplayer.config import Config, State
    statefile = tmp_path / "state.json"
    laad, bewaar = State.load.__func__, State.save
    monkeypatch.setattr(State, "load", classmethod(lambda cls, path=statefile: laad(cls, path)))
    monkeypatch.setattr(State, "save", lambda self, path=statefile: bewaar(self, path))
    monkeypatch.setattr(main_window, "load_playlists", lambda: [])
    vids = tmp_path / "videos"
    for rel in FILMS:
        (vids / rel).parent.mkdir(parents=True, exist_ok=True)
        (vids / rel).write_bytes(b"x")
    cfg = Config()
    cfg.videos_dir, cfg.player_id, cfg.programma_url = vids, "test", "http://x.invalid"
    win = main_window.KioskWindow(cfg, kiosk=False)
    yield win
    win.quit_app()
    app.processEvents()


def geladen(win) -> list[str]:
    """De films in mpv's speellijst, als relatief pad, in de volgorde waarin mpv ze kreeg."""
    root = Path(win.cfg.videos_dir).resolve()
    return [Path(p).resolve().relative_to(root).as_posix() for p in win.ctrl.mpv.lijst]


def film_klaar(win, rotatie_index: int) -> None:
    """mpv gaat naar de volgende film in zijn lijst (zoals aan het eind van een film)."""
    mpv = win.ctrl.mpv
    mpv.playlist_pos, mpv.duration, mpv.time_pos = rotatie_index, 300.0, 1.0
    win.ctrl._tick()


def test_opstarten_begint_bij_een_willekeurige_film_en_loopt_door_de_map(venster, monkeypatch) -> None:
    gekozen = {}
    monkeypatch.setattr("random.choice", lambda seq: gekozen.setdefault("uit", list(seq)) and "Map B/b2.mp4")
    venster._after_show()
    assert gekozen["uit"] == FILMS                                  # gekozen uit alle films van de map
    assert venster.status_snapshot()["video"] == "Map B/b2.mp4"
    # daarna: de rest van map B, dan map C, dan weer van voren
    assert geladen(venster) == ["Map B/b2.mp4", "Map C/c1.mp4", "a1.mp4", "a2.mp4", "Map B/b1.mp4"]
    assert venster.ctrl.mpv.props["loop-playlist"] == "inf" and venster.ctrl.mpv.props["loop-file"] == "no"


def test_na_de_laatste_film_van_een_map_volgt_de_volgende_map(venster, monkeypatch) -> None:
    monkeypatch.setattr("random.choice", lambda seq: "Map B/b2.mp4")
    venster._after_show()
    venster.state.positions["Map B/b2.mp4"] = 290.0
    film_klaar(venster, 1)
    assert venster.status_snapshot()["video"] == "Map C/c1.mp4"
    assert "Map B/b2.mp4" not in venster.state.positions          # die film is af: volgende keer van voren
    film_klaar(venster, 2)
    assert venster.status_snapshot()["video"] == "a1.mp4"          # na de laatste map weer van voren


def test_het_paneel_draait_het_doorspelen_niet_terug(venster) -> None:
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    assert geladen(venster)[0] == "a1.mp4"
    film_klaar(venster, 1)
    assert venster.status_snapshot()["video"] == "a2.mp4"
    aantal = sum(1 for c in venster.ctrl.mpv.cmds if c[0] == "loadfile" and c[2] == "replace")
    venster.apply_command({"seq": 5, "video": "a1.mp4"})          # dezelfde opdracht bij de volgende poll
    assert sum(1 for c in venster.ctrl.mpv.cmds if c[0] == "loadfile" and c[2] == "replace") == aantal
    assert venster.status_snapshot()["video"] == "a2.mp4"


def test_een_gekozen_film_begint_daar_en_loopt_door(venster) -> None:
    venster._after_show()
    venster.apply_command({"seq": 7, "video": "Map C/c1.mp4"})
    assert geladen(venster) == ["Map C/c1.mp4", "a1.mp4", "a2.mp4", "Map B/b1.mp4", "Map B/b2.mp4"]
    venster.apply_command({"seq": 8, "video": "Map C/c1.mp4", "seek": {"n": 1, "delta": 0, "naar": 600}})
    assert ("seek", 600.0, "absolute+exact") in venster.ctrl.mpv.cmds


def test_instellingenvenster_toont_de_schermkeuze(venster, tmp_path: Path) -> None:
    venster.cfg.settings_path = tmp_path / "settings.json"
    venster._after_show()
    venster.open_settings()
    cmb = venster.settings_win.cmb_scherm
    assert cmb.count() == 1 + len(QApplication.screens()) and cmb.currentIndex() == 0     # automatisch
    venster.settings_win._kies_scherm(1)
    assert venster.cfg.scherm == "1"
    venster.cfg.scherm = "7"                                        # ingesteld, maar niet aangesloten
    venster.settings_win.refresh_schermen()
    assert "niet aangesloten" in cmb.currentText()


def test_scherm_instelling_wordt_bewaard(venster, tmp_path: Path) -> None:
    venster.cfg.settings_path = tmp_path / "settings.json"
    venster.set_scherm(" 2 ")
    assert venster.cfg.scherm == "2"
    assert '"scherm": "2"' in venster.cfg.settings_path.read_text(encoding="utf-8")
    venster.set_scherm("")
    assert venster.cfg.scherm == ""


# ── spotlight ───────────────────────────────────────────────────────────
def maak_spotlight(tmp_path: Path, monkeypatch, venster) -> Path:
    """Een spotlight 'proef' in een tijdelijke map (geen poster nodig, wel een trailerbestand)."""
    import json
    from cineplayer import main_window, spotlight
    root = tmp_path / "spotlight"
    (root / "proef").mkdir(parents=True)
    (root / "proef" / "film.json").write_text(json.dumps({
        "titel": "Proeffilm", "regie": "Een Regisseur", "cast": ["Speler Een", "Speler Twee"],
        "trailer": {"bestand": "trailer.mp4", "stukken": [[10, 20], [40, 50]]}}), encoding="utf-8")
    (root / "proef" / "trailer.mp4").write_bytes(b"x")
    monkeypatch.setattr(main_window, "vind_films", lambda: spotlight.vind_films(root))
    venster.spotlight.url = ""                     # geen netwerk in de test
    return root / "proef" / "trailer.mp4"


def test_spotlight_speelt_de_trailer_en_stopt_weer(venster, tmp_path: Path, monkeypatch) -> None:
    trailer = maak_spotlight(tmp_path, monkeypatch, venster)
    venster._after_show()
    st = venster.status_snapshot()
    assert st["spotlight"]["films"] == [{"naam": "proef", "titel": "Proeffilm"}]    # het paneel weet wat er op de laptop staat
    assert st["spotlight"]["actief"] is None
    venster.apply_command({"seq": 3, "video": "a1.mp4", "spotlight": "proef"})
    mpv = venster.ctrl.mpv
    assert ("play", str(trailer)) in mpv.cmds
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] == "proef" and st["spotlight"]["titel"] == "Proeffilm"
    assert st["spotlight"]["films"] == [{"naam": "proef", "titel": "Proeffilm"}]
    assert st["video"] is None and st["error"] == ""
    assert not venster.tekstlaag._actief            # de gewone tekstlaag staat uit zolang de spotlight speelt
    # de trailer is geladen: het draaiboek begint, eerst het logo (trailer vertraagd en zonder geluid)
    mpv.duration = 120.0
    venster.spotlight._tick()
    assert venster.status_snapshot()["spotlight"]["scene"] == "opening"
    assert mpv.props["speed"] == 0.5 and mpv.props["volume"] == 0
    assert venster.ctrl._overlay is not None        # er ligt een beeldlaag over de trailer
    # Volgende op het paneel: de volgende scène
    venster.apply_command({"seq": 4, "video": "a1.mp4", "spotlight": "proef", "skip": {"n": 1, "delta": 1}})
    venster.spotlight._tick()
    assert venster.status_snapshot()["spotlight"]["scene"] == "titel"
    # een film kiezen op het paneel stopt de spotlight: tempo en geluid weer gewoon, de map speelt door
    venster.apply_command({"seq": 5, "video": "a2.mp4", "spotlight": None, "skip": {"n": 1, "delta": 1}})
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] is None and st["video"] == "a2.mp4"
    assert mpv.props["speed"] == 1.0 and mpv.props["volume"] == 100
    assert geladen(venster)[0] == "a2.mp4"


def test_spotlight_die_niet_op_de_laptop_staat_laat_de_film_doorspelen(venster, tmp_path: Path, monkeypatch) -> None:
    maak_spotlight(tmp_path, monkeypatch, venster)
    venster._after_show()
    venster.apply_command({"seq": 3, "video": "a1.mp4", "spotlight": "bestaatniet"})
    st = venster.status_snapshot()
    assert st["spotlight"]["actief"] is None and st["video"] == "a1.mp4"
    assert "bestaatniet" in st["error"]


def test_spotlight_gaat_verder_na_een_herstart(venster, tmp_path: Path, monkeypatch) -> None:
    trailer = maak_spotlight(tmp_path, monkeypatch, venster)
    venster.state.spotlight = "proef"               # zo stond het in state.json
    venster._after_show()
    assert ("play", str(trailer)) in venster.ctrl.mpv.cmds
    assert venster.status_snapshot()["spotlight"]["actief"] == "proef"


# ── YouTube als achtergrond ─────────────────────────────────────────────
YT = "bFivPcgQARo"
YT_URL = "https://www.youtube.com/watch?v=" + YT


def nep_youtube(win, antwoord=None) -> list[str]:
    """Het opzoeken van de video namaken (geen draad, geen internet); geeft de lijst van gezochte nummers."""
    from cineplayer.youtube import Info
    gezocht: list[str] = []
    win._yt_antwoord = antwoord or (lambda yt: Info(yt, "Haardvuur", 600.0))

    def zoeker(yt, meld=None):
        gezocht.append(yt)
        uit = win._yt_antwoord(yt)
        if isinstance(uit, Exception):
            raise uit
        return uit

    win.youtube._zoeker, win.youtube._in_draad = zoeker, False
    return gezocht


def gespeeld(win) -> list[str]:
    """Wat er los (niet als speellijst) in mpv is geladen."""
    return [c[1] for c in win.ctrl.mpv.cmds if c[0] == "play"]


def test_youtube_van_het_paneel_speelt_in_een_lus_over_de_films_heen(venster) -> None:
    nep_youtube(venster)
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    mpv = venster.ctrl.mpv
    assert gespeeld(venster) == [YT_URL]
    assert mpv.props["loop-file"] == "inf" and mpv.props["loop-playlist"] == "no"   # mpv herhaalt zelf
    assert mpv.props["ytdl"] is True and "avc1" in mpv.props["ytdl-format"]
    assert any(c[:3] == ("change-list", "script-opts", "append") and c[3].startswith("ytdl_hook-ytdl_path=")
               for c in mpv.cmds)
    s = venster.status_snapshot()
    assert s["video"] is None and s["playlist"] is None and s["error"] == ""
    assert s["youtube"] == {"kan": True, "wens": YT, "speelt": YT, "titel": "Haardvuur", "toestand": "speelt", "fout": ""}
    assert venster.state.youtube == YT
    # dezelfde opdracht bij de volgende poll, en nog eens klikken op dezelfde video: niet opnieuw laden
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    venster.apply_command({"seq": 7, "video": "a1.mp4", "youtube": YT})
    assert gespeeld(venster) == [YT_URL]
    # stopt mpv toch aan het eind (verbinding weg), dan laadt de bewaker hem opnieuw, vanaf het begin
    mpv.duration, mpv.time_pos, mpv.eof_reached = 600.0, 599.0, True
    venster.youtube._tick()
    assert gespeeld(venster) == [YT_URL, YT_URL]


def test_een_film_kiezen_stopt_youtube(venster) -> None:
    nep_youtube(venster)
    venster._after_show()
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    assert venster.status_snapshot()["youtube"]["speelt"] == YT
    venster.apply_command({"seq": 7, "video": "a2.mp4", "youtube": None})
    s = venster.status_snapshot()
    assert s["video"] == "a2.mp4" and geladen(venster)[0] == "a2.mp4"
    assert s["youtube"]["wens"] is None and s["youtube"]["speelt"] is None and s["youtube"]["toestand"] == ""
    assert venster.state.youtube is None
    venster.youtube._tick()                                         # de bewaker laat de film met rust
    assert gespeeld(venster) == [YT_URL]


def test_lukt_youtube_niet_dan_spelen_de_films_door_met_de_reden_op_het_paneel(venster) -> None:
    from cineplayer.youtube import Info, YoutubeFout
    gezocht = nep_youtube(venster, lambda yt: YoutubeFout("Video unavailable"))
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    aantal = len(venster.ctrl.mpv.cmds)
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    s = venster.status_snapshot()
    assert s["video"] == "a1.mp4" and gespeeld(venster) == []       # de film is niet onderbroken
    assert not any(c[0] == "loadfile" for c in venster.ctrl.mpv.cmds[aantal:])
    assert s["error"] == "YouTube: Video unavailable"
    assert s["youtube"]["toestand"] == "fout" and s["youtube"]["speelt"] is None
    # later lukt het wel: dan neemt YouTube het over
    venster._yt_antwoord = lambda yt: Info(yt, "Haardvuur", 600.0)
    venster.youtube._opnieuw()
    assert gezocht == [YT, YT] and gespeeld(venster) == [YT_URL]
    s = venster.status_snapshot()
    assert s["video"] is None and s["error"] == "" and s["youtube"]["toestand"] == "speelt"


def test_valt_youtube_weg_dan_komen_de_films_terug_en_daarna_youtube_weer(venster) -> None:
    nep_youtube(venster)
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "Map B/b1.mp4"})
    venster.apply_command({"seq": 6, "video": "Map B/b1.mp4", "youtube": YT})
    mpv = venster.ctrl.mpv
    mpv.duration, mpv.time_pos = 600.0, 250.0
    venster.youtube._tick()
    mpv.idle_active = True                                          # mpv heeft niets meer (verbinding weg)
    venster.youtube._gestart -= 60
    venster.youtube._tick()
    s = venster.status_snapshot()
    assert s["video"] == "Map B/b1.mp4" and geladen(venster)[0] == "Map B/b1.mp4"
    assert "afspelen mislukt" in s["error"] and s["youtube"]["toestand"] == "fout"
    mpv.idle_active = False
    venster.youtube._opnieuw()                                      # de wachttijd is om: opnieuw gezocht en gevonden
    assert gespeeld(venster)[-1] == YT_URL and venster.status_snapshot()["youtube"]["speelt"] == YT
    assert venster.ctrl._pending_start == 250.0                     # verder waar hij was


def test_youtube_bij_het_opstarten_eerst_een_film_tot_de_video_gevonden_is(venster, monkeypatch) -> None:
    from cineplayer.youtube import Info, YoutubeFout
    nep_youtube(venster, lambda yt: YoutubeFout("geen verbinding"))
    monkeypatch.setattr("random.choice", lambda seq: "a2.mp4")
    venster.state.youtube = YT                                      # stond nog in state.json van de vorige keer
    venster._after_show()
    assert venster.status_snapshot()["video"] == "a2.mp4"           # geen zwart scherm
    venster._yt_antwoord = lambda yt: Info(yt, "Haardvuur", 600.0)
    venster.youtube._opnieuw()
    assert venster.status_snapshot()["youtube"]["speelt"] == YT
    # het eerste contact met het paneel (zelfde video) laadt niets opnieuw
    venster.apply_command({"seq": 40, "video": None, "youtube": YT})
    assert gespeeld(venster) == [YT_URL]


def test_de_laptop_neemt_alleen_een_nummer_aan_geen_link(venster) -> None:
    gezocht = nep_youtube(venster)
    venster._after_show()
    for fout in (YT_URL, "https://nep.example/x", YT + "x", "--exec=iets", 12345, {"id": YT}, ""):
        venster.apply_command({"seq": 9, "video": "a1.mp4", "youtube": fout})
        assert venster.state.youtube is None
    assert gezocht == [] and gespeeld(venster) == []


def test_spotlight_gaat_voor_en_daarna_komt_youtube_terug(venster) -> None:
    nep_youtube(venster)
    venster._after_show()
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    venster.apply_command({"seq": 7, "video": "a1.mp4", "youtube": YT, "spotlight": "bestaat-niet"})
    s = venster.status_snapshot()                                   # spotlight is er niet: YouTube speelt gewoon door
    assert "Spotlight niet gevonden" in s["error"] and s["youtube"]["speelt"] == YT
    assert gespeeld(venster) == [YT_URL]


def test_instellingenvenster_stopt_youtube_en_start_speler_brengt_hem_terug(venster, monkeypatch) -> None:
    nep_youtube(venster)
    venster._after_show()
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    monkeypatch.setattr(venster, "_show_player", lambda: None)
    venster.open_settings()
    venster.youtube._tick()
    assert venster.status_snapshot()["youtube"]["speelt"] is None
    venster.resume_player()
    assert gespeeld(venster) == [YT_URL, YT_URL] and venster.status_snapshot()["youtube"]["speelt"] == YT


def test_state_onthoudt_alleen_een_geldig_youtube_nummer(tmp_path: Path) -> None:
    import json
    from cineplayer.config import State
    f = tmp_path / "state.json"
    for waarde, verwacht in ((YT, YT), (YT_URL, None), ("x", None), (5, None), (None, None)):
        f.write_text(json.dumps({"youtube": waarde}), encoding="utf-8")
        assert State.load(f).youtube == verwacht
    st = State.load(f)
    st.youtube = YT
    st.save(f)
    assert json.loads(f.read_text(encoding="utf-8"))["youtube"] == YT


def test_dezelfde_youtube_video_opnieuw_aanklikken_probeert_het_meteen_weer(venster) -> None:
    from cineplayer.youtube import Info, YoutubeFout
    gezocht = nep_youtube(venster, lambda yt: YoutubeFout("geen verbinding"))
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})
    assert gezocht == [YT] and venster.youtube._later.isActive()    # wacht 30 seconden op de volgende poging
    venster.apply_command({"seq": 6, "video": "a1.mp4", "youtube": YT})          # gewone poll: blijft wachten
    venster.apply_command({"seq": 7, "video": "a1.mp4", "youtube": YT, "overlay": {"aan": True}})   # klik op de tekstlaag: ook
    assert gezocht == [YT]
    venster._yt_antwoord = lambda yt: Info(yt, "Haardvuur", 600.0)
    venster.apply_command({"seq": 8, "video": "a1.mp4", "youtube": YT, "overlay": {"aan": True}})   # de video opnieuw aangeklikt
    assert gezocht == [YT, YT] and venster.status_snapshot()["youtube"]["speelt"] == YT


# ── afbeelding over de film (zie ook test_afbeelding.py) ────────────────
def nep_afbeelding(win, tmp_path: Path) -> str:
    """De laptop 'haalt' één PNG met een doorzichtige helft op, zonder netwerk en zonder draad. Geeft de naam."""
    from PyQt6.QtCore import QBuffer, QIODevice
    from PyQt6.QtGui import QColor, QImage
    from cineplayer.afbeelding import naam_voor
    img = QImage(400, 200, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    for y in range(200):
        for x in range(200, 400):
            img.setPixelColor(x, y, QColor(255, 0, 0, 255))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    data = bytes(buf.data())

    def ophaler(adres, sleutel, naam, doel):
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_bytes(data)
        return doel

    win.afbeelding._ophaler, win.afbeelding._in_draad, win.afbeelding._map = ophaler, False, tmp_path / "afb"
    return naam_voor(data)


def afb_cmds(win, wat: str) -> list[tuple]:
    """Wat mpv over de laag van de afbeelding (nummer 0) te horen kreeg."""
    return [c for c in win.ctrl.mpv.cmds if c[0] == wat and c[1] == 0]


def test_een_afbeelding_van_het_paneel_komt_over_de_film_en_blijft_bij_een_andere_film(venster, tmp_path: Path) -> None:
    naam = nep_afbeelding(venster, tmp_path)
    venster._after_show()
    venster.apply_command({"seq": 5, "video": "a1.mp4"})
    mpv = venster.ctrl.mpv
    geladen_n = lambda: sum(1 for c in mpv.cmds if c[0] == "loadfile" and c[2] == "replace")     # noqa: E731
    n = geladen_n()
    stand = {"afbeelding": {"naam": naam, "s": 40, "x": 50, "y": -50}}
    venster.apply_command({"seq": 6, "video": "a1.mp4", "overlay": stand})
    assert geladen_n() == n                                         # de film loopt gewoon door
    (add,) = afb_cmds(venster, "overlay-add")
    # ("overlay-add", nummer, x, y, adres, 0, "bgra", breedte, hoogte, bytes per regel)
    assert add[5:7] == (0, "bgra") and add[7] > 0 and abs(add[7] - 2 * add[8]) <= 2     # de verhouding 2:1 blijft
    assert add[2] == venster.afbeelding._w - add[7] and add[3] == 0  # rechtsboven, precies tegen de rand
    ov = venster.status_snapshot()["overlay"]
    assert ov["afbeelding"] == {"naam": naam, "s": 40, "x": 50, "y": -50}
    assert ov["afbeelding_staat"] == {"toestand": "toont", "fout": ""}
    assert ov["rects"]["afbeelding"]["y"] == 0.0 and "preview" in ov and not ov["aan"]
    # een andere film: mpv krijgt de afbeelding opnieuw, en hij is tussendoor niet weggehaald
    venster.apply_command({"seq": 7, "video": "a2.mp4", "overlay": stand})
    QApplication.instance().processEvents()
    assert len(afb_cmds(venster, "overlay-add")) == 2 and afb_cmds(venster, "overlay-remove") == []
    # de tekst erbij aan: de afbeelding blijft, de tekst komt in de laag erboven (nummer 1)
    venster.apply_command({"seq": 8, "video": "a2.mp4", "overlay": {**stand, "aan": True, "eigen_tekst": "Welkom"}})
    assert any(c[0] == "overlay-add" and c[1] == 1 for c in mpv.cmds) and afb_cmds(venster, "overlay-remove") == []
    assert set(venster.status_snapshot()["overlay"]["rects"]) == {"eigen", "afbeelding", naam}
    # weghalen op het paneel
    venster.apply_command({"seq": 9, "video": "a2.mp4", "overlay": {"aan": True, "eigen_tekst": "Welkom"}})
    assert len(afb_cmds(venster, "overlay-remove")) == 1
    ov = venster.status_snapshot()["overlay"]
    assert ov["afbeelding"]["naam"] == "" and ov["afbeelding_staat"]["toestand"] == "" and set(ov["rects"]) == {"eigen"}


def test_de_afbeelding_komt_terug_na_een_herstart_en_gaat_weg_bij_het_instellingenvenster(venster, tmp_path: Path, monkeypatch) -> None:
    from cineplayer.config import State
    naam = nep_afbeelding(venster, tmp_path)
    bewaard = State.load().overlay | {"afbeelding": {"naam": naam, "s": 100, "x": 0, "y": 0}}
    del bewaard["afbeeldingen"]                                     # een state.json van voor de lijst kent alleen het losse veld
    venster.state.overlay = bewaard
    venster.state.save()
    assert State.load().overlay["afbeelding"] == {"naam": naam, "s": 100, "x": 0, "y": 0}      # bewaard in state.json
    venster._after_show()                                           # zo begint de speler na een herstart
    assert len(afb_cmds(venster, "overlay-add")) == 1
    assert venster.status_snapshot()["overlay"]["afbeelding_staat"]["toestand"] == "toont"
    monkeypatch.setattr(venster, "_show_player", lambda: None)
    venster.open_settings()
    QApplication.instance().processEvents()
    assert len(afb_cmds(venster, "overlay-remove")) == 1
    assert venster.status_snapshot()["overlay"]["afbeelding_staat"]["toestand"] == "klaar"
    venster.resume_player()
    assert len(afb_cmds(venster, "overlay-add")) == 2


def test_twee_afbeeldingen_tegelijk_en_na_een_herstart_weer(venster, tmp_path: Path) -> None:
    from cineplayer.config import State
    een = nep_afbeelding(venster, tmp_path)
    twee = een[:-5] + ("0" if een[-5] != "0" else "1") + een[-4:]   # een tweede naam; de ophaler geeft hetzelfde plaatje
    venster._after_show()
    lijst = [{"naam": een, "s": 20, "x": -50, "y": -50}, {"naam": twee, "s": 20, "x": 50, "y": 50}]
    venster.apply_command({"seq": 5, "video": "a1.mp4", "overlay": {"afbeelding": lijst[0], "afbeeldingen": lijst}})
    add = afb_cmds(venster, "overlay-add")[-1]                      # één laag in mpv, over het hele beeld
    assert add[2:4] == (0, 0) and add[7:9] == (venster.afbeelding._w, venster.afbeelding._h)
    ov = venster.status_snapshot()["overlay"]
    assert ov["afbeeldingen"] == lijst and ov["afbeelding"] == lijst[0]
    assert set(ov["rects"]) == {"afbeelding", een, twee} and ov["rects"]["afbeelding"] == ov["rects"][een]
    assert {n: s["toestand"] for n, s in ov["afbeeldingen_staat"].items()} == {een: "toont", twee: "toont"}
    assert State.load().overlay["afbeeldingen"] == lijst            # bewaard in state.json, dus ook na een herstart
    venster.apply_command({"seq": 6, "video": "a1.mp4", "overlay": {"afbeelding": lijst[1], "afbeeldingen": lijst[1:]}})
    assert set(venster.status_snapshot()["overlay"]["rects"]) == {"afbeelding", twee}
    assert afb_cmds(venster, "overlay-remove") == []                # de tweede bleef staan, er is niets geknipperd
