import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen scherm nodig om te tekenen

import pytest
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication

from cineplayer.overlay import met_dekking, render, render_tekst
from cineplayer.programma import Dag, Film, stel_lijst_samen


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def alfa(img: QImage) -> bytes:
    """Het alfakanaal van een ARGB32-beeld, één byte per pixel."""
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    return bytes(ptr)[3::4]


def test_zonder_lijst_is_de_laag_helemaal_doorzichtig(app) -> None:
    assert max(alfa(render(None, 64, 36).image)) == 0


def test_de_film_blijft_schoon_buiten_de_letters(app) -> None:
    lijst = stel_lijst_samen([Dag("vandaag", [Film("10:00", "Testfilm", "Cinema 1")])], nu="09:30")
    img = render(lijst, 640, 360).image
    a = alfa(img)
    assert a[0] == 0                                  # linksboven: niets getekend, dus geen donkere laag
    assert max(a) == 255                              # de letters zelf zijn er wel
    assert a.count(0) > 0.6 * len(a)                  # het grootste deel van het beeld blijft onaangeroerd


def test_een_donkere_laag_kan_nog_wel_als_je_erom_vraagt(app) -> None:
    assert min(alfa(render(None, 8, 8, dim=0.5).image)) == 128


def test_met_dekking_maakt_de_laag_doorzichtiger(app) -> None:
    wit = QImage(16, 16, QImage.Format.Format_ARGB32_Premultiplied)
    wit.fill(QColor(255, 255, 255, 255))
    assert met_dekking(wit, 1.0) is wit               # helemaal in beeld: ongewijzigd, geen kopie
    helft = alfa(met_dekking(wit, 0.5))
    assert 126 <= min(helft) <= max(helft) <= 129
    assert max(alfa(met_dekking(wit, 0.0))) == 0
    assert max(alfa(wit)) == 255                      # het origineel blijft zoals het was


def test_eigen_tekst_staat_in_het_midden_en_laat_de_film_schoon(app) -> None:
    uit = render_tekst("Vanavond besloten feest", 640, 360)
    a = alfa(uit.image)
    assert max(a) == 255                              # de letters zijn er
    assert a[0] == 0 and a.count(0) > 0.6 * len(a)    # geen donkere laag
    rijen = [y for y in range(360) if max(a[y * 640:(y + 1) * 640]) == 255]
    midden = (min(rijen) + max(rijen)) / 2
    assert abs(midden - 180) < 20                      # verticaal in het midden
    kolommen = [x for x in range(640) if any(a[y * 640 + x] == 255 for y in rijen)]
    assert abs((min(kolommen) + max(kolommen)) / 2 - 320) < 20     # horizontaal in het midden
    # één vak, om de tekst op het paneel aan te tikken (Uitlijnen); de vakken van het programma zijn er niet
    assert set(uit.rects) == {"eigen"}
    r = uit.rects["eigen"]
    assert abs(r["x"] + r["w"] / 2 - 0.5) < 0.01 and abs(r["y"] + r["h"] / 2 - 0.5) < 0.01     # het blok staat in het midden


def test_een_lange_eigen_tekst_wordt_kleiner_en_past(app) -> None:
    tekst = "\n".join(["Een hele lange regel die nooit op een regel past bij deze maat"] * 8)
    a = alfa(render_tekst(tekst, 640, 360).image)
    # niets buiten het tekstvlak (6 % links en rechts, 5 % boven en onder), op de schaduw na
    links = max(a[y * 640 + x] for y in range(360) for x in range(0, 30))
    boven = max(a[:12 * 640])
    assert links < 255 and boven < 255


# ── opmaak van de eigen tekst: grootte, plek, kleur, per regel (8 december) ──

def vak(img: QImage) -> tuple[int, int, int, int]:
    """Het vak (links, boven, rechts, onder) van de letters zelf: pixels die helemaal dekkend zijn."""
    w, h, a = img.width(), img.height(), alfa(img)
    ys = [y for y in range(h) if max(a[y * w:(y + 1) * w]) == 255]
    xs = [x for x in range(w) if any(a[y * w + x] == 255 for y in ys)]
    return min(xs), min(ys), max(xs), max(ys)


def alleen_kleur(img: QImage, y0: int, y1: int, kleur: tuple[int, int, int]) -> bool:
    """Zijn alle volledig dekkende pixels tussen rij y0 en y1 van deze kleur? (Aan de rand van een letter, boven
    de schaduw, scheelt het een paar tinten.)"""
    gezien = {(c.red(), c.green(), c.blue()) for y in range(y0, y1 + 1) for x in range(img.width())
              if (c := img.pixelColor(x, y)).alpha() == 255}
    return bool(gezien) and all(max(abs(a - b) for a, b in zip(g, kleur)) <= 6 for g in gezien)


def test_zonder_opmaak_blijft_de_eigen_tekst_zoals_hij_was(app) -> None:
    kaal = render_tekst("Vanavond\nbesloten feest", 640, 360)
    standaard = render_tekst("Vanavond\nbesloten feest", 640, 360,
                             {"s": 100, "x": 0, "y": 0, "lijn": "midden", "kleur": "#ffffff", "letter": "dik", "regels": []})
    assert kaal.image == standaard.image and kaal.schaal == 1.0
    assert alleen_kleur(kaal.image, 0, 359, (255, 255, 255))         # wit


def test_eigen_tekst_grootte(app) -> None:
    gewoon, klein, groot = (vak(render_tekst("Hallo", 640, 360, {"s": s}).image) for s in (100, 50, 200))
    hoogte = lambda v: v[3] - v[1]                                    # noqa: E731
    assert hoogte(klein) < 0.6 * hoogte(gewoon) and hoogte(groot) > 1.7 * hoogte(gewoon)
    for v in (gewoon, klein, groot):                                  # en het blijft in het midden (hoofdletters staan
        assert abs((v[0] + v[2]) / 2 - 320) < 12                      # iets boven het midden van hun regel)
        assert abs((v[1] + v[3]) / 2 - 180) < 0.2 * hoogte(v) + 4


def test_eigen_tekst_plek_op_het_scherm(app) -> None:
    def plek(x: int, y: int, lijn: str = "midden") -> tuple[int, int, int, int]:
        return vak(render_tekst("Vanavond\nfeest", 640, 360, {"s": 60, "x": x, "y": y, "lijn": lijn}).image)
    links, boven, rechts, onder = plek(-50, -50, "links")
    assert links < 50 and boven < 40                                  # linksboven, tegen de rand van het tekstvlak
    assert links >= 0.06 * 640 - 1 and boven >= 0.05 * 360 - 1         # maar niet eroverheen
    links, boven, rechts, onder = plek(50, 50, "rechts")
    assert rechts > 590 and onder > 320 and rechts <= 640 - 0.06 * 640 + 1 and onder <= 360 - 0.05 * 360 + 1
    midden = plek(0, 0)
    assert plek(-20, 0)[0] < midden[0] < plek(20, 0)[0]               # een stapje naar links of naar rechts
    assert plek(0, -20)[1] < midden[1] < plek(0, 20)[1]               # en omhoog of omlaag


def test_eigen_tekst_regels_links_midden_of_rechts(app) -> None:
    def begin_korte_regel(lijn: str) -> int:
        img = render_tekst("Een hele lange regel\nKort", 640, 360, {"s": 50, "lijn": lijn}).image
        _, boven, _, onder = vak(img)
        a = alfa(img)
        return min(x for x in range(640) if any(a[y * 640 + x] == 255 for y in range((boven + onder) // 2 + 4, onder + 1)))
    assert begin_korte_regel("links") < begin_korte_regel("midden") < begin_korte_regel("rechts")


def test_eigen_tekst_kleur_en_per_regel_anders(app) -> None:
    goud = render_tekst("Hallo", 640, 360, {"kleur": "#f0b454"}).image
    assert alleen_kleur(goud, 0, 359, (240, 180, 84))
    img = render_tekst("Groot\nklein", 640, 360, {"s": 60, "regels": [{"s": 200}, {"s": 50, "kleur": "#f0b454"}]}).image
    _, boven, _, onder = vak(img)
    a = alfa(img)
    leeg = [y for y in range(boven, onder + 1) if max(a[y * 640:(y + 1) * 640]) < 255]     # de ruimte tussen de regels
    assert leeg
    eerste, tweede = (boven, leeg[0] - 1), (leeg[-1] + 1, onder)
    assert eerste[1] - eerste[0] > 3 * (tweede[1] - tweede[0])        # de eerste regel is veel groter
    assert alleen_kleur(img, *eerste, (255, 255, 255)) and alleen_kleur(img, *tweede, (240, 180, 84))


def test_eigen_tekst_dunne_en_gewone_letter(app) -> None:
    def dekking(letter: str) -> int:
        return sum(1 for v in alfa(render_tekst("HALLO", 640, 360, {"letter": letter}).image) if v == 255)
    assert dekking("dun") < 0.7 * dekking("dik")                      # Bebas Neue Light is echt dunner
    # 'gewoon' kent kleine letters: dezelfde tekst in kleine letters is dan lager, bij Bebas Neue niet
    hoogte = lambda t, l: (lambda v: v[3] - v[1])(vak(render_tekst(t, 640, 360, {"letter": l}).image))   # noqa: E731
    assert hoogte("xxxx", "gewoon") < 0.85 * hoogte("XXXX", "gewoon")
    assert hoogte("xxxx", "dik") == hoogte("XXXX", "dik")


def test_te_grote_eigen_tekst_wordt_kleiner_en_meldt_dat(app) -> None:
    uit = render_tekst("Dit is een hele lange regel die zo groot nooit past", 640, 360, {"s": 300, "x": 50, "y": 50})
    assert uit.schaal < 1.0
    r = uit.rects["eigen"]                             # het vak voor het paneel ligt binnen het beeld
    assert r["x"] >= 0.059 and r["y"] >= 0.049 and r["x"] + r["w"] <= 0.941 and r["y"] + r["h"] <= 0.951
    links, boven, rechts, onder = vak(uit.image)
    assert links >= 0.06 * 640 - 1 and rechts <= 640 - 0.06 * 640 + 1 and boven >= 0.05 * 360 - 1 and onder <= 360 - 0.05 * 360 + 1
