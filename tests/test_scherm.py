import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")      # geen echt scherm nodig

from pathlib import Path

import pytest
from PyQt6.QtWidgets import QApplication

from cineplayer import scherm
from cineplayer.config import load_config


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_scherm_uit_settings_json(tmp_path: Path) -> None:
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"scherm": 2}), encoding="utf-8")
    assert load_config(f).scherm == "2"
    f.write_text(json.dumps({"scherm": " DISPLAY2 "}), encoding="utf-8")
    assert load_config(f).scherm == "DISPLAY2"
    f.write_text(json.dumps({}), encoding="utf-8")
    assert load_config(f).scherm == ""                      # automatisch


def test_keuze_op_nummer_en_terugval(app) -> None:
    schermen = app.screens()
    eerste, uitleg = scherm.kies_scherm("1")
    assert eerste is schermen[0] and uitleg.startswith("Scherm 1")
    # een scherm dat er niet is: geen fout, gewoon automatisch (hier: het hoofdscherm)
    s, _ = scherm.kies_scherm(str(len(schermen) + 5))
    assert s is app.primaryScreen()
    s, _ = scherm.kies_scherm("bestaat-niet")
    assert s is app.primaryScreen()
    s, _ = scherm.kies_scherm("")
    assert s is app.primaryScreen()


def test_keuzes_voor_het_instellingenvenster(app) -> None:
    k = scherm.keuzes()
    assert k[0][1] == "" and k[0][0].startswith("Automatisch")
    assert [w for _, w in k[1:]] == [str(i + 1) for i in range(len(app.screens()))]
