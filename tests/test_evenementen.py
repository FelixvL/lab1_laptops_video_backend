"""Evenementen van LAB-1: de lijst, de voorpagina en de pagina's lezen, kiezen wat er komt, en rustig afwisselen."""
from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import time
from datetime import date, datetime
from pathlib import Path

import pytest
from PyQt6.QtCore import QBuffer, QIODevice
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from cineplayer import evenementen as ev
from cineplayer import tekstlaag as tl
from cineplayer.config import evenementen_van, parse_overlay
from cineplayer.evenementen import Evenement, Kaart

NU = datetime(2026, 12, 16, 17, 0)          # een woensdag

LIJST = """SAMEN IN DE STAD

do 17 dec 2026
vr 18 dec 2026


Spelavond - Let's play!

do 17 dec 2026
do 24 dec 2026
do 31 dec 2026


Quiz

zo 10 jan 2027
"""


def slide(index: str, href: str, src: str, naam: str) -> str:
    return (f'<div data-index="{index}003" data-id="1" class="slideitem lazyload" href="{href}" data-src="{src}">'
            f'<div class="vaste_overlay"><div>x</div></div><div class="overlay"><div class="txt"><span>{naam}<br/>'
            f'<span style="font-size:13px">x</span></span></div></div></div>')


VOOR = (slide("20261217", "/event/spelavond/", "https://www.lab-1.nl/wp-content/uploads/spel-420x594.png", "Spelavond &#8211; Let&#8217;s play!")
        + slide("20261216", "/event/taalcafe/", "https://elders.example/poster.png", "Taalcafé")
        + slide("20261216", "/film/gewone-film/", "https://www.lab-1.nl/f.jpg", "Gewone film")
        + slide("20270110", "/event/quiz/", "https://www.lab-1.nl/quiz.jpg", "Quiz"))

PAGINA = """<html><head><meta property="og:description" content="Kom op zondag spelen!" /></head><body>
<script>var x = "<p>Dit is geen tekst van de pagina, echt niet.</p>";</script>
<div class="wpb_text_column a"><div><h1>Spelavond - Let&#8217;s play!</h1>
17 Dec, 24 Dec, 31 Dec
</div></div>
<div class="wpb_text_column b"><div><p>&#11088; Kijk wie er meedoen als je meedoet &#11088;</p><h3>Wat gaan we doen vanavond</h3>
<p>Speel mee met <strong>oude en nieuwe</strong> spellen in LAB-1.Neem gerust je eigen spel mee!</p><p>Kom ook op zondag spelen met ons allemaal!</p></div></div>
<div class="meta"><label>Regie:</label><span>LAB-1</span></div><div class="meta"><label>Zaal open:</label><span>18:45</span></div>
<div class="meta"><label>Aanvang show:</label><span>19.00</span></div><div class="meta"><label>Einde show:</label><span>23:00</span></div></body></html>"""


def png(kleur: str = "#2060a0") -> bytes:
    img = QImage(210, 297, QImage.Format.Format_RGB32)
    img.fill(QColor(kleur))
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


class Site:
    def __init__(self, **anders) -> None:
        self.gevraagd: list[str] = []
        self.bladen: dict[str, bytes] = {ev.LIJST_URL: LIJST.encode(), ev.SITE + "/": VOOR.encode(),
                                         ev.SITE + "/event/spelavond/": PAGINA.encode(), ev.SITE + "/event/taalcafe/": b"<html></html>",
                                         ev.SITE + "/wp-content/uploads/spel.png": png()}

    def __call__(self, url: str) -> bytes:
        self.gevraagd.append(url)
        if url not in self.bladen:
            raise OSError("404")
        return self.bladen[url]


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


# ── lezen ───────────────────────────────────────────────────────────────
def test_de_lijst_met_data() -> None:
    d = ev.lees_lijst(LIJST)
    assert list(d) == ["SAMEN IN DE STAD", "Spelavond - Let's play!", "Quiz"]
    assert d["Quiz"] == [date(2027, 1, 10)] and len(d["Spelavond - Let's play!"]) == 3
    assert ev.lees_lijst("vr  1 jan 2027") == {} and ev.lees_lijst("") == {} and ev.lees_lijst("Naam\nvr 31 feb 2027") == {}


def test_de_voorpagina_koppelt_de_naam_aan_de_pagina_en_alleen_eigen_adressen_tellen() -> None:
    d = ev.lees_voorpagina(VOOR)
    naam, link, poster, eerst = d[ev.sleutel("Spelavond - Let's play!")]
    assert (naam, link) == ("Spelavond – Let’s play!", "https://www.lab-1.nl/event/spelavond/") and eerst == date(2026, 12, 17)
    assert poster.endswith("/uploads/spel-420x594.png")
    assert d[ev.sleutel("taalcafé")][2] == ""                   # een poster van een andere site telt niet
    assert ev.sleutel("Gewone film") not in d                   # een film is geen evenement


def test_de_pagina_geeft_tijden_en_een_korte_tekst() -> None:
    aanvang, einde, tekst = ev.lees_pagina(PAGINA, "Spelavond – Let’s play!", {3})
    assert (aanvang, einde) == ("19:00", "23:00")
    # geen titel, data, emoji of kopje; een zin over de verkeerde dag (zondag) valt weg
    assert tekst == "Speel mee met oude en nieuwe spellen in LAB-1. Neem gerust je eigen spel mee!"
    assert ev.lees_pagina("", "x") == ("", "", "")
    assert ev.lees_pagina('<meta property="og:description" content="Een avond vol muziek &amp; dans." />', "x")[2] == "Een avond vol muziek & dans."


def test_een_lange_zin_wordt_op_een_woord_afgebroken() -> None:
    t = ev.korte_tekst(["Dit is " + "heel " * 60 + "lang."], "x")
    assert len(t) <= ev.TEKST_MAX + 1 and t.endswith("heel…")


# ── wanneer en wat ──────────────────────────────────────────────────────
def test_de_datum_in_woorden() -> None:
    v = date(2026, 12, 16)
    w = lambda *d, a="": ev.wanneer_tekst([date(2026, 12, x) if x > 15 else date(2027, 1, x) for x in d], v, a)      # noqa: E731
    assert w(18, a="20:00") == "Vrijdag 18 december, 20:00"
    assert w(16) == "Vandaag" and w(17, 24, a="19:00") == "Morgen en donderdag 24 december, 19:00"
    assert w(20, 27) == "Zondag 20 en 27 december"
    assert w(24, 31, 7) == "Donderdag 24, 31 december en 7 januari"
    assert w(18, 27) == "Vrijdag 18 en zondag 27 december"
    assert ev.wanneer_tekst([date(2026, 12, 17 + i) for i in range(14)], v) == "Elke dag"


def test_kiezen_wat_er_in_de_komende_twee_weken_is() -> None:
    elke = Evenement("Elke dag iets", [date(2026, 12, 17 + i).isoformat() for i in range(14)])
    laat = Evenement("Dansen", ["2026-12-16"], aanvang="20:00", einde="02:00")
    vroeg = Evenement("Taalcafé", ["2026-12-16", "2026-12-30"], aanvang="20:00", einde="21:00")
    ver = Evenement("Later", ["2027-01-10"])
    rand = Evenement("Net nog", ["2026-12-30"])
    alle = [elke, ver, rand, vroeg, laat]
    assert [k.titel for k in ev.kies(alle, NU)] == ["Dansen", "Taalcafé", "Net nog", "Elke dag iets"]
    om22 = ev.kies(alle, NU.replace(hour=22))                   # het taalcafé is klaar, het dansen loopt door tot 02:00
    assert [(k.titel, k.wanneer) for k in om22][:3] == [("Dansen", "Vandaag, 20:00"), ("Taalcafé", "Woensdag 30 december, 20:00"), ("Net nog", "Woensdag 30 december")]
    assert ev.kies([], NU) == [] and ev.kies([ver], NU) == []


# ── ophalen en bewaren ──────────────────────────────────────────────────
def test_ophalen_met_de_dag_van_vandaag_erbij(app, tmp_path: Path) -> None:
    site = Site()
    uit, fout = ev.haal_evenementen(NU, cache=tmp_path / "c.json", map_=tmp_path / "p", haal=site)
    assert fout == ""
    per = {e.titel: e for e in uit}
    spel = per["Spelavond - Let's play!"]
    assert spel.aanvang == "19:00" and spel.tekst.startswith("Speel mee") and (tmp_path / "p" / spel.poster).is_file()
    assert site.gevraagd.count(ev.SITE + "/wp-content/uploads/spel.png") == 1      # de grote poster, niet de kleine
    assert per["Taalcafé"].data == ["2026-12-16"]               # staat niet in list3 (dat laat vandaag weg), wel op de voorpagina
    assert ev.SITE + "/event/quiz/" not in site.gevraagd        # te ver weg: die pagina hoeft nog niet
    assert ev.lees_cache(tmp_path / "c.json")[0] == uit
    ev.haal_evenementen(NU, cache=tmp_path / "c.json", map_=tmp_path / "p", haal=site)
    assert site.gevraagd.count(ev.SITE + "/wp-content/uploads/spel.png") == 1      # de poster staat er al


def test_bij_een_storing_geldt_wat_er_bewaard_was(app, tmp_path: Path) -> None:
    c, p = tmp_path / "c.json", tmp_path / "p"
    uit, _ = ev.haal_evenementen(NU, cache=c, map_=p, haal=Site())
    leeg = Site()
    leeg.bladen = {}
    weer, fout = ev.haal_evenementen(NU, cache=c, map_=p, haal=leeg)
    assert "niet op te halen" in fout and {e.titel for e in weer} == {e.titel for e in uit}
    half = Site()                                               # wel de lijst, niet de voorpagina en de pagina's
    half.bladen = {ev.LIJST_URL: LIJST.encode()}
    weer, fout = ev.haal_evenementen(NU, cache=c, map_=p, haal=half)
    spel = next(e for e in weer if e.titel.startswith("Spel"))
    assert fout == "" and spel.aanvang == "19:00" and spel.poster and "Taalcafé" in {e.titel for e in weer}
    assert ev.haal_evenementen(NU, cache=tmp_path / "nieuw.json", map_=p, haal=leeg)[0] == []
    c.write_text("kapot", encoding="utf-8")
    assert ev.lees_cache(c) == ([], 0.0)


# ── de opdracht ─────────────────────────────────────────────────────────
def test_de_instelling_uit_de_opdracht() -> None:
    std = {"aan": False, "vorm": "poster", "s": 100, "x": -50, "y": 50}
    assert evenementen_van(None) == std == parse_overlay({})["evenementen"]
    assert evenementen_van({"aan": True, "s": 999, "x": "a", "y": -80}) == {
        "aan": True, "vorm": "poster", "s": 200, "x": -50, "y": -50}
    assert evenementen_van({"vorm": "stom"})["vorm"] == "stom"
    assert evenementen_van({"vorm": "iets"})["vorm"] == evenementen_van({"vorm": ["stom"]})["vorm"] == "poster"
    assert evenementen_van({"aan": 1})["aan"] is False


# ── op het scherm ───────────────────────────────────────────────────────
class FakeCtrl:
    def __init__(self) -> None:
        self.laag = None
        self.gezet = 0

    def set_overlay(self, image) -> None:
        self.laag = image
        self.gezet += 1


@pytest.fixture
def scherm(app, tmp_path: Path, monkeypatch):
    """Een tekstlaag met drie evenementen die al bewaard zijn, een eigen klok en geen netwerk."""
    monkeypatch.setattr(ev, "CACHE_FILE", tmp_path / "c.json")
    monkeypatch.setattr(ev, "MAP", tmp_path / "p")
    monkeypatch.setattr(ev, "lees_cache", lambda cache=tmp_path / "c.json": (alle, time.time()))
    vandaag = date.today()
    (tmp_path / "p").mkdir()
    (tmp_path / "p" / "a.png").write_bytes(png())
    alle = [Evenement(n, [vandaag.isoformat()], poster=p, aanvang=a, tekst="Een gezellige avond voor iedereen.")
            for n, p, a in (("Een", "a.png", "18:00"), ("Twee", "", "19:00"), ("Drie", "weg.png", "20:00"))]
    monkeypatch.setattr(tl._FeedWorker, "start", lambda self: None)
    ctrl = FakeCtrl()
    t = tl.Tekstlaag(ctrl, "http://x.invalid", None)
    klok = {"nu": 1000.0}
    t._klok = lambda: klok["nu"]

    def na(s: float) -> None:
        klok["nu"] += s
        t._cyclus_tick()
    yield t, ctrl, na, alle
    t.stop()


def nu_op(t) -> str:
    return t.status()["evenementen_staat"]["nu"]


def test_bij_aan_wisselen_ze_rustig_af(scherm) -> None:
    t, ctrl, na, _ = scherm
    t.configure({"aan": True, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    assert nu_op(t) == "Een" and not t.status()["zichtbaar"]            # begint schoon en faadt in
    na(tl.EV_PAUZE_S + 2)
    assert t.status()["zichtbaar"] and t._dekking == 1.0
    n = ctrl.gezet
    na(10)
    assert ctrl.gezet == n and nu_op(t) == "Een"                        # staat stil
    na(tl.EV_TOON_S - 10 + 0.5)                                         # halverwege het uitfaden
    assert 0 < t._dekking < 1 and nu_op(t) == "Een"
    na(1.5)
    assert nu_op(t) == "Twee" and not t.status()["zichtbaar"]           # gewisseld terwijl er niets in beeld was
    for verwacht in ("Drie", "Een"):
        na(tl.EV_PAUZE_S + tl.EV_TOON_S + 3)
        assert nu_op(t) == verwacht
    st = t.status()
    assert st["fase"] == "" and set(st["rects"]) == {"evenement"} and st["klaar"]
    assert [x["titel"] for x in st["evenementen_staat"]["lijst"]] == ["Een", "Twee", "Drie"]
    assert st["evenementen_staat"]["lijst"][0]["wanneer"] == "Vandaag, 18:00"


def test_bij_af_en_toe_komt_er_elke_keer_een_ander(scherm) -> None:
    t, _, na, _ = scherm
    t.configure({"aan": True, "af_en_toe": True, "ritme": {"tekst": 10, "schoon": 40}, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    na(30)
    assert nu_op(t) == "Een" and not t.status()["zichtbaar"]
    na(15)
    assert t.status()["zichtbaar"] and t.status()["fase"] == "zichtbaar"
    na(10)
    assert nu_op(t) == "Twee" and not t.status()["zichtbaar"]


def test_een_evenement_blijft_gewoon_staan_en_geen_geeft_een_schone_film(scherm) -> None:
    t, ctrl, na, alle = scherm
    del alle[1:]
    t.configure({"aan": True, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    assert t.status()["zichtbaar"] and not t._cyclus_timer.isActive()
    n = ctrl.gezet
    na(500)
    assert ctrl.gezet == n and nu_op(t) == "Een"
    t._op_evenementen([Evenement("Voorbij", ["2020-01-01"])], "")
    st = t.status()
    assert ctrl.laag is None and not st["zichtbaar"] and st["evenementen_staat"]["toestand"] == "leeg"


def test_terug_naar_het_programma_en_een_eigen_tekst_gaat_voor(scherm) -> None:
    from cineplayer.programma import Dag, Film
    t, ctrl, na, _ = scherm
    t.dagen = [Dag("vandaag", [Film("23:59", "Testfilm", "Cinema 1")])]
    t.configure({"aan": True, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    na(5)
    t.configure({"aan": True, "evenementen": {"aan": True}, "eigen_tekst": "Welkom"})
    assert set(t.status()["rects"]) == {"eigen"} and "evenementen_staat" not in t.status() and t._dekking == 1.0
    t.configure({"aan": True, "evenementen": {"aan": False}})
    assert "lijst" in t.status()["rects"] and not t._cyclus_timer.isActive() and not t._ev_timer.isActive()
    t.configure({"aan": False, "evenementen": {"aan": True}})
    assert ctrl.laag is None and not t._ev_timer.isActive()


def test_verplaatsen_tekent_hetzelfde_evenement_op_een_andere_plek(scherm) -> None:
    t, _, na, _ = scherm
    t.configure({"aan": True, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    na(30)
    was, vak = nu_op(t), t.status()["rects"]["evenement"]
    t.configure({"aan": True, "evenementen": {"aan": True, "s": 60, "x": 50, "y": -50}})
    nu = t.status()["rects"]["evenement"]
    assert nu_op(t) == was and nu["x"] > vak["x"] and nu["y"] < vak["y"] and nu["w"] < vak["w"]
    assert nu["x"] + nu["w"] <= 1 and nu["y"] >= 0


def test_tekenen_met_en_zonder_poster_en_met_een_lange_titel(app) -> None:
    from cineplayer.overlay import render_evenement
    poster = QImage.fromData(png())
    for kaart, beeld in ((Kaart("Een heel lange titel van een evenement in de stad Eindhoven " * 3, "Vandaag, 20:00", "Tekst. " * 30, ""), poster),
                         (Kaart("Kort", "Elke dag", "", ""), None)):
        for w, h in ((1920, 1080), (1080, 1920), (320, 180)):
            uit = render_evenement(kaart, beeld, w, h, evenementen_van({"s": 200}))
            r = uit.rects["evenement"]
            assert (uit.image.width(), uit.image.height()) == (w, h)
            assert r["x"] >= 0 and r["y"] >= 0 and r["x"] + r["w"] <= 1.0001 and r["y"] + r["h"] <= 1.0001


def test_als_stomme_film_om_en_om_een_kaart_en_een_stuk_film(scherm) -> None:
    t, ctrl, na, alle = scherm
    t.configure({"aan": True, "evenementen": {"aan": True, "vorm": "stom"}})
    t.set_actief(True, 640, 360)
    assert nu_op(t) == "Een" and not t.status()["zichtbaar"]            # eerst een stuk film
    na(tl.STOM_FILM_S - 1)
    assert ctrl.laag is None
    na(1.5)                                                             # een derde van het faden: alleen nog zwart ...
    assert ctrl.laag.pixelColor(320, 180) == ctrl.laag.pixelColor(5, 5) and 0 < ctrl.laag.pixelColor(5, 5).alpha() < 255
    na(1.5)                                                             # ... en dan staat de kaart er, helemaal dicht
    assert t._dekking == 1.0 and ctrl.laag.pixelColor(5, 5).alpha() == 255
    gezien = set()
    for _ in range(60):                                                 # het beeld leeft
        na(0.05)
        gezien.add(id(ctrl.laag))
    assert len(gezien) > 3 and all(any(id(b) == g for b in t._beelden) for g in gezien)
    st = t.status()
    assert st["rects"] == {"evenement": {"x": 0.0, "y": 0.0, "w": 1.0, "h": 1.0}} and st["evenementen"]["vorm"] == "stom"
    na(tl.STOM_KAART_S)
    assert nu_op(t) == "Twee" and ctrl.laag is None
    # ook met één evenement hoort er film tussen
    del alle[1:]
    t._op_evenementen(list(alle), "")
    assert t.cyclisch and t._cyclus_timer.isActive()


def test_van_poster_naar_stomme_film_en_terug(scherm) -> None:
    t, ctrl, na, _ = scherm
    t.configure({"aan": True, "evenementen": {"aan": True}})
    t.set_actief(True, 640, 360)
    na(10)
    was = nu_op(t)
    t.configure({"aan": True, "evenementen": {"aan": True, "vorm": "stom"}})
    assert nu_op(t) == was and t._dekking == 1.0 and len(t._beelden) > 1 and ctrl.laag.pixelColor(5, 5).alpha() == 255
    t.configure({"aan": True, "evenementen": {"aan": True, "vorm": "poster"}})
    assert nu_op(t) == was and t._beelden == [] and ctrl.laag.pixelColor(635, 5).alpha() == 0
    t.configure({"aan": True, "evenementen": {"aan": True, "vorm": "stom"}, "eigen_tekst": "Hallo"})
    assert not t.stom and t._beelden == [] and not t.cyclisch            # een eigen tekst gaat voor
    t.configure({"aan": True, "evenementen": {"aan": True, "vorm": "stom"}})
    t.configure({"aan": False})
    assert ctrl.laag is None and t._beelden == []


def test_de_kaart_van_de_stomme_film_tekenen(app) -> None:
    from cineplayer import stomme_film as sf
    assert sf.familie() == "Della Respira"                              # het lettertype zit in fonts/
    for kaart in (Kaart("Een heel lange titel met “tekens” die ’t lettertype … niet kent " * 3, "Vandaag, 20:00", "Tekst", "a.png"),
                  Kaart("Kort", "Elke dag", "", ""), Kaart("X" * 80, "Zaterdag 19 december " * 8, "", "")):
        for w, h in ((1920, 1080), (1080, 1920), (320, 180), (1, 1)):
            uit = sf.render_stom(kaart, w, h)
            assert len(uit.beelden) == sf.BEELDEN and uit.image is uit.beelden[0]
            assert all((b.width(), b.height()) == (w, h) for b in uit.beelden)
            assert uit.image.pixelColor(w // 2, h - 1).alpha() == 255
    b = sf.render_stom(Kaart("Kort", "Elke dag", "", ""), 320, 180).image
    assert sf.via_zwart(b, 1.0) is b and sf.via_zwart(b, 0.0).pixelColor(9, 9).alpha() == 0
    assert sf.via_zwart(b, 0.5).pixelColor(160, 70).getRgb() == (0, 0, 0, 255)


def test_een_verzette_klok_of_een_oude_lijst_haalt_opnieuw_op(scherm, monkeypatch) -> None:
    t, _, _, alle = scherm
    gehaald: list[int] = []
    monkeypatch.setattr(t, "haal_evenementen", lambda: gehaald.append(1))
    for van, hoort in ((time.time(), 0), (time.time() - ev.VERS_S - 1, 1), (9e12, 2)):
        monkeypatch.setattr(ev, "lees_cache", lambda cache=None, van=van: (alle, van))
        t._ev_begin()
        assert len(gehaald) == hoort
