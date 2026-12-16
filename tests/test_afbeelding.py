"""De afbeelding over de film: de naam, de plek op het scherm, ophalen bij het paneel (met een nep-paneel op
een eigen poort) en de laag in mpv (met nepbesturing). Niets gaat naar het project: alles in een tijdelijke map.
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import hashlib
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QColor, QImage, QImageReader
from PyQt6.QtWidgets import QApplication

from cineplayer import afbeelding
from cineplayer.afbeelding import AfbeeldingFout, naam_ok, naam_voor, pad_van, plek, soort_van
from cineplayer.config import AFBEELDINGEN_MAX, afbeelding_van, afbeeldingen_van, parse_overlay


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def plaatje(w: int = 400, h: int = 200, soort: str = "PNG") -> bytes:
    """Een rood vlak met een doorzichtige linkerhelft (bij een JPG is die zwart: JPG kent geen doorzichtigheid)."""
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 0, 0))
    for y in range(h):
        for x in range(w // 2, w):
            img.setPixelColor(x, y, QColor(255, 0, 0, 255))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    assert img.save(buf, soort)
    return bytes(buf.data())


# ── naam en soort ───────────────────────────────────────────────────────
def test_alleen_een_naam_van_het_paneel_telt() -> None:
    assert naam_ok("3f2a9c0d1b7e4a55.png") and naam_ok("0000000000000000.webp")
    for fout in ("", None, 5, "logo.png", "3f2a9c0d1b7e4a55.exe", "3F2A9C0D1B7E4A55.png", "3f2a9c0d1b7e4a55.png ",
                 "../3f2a9c0d1b7e4a55.png", "3f2a9c0d1b7e4a55.png/..", "3f2a9c0d1b7e4a5.png", "3f2a9c0d1b7e4a55.jpeg"):
        assert not naam_ok(fout), fout
    with pytest.raises(ValueError):
        pad_van("../../settings.json")
    assert pad_van("3f2a9c0d1b7e4a55.png", Path("/x")) == Path("/x/3f2a9c0d1b7e4a55.png")


def test_de_soort_komt_uit_de_inhoud_en_de_naam_uit_het_controlegetal(app) -> None:
    png, jpg = plaatje(), plaatje(soort="JPG")
    assert soort_van(png) == "png" and soort_van(jpg) == "jpg"
    assert soort_van(b"GIF89a....") == "gif" and soort_van(b"RIFF\x10\x00\x00\x00WEBPVP8 ") == "webp"
    assert soort_van(b"<?php echo 1;") is None and soort_van(b"") is None
    assert naam_voor(png) == hashlib.sha256(png).hexdigest()[:16] + ".png"
    assert naam_ok(naam_voor(jpg))
    with pytest.raises(ValueError):
        naam_voor(b"MZ\x90\x00 geen afbeelding")


def test_het_adres_is_hetzelfde_api_php_als_waar_de_speler_zich_meldt() -> None:
    naam = "3f2a9c0d1b7e4a55.png"
    assert (afbeelding.bestand_url("https://0111.nl/lab-1/laptops/api.php", naam)
            == "https://0111.nl/lab-1/laptops/api.php?action=afbeelding_bestand&naam=3f2a9c0d1b7e4a55.png")
    assert afbeelding.bestand_url("http://127.0.0.1:8765/api.php?x=1#y", naam).endswith("/api.php?action=afbeelding_bestand&naam=" + naam)
    with pytest.raises(AfbeeldingFout):
        afbeelding.bestand_url("", naam)
    with pytest.raises(ValueError):
        afbeelding.bestand_url("https://0111.nl/api.php", "x&naam=../a.png")


# ── de plek op het scherm ───────────────────────────────────────────────
def test_de_grootte_is_een_deel_van_het_scherm_en_de_verhouding_blijft() -> None:
    assert plek(1920, 1080, 400, 200, 40, 0, 0) == (576, 348, 768, 384)        # past in 40 % van de breedte
    assert plek(1920, 1080, 200, 400, 40, 0, 0) == (852, 324, 216, 432)        # staand: 40 % van de hoogte
    assert plek(1920, 1080, 400, 200, 100, 0, 0) == (0, 60, 1920, 960)         # zo groot als past
    assert plek(1920, 1080, 1920, 1080, 100, 0, 0) == (0, 0, 1920, 1080)       # schermvullend
    assert plek(1920, 1080, 4000, 3000, 50, 0, 0)[2:] == (720, 540)            # een grote foto wordt verkleind


def test_de_plek_is_een_deel_van_de_vrije_ruimte_dus_nooit_van_het_scherm_af() -> None:
    assert plek(1920, 1080, 400, 200, 40, -50, -50)[:2] == (0, 0)              # linksboven
    assert plek(1920, 1080, 400, 200, 40, 50, 50)[:2] == (1152, 696)           # rechtsonder: precies tegen de rand
    assert plek(1920, 1080, 400, 200, 40, 500, -500)[:2] == (1152, 0)          # buiten de grenzen = de grens
    for s in (5, 33, 100, 400):
        for x in (-50, -13, 0, 50):
            links, boven, tw, th = plek(1366, 768, 640, 360, s, x, -x)
            assert 0 <= links and links + tw <= 1366 and 0 <= boven and boven + th <= 768
    assert plek(0, 0, 400, 200, 40, 0, 0) == (0, 0, 0, 0)                      # nog geen venster


# ── de instellingen uit de opdracht ─────────────────────────────────────
def test_de_opdracht_wordt_netjes_gemaakt() -> None:
    assert afbeelding_van(None) == {"naam": "", "s": 40, "x": 0, "y": 0}
    assert afbeelding_van({"naam": "3f2a9c0d1b7e4a55.png", "s": 250, "x": -80, "y": 12.5}) == {
        "naam": "3f2a9c0d1b7e4a55.png", "s": 100, "x": -50, "y": 12.5}
    assert afbeelding_van({"naam": "https://evil.example/x.png", "s": "groot"}) == {"naam": "", "s": 40, "x": 0, "y": 0}
    assert afbeelding_van({"naam": "../../state.json"})["naam"] == ""
    assert parse_overlay(None)["afbeelding"] == {"naam": "", "s": 40, "x": 0, "y": 0}
    assert parse_overlay({"aan": True, "afbeelding": {"naam": "3f2a9c0d1b7e4a55.jpg", "s": 1}})["afbeelding"] == {
        "naam": "3f2a9c0d1b7e4a55.jpg", "s": 5, "x": 0, "y": 0}


# ── ophalen bij het paneel ──────────────────────────────────────────────
@pytest.fixture
def paneel(app):
    """Een nep-paneel: geeft de afbeeldingen uit `bestanden` aan wie de goede sleutel heeft."""
    bestanden: dict[str, bytes] = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            naam = (q.get("naam") or [""])[0]
            if self.headers.get("X-Api-Key") != "sleutel":
                code, data = 401, b"{}"
            elif (q.get("action") or [""])[0] != "afbeelding_bestand" or naam not in bestanden:
                code, data = 404, b"{}"
            else:
                code, data = 200, bestanden[naam]
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a) -> None:
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/api.php", bestanden
    srv.shutdown()
    srv.server_close()


def test_ophalen_bewaart_het_bestand_als_de_inhoud_bij_de_naam_hoort(paneel, tmp_path: Path) -> None:
    url, bestanden = paneel
    png = plaatje()
    naam = naam_voor(png)
    bestanden[naam] = png
    doel = afbeelding.haal_op(url, "sleutel", naam, tmp_path / "afb" / naam)
    assert doel.read_bytes() == png and [p.name for p in doel.parent.iterdir()] == [naam]


def test_een_ander_bestand_onder_dezelfde_naam_komt_er_niet_in(paneel, tmp_path: Path) -> None:
    url, bestanden = paneel
    naam = naam_voor(plaatje())
    bestanden[naam] = plaatje(300, 300)            # iemand heeft op de server een ander bestand neergezet
    with pytest.raises(AfbeeldingFout, match="klopt niet"):
        afbeelding.haal_op(url, "sleutel", naam, tmp_path / naam)
    assert list(tmp_path.iterdir()) == []


def test_fouten_van_het_paneel_geven_een_leesbare_reden(paneel, tmp_path: Path) -> None:
    url, bestanden = paneel
    naam = naam_voor(plaatje())
    with pytest.raises(AfbeeldingFout, match="niet meer op het paneel"):
        afbeelding.haal_op(url, "sleutel", naam, tmp_path / naam)
    bestanden[naam] = plaatje()
    with pytest.raises(AfbeeldingFout, match="API-sleutel"):
        afbeelding.haal_op(url, "verkeerd", naam, tmp_path / naam)
    with pytest.raises(AfbeeldingFout, match="geen verbinding"):
        afbeelding.haal_op("http://127.0.0.1:9/api.php", "sleutel", naam, tmp_path / naam, timeout=2)
    assert list(tmp_path.iterdir()) == []


def test_opruimen_laat_de_nieuwste_staan_en_de_huidige_altijd(tmp_path: Path) -> None:
    namen = [f"{i:016x}.png" for i in range(6)]
    for i, n in enumerate(namen):
        (tmp_path / n).write_bytes(b"x")
        os.utime(tmp_path / n, (1000 + i, 1000 + i))
    (tmp_path / "iets-anders.txt").write_text("blijft")
    assert afbeelding.ruim_op(tmp_path, houd=namen[0], maximum=3) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted([namen[0], namen[3], namen[4], namen[5], "iets-anders.txt"])


# ── de laag in mpv ──────────────────────────────────────────────────────
class FakeCtrl:
    """Doet alsof hij mpv is: onthoudt elke keer dat de afbeelding is neergezet (None = weggehaald)."""

    def __init__(self) -> None:
        self.gezet: list = []

    def set_afbeelding(self, image, x: int = 0, y: int = 0) -> None:
        self.gezet.append(None if image is None else (image, x, y))

    def set_overlay(self, image) -> None:
        self.tekst = image


def laag(tmp_path: Path, bestanden: dict[str, bytes], ctrl=None):
    """Een Afbeeldinglaag die 'ophaalt' uit een woordenboek, zonder draad en zonder netwerk."""
    from cineplayer.afbeelding_laag import Afbeeldinglaag
    gehaald: list[str] = []

    def ophaler(adres, sleutel, naam, doel):
        gehaald.append(naam)
        if naam not in bestanden:
            raise AfbeeldingFout("de afbeelding staat niet meer op het paneel")
        doel.parent.mkdir(parents=True, exist_ok=True)
        doel.write_bytes(bestanden[naam])
        return doel

    ctrl = ctrl or FakeCtrl()
    a = Afbeeldinglaag(ctrl, lambda: ("http://x.invalid/api.php", "sleutel"), ophaler=ophaler,
                       map_=tmp_path / "afb", in_draad=False)
    return a, ctrl, gehaald


def test_de_afbeelding_komt_op_maat_en_op_zijn_plek_met_doorzichtigheid(app, tmp_path: Path) -> None:
    png = plaatje()
    naam = naam_voor(png)
    a, ctrl, gehaald = laag(tmp_path, {naam: png})
    a.configure([{"naam": naam, "s": 40, "x": 50, "y": -50}])
    assert gehaald == [naam] and ctrl.gezet == []           # opgehaald, maar er speelt nog geen film
    assert a.status() == {"toestand": "klaar", "fout": ""}
    a.set_actief(True, 1920, 1080)
    img, x, y = ctrl.gezet[-1]
    assert (img.width(), img.height(), x, y) == (768, 384, 1152, 0)
    assert img.format() == QImage.Format.Format_ARGB32_Premultiplied
    assert img.pixelColor(10, 190).alpha() == 0             # de doorzichtige helft blijft doorzichtig
    assert img.pixelColor(700, 190) == QColor(255, 0, 0, 255)
    assert a.status()["toestand"] == "toont" and a.zichtbaar
    assert a.rect == {"x": 0.6, "y": 0.0, "w": 0.4, "h": 0.3556}


def test_verplaatsen_haalt_niet_opnieuw_op_en_schaalt_niet_opnieuw(app, tmp_path: Path) -> None:
    png = plaatje()
    naam = naam_voor(png)
    a, ctrl, gehaald = laag(tmp_path, {naam: png})
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": naam, "s": 40}])
    eerste = ctrl.gezet[-1][0]
    seinen: list[int] = []
    a.veranderd.connect(lambda: seinen.append(1))
    a.configure([{"naam": naam, "s": 40, "x": -50, "y": 50}])
    assert ctrl.gezet[-1][0] is eerste and ctrl.gezet[-1][1:] == (0, 696)
    a.configure([{"naam": naam, "s": 40, "x": -50, "y": 50}])         # dezelfde opdracht bij de volgende poll
    assert len(ctrl.gezet) == 2 and seinen == [1] and gehaald == [naam]
    a.configure([{"naam": naam, "s": 100, "x": 0, "y": 0}])           # groter: wel opnieuw schalen
    assert (ctrl.gezet[-1][0].width(), ctrl.gezet[-1][1:]) == (1920, (0, 60))


def test_bij_een_andere_film_knippert_de_afbeelding_niet(app, tmp_path: Path) -> None:
    png = plaatje()
    naam = naam_voor(png)
    a, ctrl, _ = laag(tmp_path, {naam: png})
    a.configure([{"naam": naam}])
    a.set_actief(True, 1280, 720)
    a.set_actief(False)                     # zo begint elke wissel van film ...
    a.set_actief(True, 1280, 720)           # ... en meteen speelt de volgende
    app.processEvents()
    assert len(ctrl.gezet) == 1 and a.zichtbaar
    a.set_actief(False)                     # het instellingenvenster gaat open: nu wel weg
    app.processEvents()
    assert ctrl.gezet[-1] is None and not a.zichtbaar and a.rect is None
    assert a.status()["toestand"] == "klaar"


def test_weghalen_en_een_andere_kiezen(app, tmp_path: Path) -> None:
    een, twee = plaatje(), plaatje(300, 300)
    a, ctrl, gehaald = laag(tmp_path, {naam_voor(een): een, naam_voor(twee): twee})
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": naam_voor(een)}])
    a.configure([{"naam": naam_voor(twee), "s": 50}])
    assert (ctrl.gezet[-1][0].width(), ctrl.gezet[-1][0].height()) == (540, 540)
    a.configure([])
    assert ctrl.gezet[-1] is None and a.status() == {"toestand": "", "fout": ""}
    a.configure([{"naam": naam_voor(een)}])                   # staat nog op de laptop: niet opnieuw ophalen
    assert gehaald == [naam_voor(een), naam_voor(twee)] and ctrl.gezet[-1][0].width() == 768


def test_lukt_ophalen_niet_dan_staat_de_reden_in_de_status_en_komt_er_een_nieuwe_poging(app, tmp_path: Path) -> None:
    png = plaatje()
    naam = naam_voor(png)
    bestanden: dict[str, bytes] = {}
    a, ctrl, gehaald = laag(tmp_path, bestanden)
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": naam}])
    assert a.status() == {"toestand": "fout", "fout": "Afbeelding: de afbeelding staat niet meer op het paneel"}
    assert ctrl.gezet == [] and a._later.isActive() and a._later.interval() == 10_000
    bestanden[naam] = png                   # het paneel heeft hem weer
    a._opnieuw()                            # (wat de wekker na 10 seconden doet)
    assert a.status() == {"toestand": "toont", "fout": ""} and len(ctrl.gezet) == 1 and gehaald == [naam, naam]
    a.sluit()


def test_een_bestand_dat_geen_afbeelding_is_wordt_niet_getoond_en_niet_steeds_opnieuw_gelezen(app, tmp_path: Path) -> None:
    naam = "3f2a9c0d1b7e4a55.png"
    a, ctrl, _ = laag(tmp_path, {naam: b"dit is geen afbeelding"})
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": naam}])
    assert a.status()["toestand"] == "fout" and "kan deze afbeelding niet lezen" in a.status()["fout"]
    a.configure([{"naam": naam, "x": 10}])
    assert ctrl.gezet == []


def test_de_laptop_kan_de_soorten_lezen_die_het_paneel_aanneemt(app, tmp_path: Path) -> None:
    kan = {bytes(f).decode() for f in QImageReader.supportedImageFormats()}
    assert {"png", "jpg", "gif", "webp"} <= kan
    from cineplayer.afbeelding_laag import lees
    for soort in ("PNG", "JPG", "WEBP"):
        pad = tmp_path / f"proef.{soort.lower()}"
        pad.write_bytes(plaatje(soort=soort))
        assert lees(pad).width() == 400
    with pytest.raises(AfbeeldingFout):
        lees(tmp_path / "bestaat-niet.png")


# ── samen met de tekstlaag: miniatuur en status voor het paneel ─────────
def test_de_miniatuur_en_het_vak_gaan_mee_ook_als_de_tekst_uit_staat(app, tmp_path: Path) -> None:
    from cineplayer.tekstlaag import Tekstlaag
    png = plaatje()
    naam = naam_voor(png)
    a, ctrl, _ = laag(tmp_path, {naam: png})
    t = Tekstlaag(ctrl, "http://x.invalid", None)
    t.afbeelding = a
    a.veranderd.connect(t.afbeelding_veranderd)
    stand = {"aan": False, "afbeelding": {"naam": naam, "s": 40, "x": -50, "y": -50}}
    t.configure(stand)
    a.configure([stand["afbeelding"]])
    t.set_actief(True, 1920, 1080)
    a.set_actief(True, 1920, 1080)
    st = t.status()
    assert st["afbeelding"] == {"naam": naam, "s": 40, "x": -50, "y": -50}
    assert st["afbeelding_staat"] == {"toestand": "toont", "fout": ""}
    vak = {"x": 0.0, "y": 0.0, "w": 0.4, "h": 0.3556}
    assert st["rects"] == {"afbeelding": vak, naam: vak}    # de eerste ook onder de oude naam (het oude paneel)
    assert st["afbeeldingen"] == [st["afbeelding"]] and st["afbeeldingen_staat"] == {naam: {"toestand": "toont", "fout": ""}}
    assert not st["klaar"] and not st["zichtbaar"]          # de tekst zelf staat uit
    import base64
    mini = QImage.fromData(base64.b64decode(st["preview"]))
    assert (mini.width(), mini.height()) == (480, 270)
    rood, grijs = mini.pixelColor(150, 50), mini.pixelColor(40, 50)     # rechterhelft van de afbeelding / doorzichtige helft
    assert rood.red() > 200 and rood.green() < 60
    assert abs(grijs.red() - 96) < 12 and abs(grijs.green() - 104) < 12  # daar zie je de (grijze) film erdoor
    t.stop()


def test_alleen_de_afbeelding_veranderen_tekent_de_tekst_niet_opnieuw(app, tmp_path: Path) -> None:
    from cineplayer.tekstlaag import Tekstlaag
    png = plaatje()
    naam = naam_voor(png)
    a, ctrl, _ = laag(tmp_path, {naam: png})
    t = Tekstlaag(ctrl, "http://x.invalid", None)
    t.afbeelding = a
    a.veranderd.connect(t.afbeelding_veranderd)
    stand = {"aan": True, "eigen_tekst": "Welkom", "afbeelding": {"naam": naam}}
    t.set_actief(True, 1280, 720)
    a.set_actief(True, 1280, 720)
    t.configure(stand)
    a.configure([stand["afbeelding"]])
    tekst = ctrl.tekst
    getekend: list[int] = []
    t.refresh = lambda *args, **kw: getekend.append(1)       # type: ignore[method-assign]
    stand = {**stand, "afbeelding": {"naam": naam, "x": 50, "y": 50}}
    t.configure(stand)
    a.configure([stand["afbeelding"]])
    assert getekend == [] and ctrl.tekst is tekst            # de tekst is niet aangeraakt
    st = t.status()
    assert st["afbeelding"]["x"] == 50 and set(st["rects"]) == {"eigen", "afbeelding", naam} and st["klaar"]
    assert st["rects"]["afbeelding"]["x"] > 0.5
    t.stop()


# ── meer afbeeldingen tegelijk (13 december) ────────────────────────────
def test_de_lijst_uit_de_opdracht_en_een_paneel_dat_er_maar_een_kent() -> None:
    namen = [f"{i:016x}.png" for i in range(12)]
    een = {"naam": namen[0], "s": 30, "x": 5, "y": -5}
    o = parse_overlay({"afbeelding": een})                          # een paneel van voor de lijst
    assert o["afbeeldingen"] == [een] and o["afbeelding"] == een
    o = parse_overlay({"afbeelding": {"naam": namen[9]}, "afbeeldingen": [een, {"naam": namen[1]}, {"naam": "../x.png"}, "onzin", een]})
    assert [a["naam"] for a in o["afbeeldingen"]] == namen[:2]      # geen naam telt niet, dubbel telt één keer
    assert o["afbeelding"] == een                                   # en de eerste van de lijst wint van het losse veld
    o = parse_overlay({"afbeelding": een, "afbeeldingen": []})
    assert o["afbeeldingen"] == [] and o["afbeelding"]["naam"] == ""
    assert len(afbeeldingen_van({"afbeeldingen": [{"naam": n} for n in namen]})) == AFBEELDINGEN_MAX
    assert afbeeldingen_van(None) == [] and parse_overlay(o) == o


def test_meer_afbeeldingen_tegelijk_elk_op_zijn_plek_in_een_beeld(app, tmp_path: Path) -> None:
    een, twee = plaatje(), plaatje(300, 300)
    n1, n2 = naam_voor(een), naam_voor(twee)
    a, ctrl, gehaald = laag(tmp_path, {n1: een, n2: twee})
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": n1, "s": 20, "x": -50, "y": -50}, {"naam": n2, "s": 20, "x": 50, "y": 50}])
    assert gehaald == [n1, n2]
    vel, x, y = ctrl.gezet[-1]
    assert (vel.width(), vel.height(), x, y) == (1920, 1080, 0, 0)
    assert vel.format() == QImage.Format.Format_ARGB32_Premultiplied
    assert vel.pixelColor(960, 540).alpha() == 0                    # ertussen zie je de film
    assert vel.pixelColor(380, 100) == QColor(255, 0, 0, 255)       # de eerste, linksboven (rechterhelft rood)
    assert vel.pixelColor(1910, 1000) == QColor(255, 0, 0, 255)     # de tweede, rechtsonder
    assert a.rects == {n1: {"x": 0.0, "y": 0.0, "w": 0.2, "h": 0.1778}, n2: {"x": 0.8875, "y": 0.8, "w": 0.1125, "h": 0.2}}
    assert a.rect == a.rects[n1] and a.status()["toestand"] == "toont"
    keer = len(ctrl.gezet)
    a.configure([{"naam": n1, "s": 20, "x": -50, "y": -50}, {"naam": n2, "s": 20, "x": 50, "y": -50}])
    assert len(ctrl.gezet) == keer + 1 and gehaald == [n1, n2]      # één keer opnieuw neergezet, niets opnieuw opgehaald
    assert (ctrl.gezet[-1][0].height(), ctrl.gezet[-1][2]) == (216, 0)
    a.configure([{"naam": n2, "s": 20, "x": 50, "y": -50}])         # de eerste weg: de andere blijft staan
    assert ctrl.gezet[-1][1:] == (1704, 0) and set(a.rects) == {n2} and a.rect == a.rects[n2]
    a.configure([])
    assert ctrl.gezet[-1] is None and a.rects == {}


def test_de_laatste_van_de_lijst_ligt_bovenop(app, tmp_path: Path) -> None:
    rood = plaatje()                                                # rechterhelft rood
    img = QImage(300, 300, QImage.Format.Format_ARGB32)
    img.fill(QColor(0, 0, 255))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    blauw = bytes(buf.data())
    n1, n2 = naam_voor(rood), naam_voor(blauw)
    for volgorde, kleur in (([n1, n2], QColor(0, 0, 255)), ([n2, n1], QColor(255, 0, 0))):
        a, ctrl, _ = laag(tmp_path, {n1: rood, n2: blauw})
        a.set_actief(True, 1920, 1080)
        a.configure([{"naam": n, "s": 50} for n in volgorde])       # allebei in het midden, over elkaar
        vel, x, y = ctrl.gezet[-1]
        assert vel.pixelColor(1000 - x, 540 - y) == kleur


def test_een_afbeelding_die_niet_lukt_houdt_de_andere_niet_tegen(app, tmp_path: Path) -> None:
    goed = plaatje()
    weg, naam, rommel = "3f2a9c0d1b7e4a55.png", naam_voor(goed), "0123456789abcdef.gif"
    bestanden = {naam: goed, rommel: b"geen afbeelding"}
    a, ctrl, gehaald = laag(tmp_path, bestanden)
    a.set_actief(True, 1920, 1080)
    a.configure([{"naam": weg}, {"naam": rommel}, {"naam": naam, "s": 25}])
    st = a.status_per_naam()
    assert [st[n]["toestand"] for n in (weg, rommel, naam)] == ["fout", "fout", "toont"]
    assert "staat niet meer op het paneel" in st[weg]["fout"] and "kan deze afbeelding niet lezen" in st[rommel]["fout"]
    assert set(a.rects) == {naam} and a.rect is None and a._later.isActive()
    assert gehaald == [weg, rommel, naam]
    a.configure([{"naam": weg}, {"naam": naam, "s": 30}])           # een klik ertussen haalt de mislukte niet eerder op
    assert gehaald == [weg, rommel, naam]
    a._opnieuw()
    assert gehaald[-1] == weg and len(gehaald) == 4
    a.sluit()


def test_van_het_scherm_gehaald_tijdens_het_ophalen(app, tmp_path: Path) -> None:
    een, twee = plaatje(), plaatje(300, 300)
    n1, n2 = naam_voor(een), naam_voor(twee)
    a, ctrl, gehaald = laag(tmp_path, {n1: een, n2: twee})
    a.set_actief(True, 1920, 1080)
    a._haalt = n1                                                   # bezig met de eerste ...
    a.configure([{"naam": n1}])
    a.configure([{"naam": n2}])                                     # ... en intussen wil het paneel een andere
    assert gehaald == []
    a._op_uitkomst(n1, "geen verbinding met het paneel")
    assert gehaald == [n2] and set(a.rects) == {n2} and a.status() == {"toestand": "toont", "fout": ""}
