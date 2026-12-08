import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from cineplayer.config import State, load_config, parse_overlay
from cineplayer.remote import RemoteError, post_status


def test_load_config_resolves_relative_videos_dir(tmp_path: Path) -> None:
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"server_url": "http://x/api.php", "api_key": "k", "videos_dir": "films",
                             "poll_seconds": 0.2}), encoding="utf-8")
    cfg = load_config(f)
    assert cfg.videos_dir == tmp_path / "films"
    assert cfg.remote_enabled
    assert cfg.poll_seconds == 1.0          # ondergrens


def test_load_config_defaults_without_file(tmp_path: Path) -> None:
    cfg = load_config(tmp_path / "geen.json")
    assert not cfg.remote_enabled
    assert cfg.videos_dir == tmp_path / "videos"


def test_state_roundtrip(tmp_path: Path) -> None:
    p = tmp_path / "state.json"
    st = State(video="a/b.mp4", seq=7, rescan=2, overlay={"aan": True, "modus": "avond", "geschiedenis": 45},
               positions={"a/b.mp4": 123.4, "c.mp4": 0.0}, seek_n=3)
    assert st.save(p)
    back = State.load(p)
    assert (back.video, back.seq, back.rescan, back.seek_n) == ("a/b.mp4", 7, 2, 3)
    assert back.positions == {"a/b.mp4": 123.4}       # 0 wordt niet bewaard
    assert (back.overlay["aan"], back.overlay["modus"], back.overlay["geschiedenis"]) == (True, "avond", 45)
    assert back.overlay["uitlijning"]["titel"] == {"x": 0, "y": 3, "s": 60}     # standaard aangevuld
    assert State.load(tmp_path / "ontbreekt.json").seq == -1


def test_overlay_stand_af_en_toe_en_oude_panelen() -> None:
    assert parse_overlay(None)["af_en_toe"] is False
    assert parse_overlay({"aan": True, "af_en_toe": True})["af_en_toe"] is True
    assert parse_overlay({"aan": True})["af_en_toe"] is False        # paneel van vóór 'af en toe': gewoon aan
    assert parse_overlay({"aan": True, "af_en_toe": "ja"})["af_en_toe"] is True
    back = State(overlay={"aan": True, "af_en_toe": True}).overlay   # en het blijft bewaard in state.json
    assert back["af_en_toe"] is True


def test_seconden_van_af_en_toe() -> None:
    assert parse_overlay(None)["ritme"] == {"tekst": 30, "schoon": 30}                     # standaard 30 en 30
    assert parse_overlay({"ritme": {"tekst": 20, "schoon": 90}})["ritme"] == {"tekst": 20, "schoon": 90}
    assert parse_overlay({"ritme": {"tekst": 1, "schoon": 99999}})["ritme"] == {"tekst": 3, "schoon": 3600}
    assert parse_overlay({"ritme": {"tekst": "onzin"}})["ritme"] == {"tekst": 30, "schoon": 30}
    assert parse_overlay({"ritme": {"tekst": 12.6}})["ritme"]["tekst"] == 13


def test_eigen_tekst() -> None:
    assert parse_overlay(None)["eigen_tekst"] == ""                                       # paneel zonder dit veld: programma
    assert parse_overlay({"eigen_tekst": "Vanavond\r\nbesloten  feest"})["eigen_tekst"] == "Vanavond\nbesloten feest"
    assert parse_overlay({"eigen_tekst": "\n\n  Hallo  \n\n"})["eigen_tekst"] == "Hallo"   # lege regels aan de randen weg
    assert parse_overlay({"eigen_tekst": "a\n\nb"})["eigen_tekst"] == "a\n\nb"               # een lege regel ertussen mag
    assert parse_overlay({"eigen_tekst": 42})["eigen_tekst"] == ""
    assert len(parse_overlay({"eigen_tekst": "x" * 999})["eigen_tekst"]) == 300          # vangnet; het paneel weigert langer
    assert State(overlay={"aan": True, "eigen_tekst": "Hoi"}).overlay["eigen_tekst"] == "Hoi"   # bewaard in state.json


def test_eigen_opmaak() -> None:
    standaard = {"s": 100, "x": 0, "y": 0, "lijn": "midden", "kleur": "#ffffff", "letter": "dik", "regels": []}
    assert parse_overlay(None)["eigen_opmaak"] == standaard                      # paneel zonder dit veld: zoals het was
    assert parse_overlay({"eigen_opmaak": "onzin"})["eigen_opmaak"] == standaard
    o = parse_overlay({"eigen_opmaak": {"s": 70, "x": -50, "y": 37.5, "lijn": "links", "kleur": "#F0B454", "letter": "dun",
                                        "regels": [{"s": 150}, {"kleur": "#ff0000", "letter": "gewoon"}, {}]}})["eigen_opmaak"]
    assert o == {"s": 70, "x": -50, "y": 37.5, "lijn": "links", "kleur": "#f0b454", "letter": "dun",
                 "regels": [{"s": 150, "kleur": None, "letter": None}, {"s": 100, "kleur": "#ff0000", "letter": "gewoon"}]}
    # ongeldig = standaard, te groot of te klein = de grens; nooit een fout (het paneel weigert het al)
    o = parse_overlay({"eigen_opmaak": {"s": 9999, "x": -999, "y": "veel", "lijn": "schuin", "kleur": "rood", "letter": "krullen",
                                        "regels": [{"s": 1, "kleur": "#12", "letter": 7}] + [{"s": 50}] * 20}})["eigen_opmaak"]
    assert (o["s"], o["x"], o["y"], o["lijn"], o["kleur"], o["letter"]) == (400, -50, 0, "midden", "#ffffff", "dik")
    assert o["regels"][0] == {"s": 30, "kleur": None, "letter": None} and len(o["regels"]) == 8
    assert State(overlay={"eigen_opmaak": {"s": 60}}).overlay["eigen_opmaak"]["s"] == 60       # bewaard in state.json


class _Handler(BaseHTTPRequestHandler):
    received: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n) or b"{}")
        self.received.append({"path": self.path, "key": self.headers.get("X-Api-Key"), "body": body})
        if self.headers.get("X-Api-Key") != "geheim":
            out, code = {"ok": False, "error": "Ongeldige API-sleutel"}, 401
        else:
            out, code = {"ok": True, "command": {"seq": 3, "mode": "video", "video": "x.mp4"}}, 200
        data = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a) -> None:
        pass


@pytest.fixture
def server():
    srv = HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/api.php"
    srv.shutdown()


def test_post_status_returns_command(server: str) -> None:
    _Handler.received.clear()
    cmd = post_status(server, "geheim", {"mode": "video", "videos": ["x.mp4"]}, timeout=3)
    assert cmd == {"seq": 3, "mode": "video", "video": "x.mp4"}
    assert _Handler.received[0]["path"] == "/api.php?action=poll"
    assert _Handler.received[0]["body"]["videos"] == ["x.mp4"]


def test_post_status_bad_key_raises(server: str) -> None:
    with pytest.raises(RemoteError, match="401"):
        post_status(server, "fout", {}, timeout=3)


def test_post_status_unreachable_raises() -> None:
    with pytest.raises(RemoteError):
        post_status("http://127.0.0.1:9/api.php", "k", {}, timeout=1)
