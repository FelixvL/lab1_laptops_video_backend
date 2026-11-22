"""
CinePlayer — op welk scherm de speler komt.

De instelling `scherm` (settings.json, het instellingenvenster of `--scherm`):
  ""        automatisch: het scherm waar het venster stond van waaruit de speler is gestart
            (meestal het cmd-venster; zo werkte het vroeger door cmd naar dat scherm te slepen).
            Lukt dat niet, dan het hoofdscherm.
  "1", "2"  een vast scherm, geteld zoals in het instellingenvenster.
  andere    een deel van de naam van het scherm (bv. "DISPLAY2" of het merk van de monitor).

Het startvenster wordt meteen bij het starten onthouden (`onthoud_start`), voordat de speler
zelf een venster opent: daarna is de speler zelf het voorste venster.
"""

from __future__ import annotations

import ctypes
import logging
import sys

from PyQt6.QtGui import QGuiApplication, QScreen

_log = logging.getLogger("cineplayer.scherm")

_start: tuple[str, tuple[int, int, int, int]] | None = None    # beeldscherm van het startvenster (naam, rechthoek)


def _monitor_van(hwnd: int) -> tuple[str, tuple[int, int, int, int]] | None:
    """Windows: naam en rechthoek (fysieke pixels) van het beeldscherm waar dit venster op staat."""
    from ctypes import wintypes

    class MONITORINFOEXW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD), ("szDevice", wintypes.WCHAR * 32)]

    user32 = ctypes.windll.user32
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.c_void_p]
    hmon = user32.MonitorFromWindow(wintypes.HWND(hwnd), 0)      # 0 = MONITOR_DEFAULTTONULL
    if not hmon:
        return None
    mi = MONITORINFOEXW()
    mi.cbSize = ctypes.sizeof(MONITORINFOEXW)
    if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
        return None
    r = mi.rcMonitor
    return mi.szDevice, (r.left, r.top, r.right, r.bottom)


def onthoud_start() -> None:
    """Onthoud op welk scherm het startvenster staat (het voorste venster, of anders het cmd-venster).
    Het voorste venster werkt ook met Windows Terminal, waar het cmd-venster zelf onzichtbaar is."""
    global _start
    if sys.platform != "win32":
        return
    try:
        from ctypes import wintypes
        ctypes.windll.user32.GetForegroundWindow.restype = wintypes.HWND
        ctypes.windll.kernel32.GetConsoleWindow.restype = wintypes.HWND
        for hwnd in (ctypes.windll.user32.GetForegroundWindow(), ctypes.windll.kernel32.GetConsoleWindow()):
            if hwnd:
                gevonden = _monitor_van(hwnd)
                if gevonden:
                    _start = gevonden
                    return
    except Exception as e:  # noqa: BLE001 — dan gewoon het hoofdscherm
        _log.warning("startscherm niet te bepalen: %s", e)


def _scherm_bij_start() -> QScreen | None:
    if _start is None:
        return None
    naam, (l, t, r, b) = _start
    schermen = QGuiApplication.screens()
    for s in schermen:
        if s.name() == naam:
            return s
    # Anders op plaats: Qt houdt de linkerbovenhoek van elk scherm in fysieke pixels, de maat in
    # schaalpunten (maat × schaal = fysiek).
    cx, cy = (l + r) // 2, (t + b) // 2
    for s in schermen:
        g, d = s.geometry(), s.devicePixelRatio()
        if g.x() <= cx < g.x() + g.width() * d and g.y() <= cy < g.y() + g.height() * d:
            return s
    return None


def beschrijf(s: QScreen, nummer: int) -> str:
    g = s.geometry()
    naam = s.model() or s.name() or "scherm"
    hoofd = " (hoofdscherm)" if s is QGuiApplication.primaryScreen() else ""
    return f"Scherm {nummer}: {naam}, {g.width()}×{g.height()}{hoofd}"


def keuzes() -> list[tuple[str, str]]:
    """Voor het instellingenvenster: (tekst, waarde) per keuze, eerst 'automatisch'."""
    out = [("Automatisch: het scherm waar het cmd-venster staat", "")]
    out += [(beschrijf(s, i + 1), str(i + 1)) for i, s in enumerate(QGuiApplication.screens())]
    return out


def kies_scherm(voorkeur: str) -> tuple[QScreen | None, str]:
    """Het scherm voor de speler, plus een korte uitleg voor het logboek."""
    schermen = QGuiApplication.screens()
    if not schermen:
        return None, "geen scherm gevonden"
    v = (voorkeur or "").strip()
    if v:
        if v.isdigit():
            i = int(v) - 1
            if 0 <= i < len(schermen):
                return schermen[i], beschrijf(schermen[i], i + 1)
        else:
            for i, s in enumerate(schermen):
                if v.casefold() in s.name().casefold() or (s.model() and v.casefold() in s.model().casefold()):
                    return s, beschrijf(s, i + 1)
        _log.warning("scherm '%s' niet gevonden (%d scherm(en) aangesloten); automatisch gekozen", v, len(schermen))
    s = _scherm_bij_start()
    if s is not None:
        return s, beschrijf(s, schermen.index(s) + 1) + ", waar het cmd-venster stond"
    s = QGuiApplication.primaryScreen() or schermen[0]
    return s, beschrijf(s, schermen.index(s) + 1)
