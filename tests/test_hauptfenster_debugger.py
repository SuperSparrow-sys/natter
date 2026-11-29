"""Tests für die Debugger-Verdrahtung in HauptFenster (F5, Abschnitt
7.8/8.1): Breakpoints aus offenen Editor-Tabs, DebugSitzung-Signale
füllen Variablen-/Aufrufstapel-Panel. Gegen echtes `debugpy`, kein Mock.
Siehe Arbeitspaket M4, Schritt 6.

Jeder Start eines echten Debuggers kostet ein bis zwei Sekunden. Bis
September 2026 startete hier fast jede Prüfung ihren eigenen Debugger
mit beinahe demselben Programm. Die Prüfungen am Haltepunkt laufen
deshalb jetzt gemeinsam in einem Durchgang durch ein Programm mit zwei
Haltepunkten; nur die unbehandelte Ausnahme braucht ein eigenes.
"""

from __future__ import annotations

import json
from pathlib import Path

from ide.shell.hauptfenster import HauptFenster
from tests.conftest import DEBUG_ZEITGRENZE


def _projekt_oeffnen(fenster: HauptFenster, ordner: Path, main_inhalt: str) -> Path:
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "main.py").write_text(main_inhalt, encoding="utf-8")
    daten = {"format": "natter-project/1", "name": "Test", "type": "console", "main": "main.py"}
    natter_pfad = ordner / "test.natter"
    natter_pfad.write_text(json.dumps(daten), encoding="utf-8")
    fenster.projekt_oeffnen(natter_pfad)
    return natter_pfad


def _zeile(quelltext: str, merkmal: str) -> int:
    """Nummer (ab 1) der ersten Zeile, die `merkmal` enthält."""
    return next(
        i + 1 for i, zeile in enumerate(quelltext.splitlines()) if merkmal in zeile
    )


def _variablen(fenster: HauptFenster) -> dict[str, str]:
    baum = fenster.variablen_baum
    return {
        baum.topLevelItem(i).text(0): baum.topLevelItem(i).text(1)
        for i in range(baum.topLevelItemCount())
    }


def test_f5_ohne_projekt_zeigt_hinweis(qtbot) -> None:  # noqa: ANN001
    fenster = HauptFenster()
    qtbot.addWidget(fenster)
    fenster._projekt_mit_debugger_starten_aktion()
    meldung = fenster.statusBar().currentMessage()
    assert meldung.startswith("Kein Projekt offen.")
    assert "Projekt → Projekt öffnen …" in meldung


def test_f5_mit_ruff_fund_startet_nicht(qtbot, tmp_path: Path) -> None:  # noqa: ANN001
    fenster = HauptFenster()
    qtbot.addWidget(fenster)
    _projekt_oeffnen(fenster, tmp_path, "def f():\n    return nicht_definiert\n")
    fenster._projekt_mit_debugger_starten_aktion()
    assert fenster.debug_sitzung is None
    assert fenster.meldungen_liste.count() >= 1


def test_als_tabelle_anzeigen_ohne_debugger_meldet_das(qtbot) -> None:  # noqa: ANN001
    fenster = HauptFenster()
    qtbot.addWidget(fenster)

    fenster.variable_als_tabelle_zeigen("irgendwas")

    meldung = fenster.statusBar().currentMessage()
    assert "nicht angehalten" in meldung
    assert "Haltepunkt" in meldung


PROGRAMM = (
    "from pathlib import Path\n"
    "\n"
    "\n"
    "def innen():\n"
    "    marker = 1  # zweiter Halt\n"
    "    return marker\n"
    "\n"
    "\n"
    "def verdoppeln(x):\n"
    "    return 2 * x\n"
    "\n"
    "\n"
    'schueler = [{"name": "Anna", "punkte": 12}, {"name": "Ben", "punkte": 9}]\n'
    "zahl = 42\n"
    "halt = 1  # erster Halt\n"
    "innen()  # Aufruf\n"
    'Path("marker.txt").write_text("fertig")\n'
)


def test_ein_durchgang_mit_zwei_haltepunkten(qtbot, tmp_path: Path) -> None:  # noqa: ANN001
    """Ein Lauf, in dem sich alles zeigt, was an einem Haltepunkt zu
    sehen sein soll.

    Am ersten Halt auf Modulebene: die Statuszeile meldet ihn, der
    Editor springt zur Zeile (bis dahin blieb der Cursor stehen, und
    nur eine unbehandelte Ausnahme sprang hin), das Panel „Variablen“
    kommt nach vorne (vorher blieb „Meldungen“ sichtbar) und zeigt die
    Werte ohne die englischen Gruppenzeilen „special variables“ und
    „function variables“ (Punkt 45). Die Sammelzeile „special
    variables“ geht nicht als Python-Ausdruck an den Debugger, und
    „Als Tabelle anzeigen“ öffnet ein Tabellenfenster.

    Am zweiten Halt in einer Funktion: ein Klick auf den äußeren
    Eintrag im Aufrufstapel springt zur aufrufenden Zeile. Danach
    läuft das Programm mit „Fortsetzen“ zu Ende."""
    fenster = HauptFenster()
    qtbot.addWidget(fenster)
    _projekt_oeffnen(fenster, tmp_path, PROGRAMM)
    editor = fenster.datei_oeffnen(fenster.projekt.haupt_datei)
    erster = _zeile(PROGRAMM, "erster Halt")
    zweiter = _zeile(PROGRAMM, "zweiter Halt")
    aufruf = _zeile(PROGRAMM, "# Aufruf")
    editor.breakpoint_umschalten(erster)
    editor.breakpoint_umschalten(zweiter)
    cursor = editor.textCursor()
    cursor.movePosition(cursor.MoveOperation.Start)
    editor.setTextCursor(cursor)

    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(
            lambda: fenster._aktueller_thread_id is not None, timeout=DEBUG_ZEITGRENZE
        )
        assert "Angehalten" in fenster.statusBar().currentMessage()
        qtbot.waitUntil(
            lambda: fenster.aufrufstapel_liste.count() > 0, timeout=DEBUG_ZEITGRENZE
        )
        assert fenster.editor_tabs.currentWidget() is editor
        assert editor.textCursor().blockNumber() == erster - 1

        qtbot.waitUntil(
            lambda: fenster.variablen_baum.topLevelItemCount() > 0,
            timeout=DEBUG_ZEITGRENZE,
        )
        assert fenster.panels.currentWidget() is fenster.variablen_baum
        werte = _variablen(fenster)
        assert werte.get("zahl") == "42"
        assert not [n for n in werte if n.endswith(" variables")], list(werte)

        meldungen_vorher = fenster.meldungen_liste.count()
        fenster.variable_als_tabelle_zeigen("special variables")
        assert "keine Variable" in fenster.statusBar().currentMessage()
        assert fenster.letzte_tabellen_ansicht is None
        assert fenster.meldungen_liste.count() == meldungen_vorher

        fenster.variable_als_tabelle_zeigen("schueler")
        qtbot.waitUntil(
            lambda: fenster.letzte_tabellen_ansicht is not None,
            timeout=DEBUG_ZEITGRENZE,
        )
        widget = fenster.letzte_tabellen_ansicht.tabelle_widget
        assert widget.columnCount() == 2
        assert widget.horizontalHeaderItem(0).text() == "name"
        assert widget.rowCount() == 2
        assert widget.item(1, 0).text() == "Ben"

        fenster._debugger_fortsetzen_aktion()
        qtbot.waitUntil(
            lambda: fenster._aktueller_thread_id is not None
            and fenster.aufrufstapel_liste.count() >= 2
            and "in innen" in fenster.aufrufstapel_liste.item(0).text(),
            timeout=DEBUG_ZEITGRENZE,
        )
        fenster._bei_aufrufstapel_klick(fenster.aufrufstapel_liste.item(1))
        assert editor.textCursor().blockNumber() == aufruf - 1

        fenster._debugger_fortsetzen_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        assert (tmp_path / "marker.txt").read_text(encoding="utf-8") == "fertig"
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()


def test_unbehandelte_ausnahme_zeigt_die_fehlerkatalog_meldung_und_springt_hin(
    qtbot, tmp_path: Path  # noqa: ANN001
) -> None:
    """Die Meldung aus dem Fehlerkatalog steht im Panel „Meldungen“,
    der Editor springt zur Fehlerzeile. Anders als bei einem
    Haltepunkt behält „Meldungen“ den Vorrang vor „Variablen“, denn
    dort steht die Erklärung (Abschnitt 8.3)."""
    fenster = HauptFenster()
    qtbot.addWidget(fenster)
    _projekt_oeffnen(fenster, tmp_path, "def f():\n    return 1 / 0\n\nf()\n")

    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(
            lambda: fenster.meldungen_liste.count() > 0, timeout=DEBUG_ZEITGRENZE
        )
        text = fenster.meldungen_liste.item(0).text()
        assert "ZeroDivisionError" in text
        assert "Zeile 2" in text

        editor = fenster.editor_tabs.currentWidget()
        assert editor.property("pfad") == str(fenster.projekt.haupt_datei)
        assert editor.textCursor().blockNumber() == 1  # Zeile 2, 0-indiziert
        assert fenster.panels.currentWidget() is fenster.meldungen_liste
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()


_FENSTER_UNIT = '''from PySide6.QtCore import QTimer

from u_main_design import Form1Design


class Form1(Form1Design):
    def form_create(self, sender):
        print("Zeile aus print")
        QTimer.singleShot(200, self.kaputt)

    def kaputt(self):
        teiler = 0
        print(1 / teiler)
'''


def test_programm_mit_fenster_zeigt_print_und_haelt_im_ereignis(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 686: `print()` eines Programms mit Fenster erschien mit F5
    nirgends. Punkt 688: ein Fehler in einer Methode, die Qt aufruft,
    ließ den Debugger nicht anhalten; debugpy sah ihn nie als
    unbehandelt. Ein Start für beide, weil jeder Start Sekunden
    kostet."""
    from ide.codegen.design import design_datei_erzeugen
    from ide.project.neu import projekt_erzeugen

    ordner = tmp_path / "Fenster"
    projekt_erzeugen("gui", ordner, "Fenster")
    pfm = json.loads((ordner / "u_main.pfm").read_text(encoding="utf-8"))
    pfm["events"] = {"on_create": "form_create"}
    (ordner / "u_main.pfm").write_text(json.dumps(pfm), encoding="utf-8")
    design_datei_erzeugen(ordner / "u_main.pfm", ordner / "u_main_design.py")
    (ordner / "u_main.py").write_text(_FENSTER_UNIT, encoding="utf-8")
    fenster = hauptfenster
    fenster.projekt_oeffnen(ordner / "Fenster.natter")
    fehlerzeile = _zeile(_FENSTER_UNIT, "1 / teiler")

    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(
            lambda: fenster.meldungen_liste.count() > 0, timeout=DEBUG_ZEITGRENZE
        )
        text = fenster.meldungen_liste.item(0).text()
        assert "ZeroDivisionError" in text
        assert f"Zeile {fehlerzeile}" in text
        editor = fenster.editor_tabs.currentWidget()
        assert editor.property("pfad") == str(ordner / "u_main.py")
        assert editor.textCursor().blockNumber() + 1 == fehlerzeile
        ausgabe = [
            fenster.ausgabe_liste.item(i).text()
            for i in range(fenster.ausgabe_liste.count())
        ]
        assert any(z.endswith("  Zeile aus print") for z in ausgabe), ausgabe
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()


def test_f5_bringt_auch_viele_zeilen_von_print_vollstaendig(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 707: über die Ereignisse von debugpy kamen von 20.000
    Zeilen nur rund 5.000 an, wenn das Programm gleich danach endete.
    Jetzt liest Natter das Rohr wie bei Strg+F5; dabei darf die
    englische Warnung von debugpy nicht im Panel stehen."""
    from ide.codegen.design import design_datei_erzeugen
    from ide.project.neu import projekt_erzeugen

    ordner = tmp_path / "Flut"
    projekt_erzeugen("gui", ordner, "Flut")
    pfm = json.loads((ordner / "u_main.pfm").read_text(encoding="utf-8"))
    pfm["events"] = {"on_create": "form_create"}
    (ordner / "u_main.pfm").write_text(json.dumps(pfm), encoding="utf-8")
    design_datei_erzeugen(ordner / "u_main.pfm", ordner / "u_main_design.py")
    (ordner / "u_main.py").write_text(
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        for i in range(20000):\n"
        "            print('Zeile', i)\n"
        "        QTimer.singleShot(100, self.close)\n",
        encoding="utf-8",
    )
    fenster = hauptfenster
    fenster.projekt_oeffnen(ordner / "Flut.natter")

    def ausgabe() -> list[str]:
        return [
            fenster.ausgabe_liste.item(i).text()
            for i in range(fenster.ausgabe_liste.count())
        ]

    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        qtbot.waitUntil(
            lambda: any(z.endswith("  Zeile 19999") for z in ausgabe()), timeout=10_000
        )
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    assert not any("Debugger warning" in z or "frozen" in z for z in ausgabe())


def _fenster_projekt(ordner: Path, unit: str) -> Path:
    from ide.codegen.design import design_datei_erzeugen
    from ide.project.neu import projekt_erzeugen

    projekt_erzeugen("gui", ordner, ordner.name)
    pfm = json.loads((ordner / "u_main.pfm").read_text(encoding="utf-8"))
    pfm["events"] = {"on_create": "form_create"}
    (ordner / "u_main.pfm").write_text(json.dumps(pfm), encoding="utf-8")
    design_datei_erzeugen(ordner / "u_main.pfm", ordner / "u_main_design.py")
    (ordner / "u_main.py").write_text(unit, encoding="utf-8")
    return ordner / f"{ordner.name}.natter"


def _ausgabe_ohne_zeit(fenster) -> list[str]:  # noqa: ANN001
    return [
        fenster.ausgabe_liste.item(i).text().split("  ", 1)[-1]
        for i in range(fenster.ausgabe_liste.count())
    ]


def test_strg_f5_zeigt_print_schon_waehrend_des_laufs(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 708: unter Strg+F5 puffert Python `stdout` blockweise ins
    Rohr; „Start“ stand erst am Programmende im Panel."""
    fenster = hauptfenster
    fenster.projekt_oeffnen(_fenster_projekt(
        tmp_path / "Lang",
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        print('Start')\n"
        "        QTimer.singleShot(6000, self.close)\n",
    ))
    try:
        fenster._projekt_starten_aktion()
        qtbot.waitUntil(lambda: "Start" in _ausgabe_ohne_zeit(fenster), timeout=4_000)
        assert fenster.laufender_prozess is not None
        assert fenster.laufender_prozess.poll() is None
    finally:
        fenster.kindprozesse_beenden()


def test_f5_leert_das_panel_und_nennt_start_und_ende(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 709: F5 ließ die Ausgabe des vorigen Laufs stehen und
    schrieb weder Start- noch Endzeile."""
    fenster = hauptfenster
    assert fenster.ausgabe_vor_start_leeren()
    fenster.projekt_oeffnen(_fenster_projekt(
        tmp_path / "Kurz",
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        print('Lauf')\n"
        "        QTimer.singleShot(100, self.close)\n",
    ))
    fenster._projekt_starten_aktion()
    qtbot.waitUntil(lambda: fenster.laufender_prozess is None, timeout=30_000)
    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        qtbot.waitUntil(
            lambda: any(z.startswith("Programm beendet") for z in _ausgabe_ohne_zeit(fenster)),
            timeout=5_000,
        )
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    zeilen = _ausgabe_ohne_zeit(fenster)
    assert zeilen[0] == "Kurz mit Debugger gestartet (main.py)"
    assert zeilen[1:-1] == ["Lauf"]
    assert zeilen[-1].startswith("Programm beendet (Code 0) nach ")


def test_f5_meldet_den_rueckgabewert_des_prozesses(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 713: bei `sys.exit(3)` schickt debugpy kein `exited`, und
    F5 meldete „Programm beendet (Code 0)“."""
    fenster = hauptfenster
    fenster.projekt_oeffnen(_fenster_projekt(
        tmp_path / "Ende",
        "import sys\n\n"
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        QTimer.singleShot(100, lambda: sys.exit(3))\n",
    ))
    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        qtbot.waitUntil(
            lambda: any(z.startswith("Programm beendet") for z in _ausgabe_ohne_zeit(fenster)),
            timeout=5_000,
        )
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    assert _ausgabe_ohne_zeit(fenster)[-1].startswith("Programm beendet (Code 3) nach ")
    assert "Rückgabewert 3" in fenster.statusBar().currentMessage()


def test_f5_stopp_schreibt_die_endzeile(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 714 a: nach „Start → Stopp“ blieb ein Lauf mit F5 im Panel
    offen; Strg+F5 schreibt eine Zeile zum Stopp."""
    fenster = hauptfenster
    fenster.projekt_oeffnen(_fenster_projekt(
        tmp_path / "Tick",
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        print('läuft')\n"
        "        QTimer.singleShot(30000, self.close)\n",
    ))
    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: "läuft" in _ausgabe_ohne_zeit(fenster), timeout=DEBUG_ZEITGRENZE)
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    assert _ausgabe_ohne_zeit(fenster)[-2:] == ["läuft", "Programm über „Start → Stopp“ beendet"]


def test_f5_meldet_das_wartende_konsolenfenster(
    hauptfenster, tmp_path: Path  # noqa: ANN001
) -> None:
    """Punkt 714 b: wartete das Fenster eines Konsolenprogramms unter F5
    auf die Eingabetaste, kam keine Zeile dazu. Nachgestellt mit der
    Endmarke, die die Hülle am Ende anlegt."""
    fenster = hauptfenster
    marke = tmp_path / "ende.marke"
    marke.write_text("", encoding="utf-8")
    fenster._endmarke = marke
    fenster.debug_sitzung = object()
    try:
        fenster._programmende_pruefen()
        fenster._programmende_pruefen()
    finally:
        fenster.debug_sitzung = None

    assert _ausgabe_ohne_zeit(fenster) == [
        "Programm beendet - das Konsolenfenster wartet auf die Eingabetaste. "
        "Ein neuer Start schließt es."
    ]


def test_offene_endzeile_von_f5_kommt_vor_dem_naechsten_lauf(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 714 c: wer gleich nach dem Ende eines Laufs mit F5 neu
    startete, verlor dessen Endzeile."""
    fenster = hauptfenster
    fenster._design_einstellungen.setValue("ausgabe/vor_start_leeren", False)
    fenster.projekt_oeffnen(_fenster_projekt(
        tmp_path / "Kurz",
        "from PySide6.QtCore import QTimer\n"
        "from u_main_design import Form1Design\n\n\n"
        "class Form1(Form1Design):\n"
        "    def form_create(self, sender):\n"
        "        QTimer.singleShot(100, self.close)\n",
    ))
    fenster._debug_ende = (None, 0)
    try:
        fenster._projekt_starten_aktion()
    finally:
        fenster.kindprozesse_beenden()
    zeilen = _ausgabe_ohne_zeit(fenster)
    assert zeilen[0] == "Programm beendet (Code 0)"
    assert zeilen[1] == "Kurz gestartet (main.py)"


_AUFRAEUMEN_UNIT = (
    "import atexit, sys, time\n\n"
    "from PySide6.QtCore import QTimer\n"
    "from u_main_design import Form1Design\n\n\n"
    "class Form1(Form1Design):\n"
    "    def form_create(self, sender):\n"
    "        atexit.register(time.sleep, 3)\n"
    "        QTimer.singleShot(100, lambda: sys.exit(3))\n"
)


def test_f5_wartet_auf_den_rueckgabewert_eines_aufraeumenden_programms(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 718: braucht das Programm nach dem Ende länger als 1 s
    (`atexit`), meldete F5 wieder „Code 0“."""
    fenster = hauptfenster
    fenster.projekt_oeffnen(_fenster_projekt(tmp_path / "Lang", _AUFRAEUMEN_UNIT))
    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        qtbot.waitUntil(
            lambda: any(z.startswith("Programm beendet") for z in _ausgabe_ohne_zeit(fenster)),
            timeout=15_000,
        )
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    assert _ausgabe_ohne_zeit(fenster)[-1].startswith("Programm beendet (Code 3) nach ")


def test_f5_stopp_erreicht_ein_noch_aufraeumendes_programm(
    qtbot, tmp_path: Path, hauptfenster  # noqa: ANN001
) -> None:
    """Punkt 716: ein Stopp kurz nach dem Ende der Sitzung schrieb zwei
    Endzeilen. Punkt 720: ein neuer Start ließ das noch aufräumende
    Programm unerreichbar weiterlaufen. Jetzt gilt es wie unter Strg+F5
    als laufend: der Start wartet, der Stopp beendet es und schreibt
    genau eine Zeile."""
    fenster = hauptfenster
    fenster.projekt_oeffnen(_fenster_projekt(tmp_path / "Lang", _AUFRAEUMEN_UNIT))
    try:
        fenster._projekt_mit_debugger_starten_aktion()
        qtbot.waitUntil(lambda: fenster.debug_sitzung is None, timeout=DEBUG_ZEITGRENZE)
        prozess = fenster.laufender_prozess
        assert prozess is not None and prozess.poll() is None
        fenster._projekt_mit_debugger_starten_aktion()
        assert fenster.debug_sitzung is None
        assert "läuft bereits" in fenster.statusBar().currentMessage()
        fenster._debugger_stoppen_aktion()
        qtbot.wait(1500)
    finally:
        if fenster.debug_sitzung is not None:
            fenster._debugger_stoppen_aktion()
    ende = [
        z for z in _ausgabe_ohne_zeit(fenster)
        if z.startswith(("Programm beendet", "Programm über"))
    ]
    assert ende == ["Programm über „Start → Stopp“ beendet"]
    assert prozess.poll() is not None


def test_debug_ende_einer_alten_sitzung_wird_verworfen(
    hauptfenster, qtbot  # noqa: ANN001
) -> None:
    """Punkt 716 b: kam das Ende einer gestoppten Sitzung nach einem
    neuen Start an, vergaß Natter die neue Sitzung."""
    from ide.debugger.debug_sitzung import DebugSitzung

    fenster = hauptfenster
    alt = DebugSitzung(fenster)
    neu = DebugSitzung(fenster)
    alt.beendet.connect(fenster._debugger_beendet)
    fenster.debug_sitzung = neu
    try:
        alt.beendet.emit(1)
        qtbot.wait(50)
        assert fenster.debug_sitzung is neu
        assert fenster._debug_ende is None
    finally:
        fenster.debug_sitzung = None


def test_beendet_traegt_rueckgabewerte_ueber_2_hoch_31(qtbot) -> None:  # noqa: ANN001
    """Punkt 717: `Signal(int)` lief bei 4294967295 (`sys.exit(-1)`
    unter Windows) über und meldete einen Fehler in Natter."""
    from ide.debugger.debug_sitzung import DebugSitzung

    sitzung = DebugSitzung()
    werte: list[object] = []
    sitzung.beendet.connect(werte.append)
    sitzung.beendet.emit(4294967295)
    sitzung.beendet.emit(None)
    assert werte == [4294967295, None]
