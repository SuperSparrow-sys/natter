"""Öffnen und Speichern: ein Weg, und Fehler als Meldung (M11, 5).

Der Projekt-Explorer sah sich die Endung an und öffnete eine `.pfm` im
Designer, ein `.pdiag` im Diagramm-Editor, ein Bild in der Vorschau.
„Datei → Öffnen …“ tat das nicht: dort landete dieselbe `.pfm` als roher
JSON-Text im Quelltexteditor, das Diagramm ebenso – und ein PNG brachte
Natter mit einem `UnicodeDecodeError` ganz zum Absturz, weil niemand
damit rechnete, dass jemand ein Bild „öffnet“.

Zwei Wege zur selben Sache, die sich verschieden verhalten, sind
schlimmer als einer. Beide gehen jetzt durch `HauptFenster.oeffnen()`.

Dazu das, was beim Durchgehen derselben Frage noch auffiel: ein Projekt,
dessen `.natter`-Datei fehlt oder beschädigt ist, flog als
`FileNotFoundError` bzw. `JSONDecodeError` aus einem Qt-Signal heraus –
und ein gescheitertes Speichern ebenso. Das ist der schlimmste Fall
von allen: der Text steht noch im Fenster, die Datei auf der Platte ist
die alte, und in der gebauten Exe ohne Konsole sah man gar nichts.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from PySide6.QtCore import QSettings

from ide.shell.hauptfenster import HauptFenster


@pytest.fixture
def einstellungen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> QSettings:
    datei = QSettings(str(tmp_path / "ide.ini"), QSettings.Format.IniFormat)
    import pcl.pruefungsmodus as modul

    monkeypatch.setattr(modul, "einstellungen", lambda: datei)
    return datei


@pytest.fixture
def fenster(einstellungen: QSettings, qtbot) -> HauptFenster:
    fenster = HauptFenster()
    qtbot.addWidget(fenster)
    return fenster


def _formular_anlegen(ordner: Path) -> Path:
    ordner.mkdir(parents=True, exist_ok=True)
    pfm = ordner / "u_haupt.pfm"
    pfm.write_text(
        json.dumps(
            {
                "format": "pfm/1",
                "class": "Form1",
                "type": "Form",
                "properties": {},
                "children": [
                    {"name": "b_ein", "type": "Button", "properties": {"left": 8, "top": 8}}
                ],
            }
        ),
        encoding="utf-8",
    )
    return pfm


def test_oeffnen_zeigt_ein_formular_im_designer(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Über „Datei → Öffnen …“ stand hier vorher das rohe JSON."""
    pfm = _formular_anlegen(tmp_path / "p")

    fenster.oeffnen(pfm)

    assert fenster.editor_tabs.tabText(0) == "u_haupt (Designer)"
    assert fenster._aktueller_canvas is not None


def test_oeffnen_zeigt_ein_bild_in_der_vorschau(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Ein PNG im Quelltexteditor war nicht nur unsinnig, sondern ein
    Absturz: `read_text` scheitert an den Binärdaten."""
    from PySide6.QtGui import QImage

    bild = tmp_path / "logo.png"
    QImage(4, 4, QImage.Format.Format_RGB32).save(str(bild), "PNG")

    fenster.oeffnen(bild)

    assert fenster.editor_tabs.count() == 1
    assert fenster.editor_tabs.tabText(0) == "logo.png"


def test_der_dialog_und_der_explorer_gehen_denselben_weg(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Der eigentliche Punkt: „Datei → Öffnen …“ ruft dieselbe Stelle
    wie ein Doppelklick im Projekt-Explorer."""
    from PySide6.QtWidgets import QFileDialog

    pfm = _formular_anlegen(tmp_path / "p")
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", lambda *_a, **_k: (str(pfm), "")
    )

    fenster._datei_oeffnen_dialog()

    assert fenster.editor_tabs.tabText(0) == "u_haupt (Designer)"


def test_eine_nicht_lesbare_datei_meldet_sich_statt_abzustuerzen(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Eine alte, nicht in UTF-8 gespeicherte Pascal-Datei oder eine
    `.exe` – vorher flog der `UnicodeDecodeError` bis nach oben durch."""
    import gc

    from PySide6.QtWidgets import QApplication

    from ide.shell.quelltexteditor import QuelltextEditor

    datei = tmp_path / "alt.pas"
    datei.write_bytes(b"program Gru\xdf;\n")  # ISO-8859-1, kein UTF-8

    def editoren() -> int:
        gc.collect()
        return sum(isinstance(w, QuelltextEditor) for w in QApplication.allWidgets())

    vorher = editoren()
    ergebnis = fenster.datei_oeffnen(datei)

    assert ergebnis is None
    assert fenster.editor_tabs.count() == 0
    # Punkt 552: kein verworfener Editor bleibt zurück.
    assert editoren() == vorher
    meldung = fenster.statusBar().currentMessage()
    assert "alt.pas" in meldung
    assert "UTF-8" in meldung


def test_eine_gewoehnliche_unit_geht_weiter_in_den_editor(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    datei = tmp_path / "u_hilfe.py"
    datei.write_text("x = 1\n", encoding="utf-8")

    fenster.oeffnen(datei)

    assert fenster.editor_tabs.tabText(0) == "u_hilfe.py"


def test_eine_projektdatei_oeffnet_das_projekt(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Punkt 213: eine `.natter` über „Datei → Öffnen …“ erschien als
    JSON-Text im Editor, ein Projekt war danach nicht offen."""
    import shutil

    quelle = Path(__file__).resolve().parent.parent / "beispielprojekte" / "01_Begruessung"
    ordner = tmp_path / "01_Begruessung"
    shutil.copytree(quelle, ordner)

    fenster.oeffnen(ordner / "01_Begruessung.natter")

    assert fenster.projekt is not None
    assert fenster.projekt.ordner.resolve() == ordner.resolve()
    reiter = [
        fenster.editor_tabs.tabText(i) for i in range(fenster.editor_tabs.count())
    ]
    assert "01_Begruessung.natter" not in reiter


def test_ein_beschaedigtes_formular_meldet_sich_statt_abzustuerzen(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Eine von Hand verbogene oder abgeschnittene `.pfm` flog vorher
    als `JSONDecodeError` bis nach oben durch – in der gebauten Exe
    hieße das: Natter ist weg."""
    kaputt = tmp_path / "u_kaputt.pfm"
    kaputt.write_text('{"format": "pfm/1", "class": "Form1",', encoding="utf-8")

    fenster.oeffnen(kaputt)

    assert fenster.editor_tabs.count() == 0
    meldung = fenster.statusBar().currentMessage()
    assert "u_kaputt.pfm" in meldung
    assert "beschädigt" in meldung


def test_ein_formular_mit_falschem_inhalt_meldet_sich_auch(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Gueltiges JSON, aber nicht das, was eine `.pfm` sein muss – das
    fängt das Schema ab."""
    kaputt = tmp_path / "u_falsch.pfm"
    kaputt.write_text('{"format": "pfm/1", "children": "keine Liste"}', encoding="utf-8")

    fenster.oeffnen(kaputt)

    assert fenster.editor_tabs.count() == 0
    assert "beschädigt" in fenster.statusBar().currentMessage()


def test_ein_beschaedigtes_diagramm_meldet_sich_ebenfalls(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    kaputt = tmp_path / "ablauf.pdiag"
    kaputt.write_text("{kein json", encoding="utf-8")

    fenster.oeffnen(kaputt)

    assert "beschädigt" in fenster.statusBar().currentMessage()


def test_ein_diagramm_mit_riesiger_lage_meldet_sich_als_beschaedigt(
    hauptfenster, tmp_path: Path
) -> None:
    """Qt nimmt für die Fläche und das Bild nur 32-Bit-Zahlen. Eine
    Form mit `w` = 2**31 endete beim Öffnen in `OverflowError`
    (Punkt 682)."""
    quelle = (
        Path(__file__).resolve().parent.parent / "beispielprojekte"
        / "06_Kontoverwaltung" / "diagramme" / "konto_klassen.pdiag"
    )
    for feld, wert in [("h", 1e308), ("w", 2**31), ("x", 2**31), ("y", -2**31 - 1)]:
        daten = json.loads(quelle.read_text(encoding="utf-8"))
        daten["shapes"][0][feld] = wert
        datei = tmp_path / f"probe_{feld}.pdiag"
        datei.write_text(json.dumps(daten), encoding="utf-8")
        hauptfenster.statusBar().clearMessage()
        hauptfenster.oeffnen(datei)
        meldung = hauptfenster.statusBar().currentMessage()
        assert "beschädigt" in meldung, feld


# -- Projekte ------------------------------------------------------------


def _meldungen_abfangen(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Die Warnung als Text statt als Fenster, auf das niemand klickt."""
    from PySide6.QtWidgets import QMessageBox

    gezeigt: list[str] = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda _eltern, _titel, text, *_rest: gezeigt.append(text),
    )
    return gezeigt


def test_ein_beschaedigtes_projekt_meldet_sich_statt_abzustuerzen(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Eine `.natter`-Datei, die jemand in einem Editor offen hatte – der
    `JSONDecodeError` flog vorher aus einem Qt-Signal heraus."""
    gezeigt = _meldungen_abfangen(monkeypatch)
    kaputt = tmp_path / "kaputt.natter"
    kaputt.write_text('{"format": "natter-project/1",', encoding="utf-8")

    assert fenster.projekt_oeffnen_gemeldet(kaputt) is None
    assert fenster.projekt is None
    assert "beschädigt" in gezeigt[0]


def test_ein_verschwundenes_projekt_nennt_den_wahrscheinlichen_grund(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Der häufigste Fall im Unterricht: der Stick steckt nicht mehr."""
    gezeigt = _meldungen_abfangen(monkeypatch)

    assert fenster.projekt_oeffnen_gemeldet(tmp_path / "weg.natter") is None
    assert "USB-Stick" in gezeigt[0]


def test_ein_gutes_projekt_geht_weiterhin_auf(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    ordner = tmp_path / "p"
    ordner.mkdir()
    (ordner / "main.py").write_text("x = 1" + chr(10), encoding="utf-8")
    (ordner / "gut.natter").write_text(
        json.dumps(
            {
                "format": "natter-project/1",
                "name": "Gut",
                "type": "console",
                "main": "main.py",
            }
        ),
        encoding="utf-8",
    )

    projekt = fenster.projekt_oeffnen_gemeldet(ordner / "gut.natter")

    assert projekt is not None
    assert projekt.name == "Gut"


# -- Speichern -----------------------------------------------------------


def test_ein_gescheitertes_speichern_meldet_sich_und_behaelt_den_text(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Der schlimmste Fall von allen: der Text steht im Fenster, die
    Datei auf der Platte ist die alte – und vorher flog nur ein
    Traceback, in der gebauten Exe also gar nichts."""
    # Aus dem Editor kommt die Meldung mit „Speichern unter …“
    # (Punkt 675); hier ohne es zu wählen.
    gezeigt: list[str] = []
    monkeypatch.setattr(
        HauptFenster, "_speichern_unter_anbieten",
        lambda self, text: gezeigt.append(text) and False,
    )
    datei = tmp_path / "u_arbeit.py"
    datei.write_text("alt" + chr(10), encoding="utf-8")
    editor = fenster.datei_oeffnen(datei)
    # Wie von Hand getippt: `setPlainText` gilt Qt als Laden und setzt
    # die Änderungsmarke gerade zurück.
    editor.selectAll()
    editor.insertPlainText("neu" + chr(10))

    def _verweigern(*_a, **_k):
        raise OSError("Der Datenträger ist schreibgeschützt")

    monkeypatch.setattr("ide.shell.hauptfenster.atomar_schreiben", _verweigern)

    fenster._aktuelle_datei_speichern()

    assert gezeigt, "Es kam keine Meldung."
    assert "u_arbeit.py" in gezeigt[0]
    assert "schreibgeschützt" in gezeigt[0]
    # Der Tab bleibt als geändert markiert - sonst glaubte man, es sei
    # gespeichert.
    assert editor.document().isModified() is True
    assert editor.toPlainText() == "neu" + chr(10)


def test_ein_gelungenes_speichern_raeumt_die_aenderungsmarke_weg(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    datei = tmp_path / "u_arbeit.py"
    datei.write_text("alt" + chr(10), encoding="utf-8")
    editor = fenster.datei_oeffnen(datei)
    editor.selectAll()
    editor.insertPlainText("neu" + chr(10))

    fenster._aktuelle_datei_speichern()

    assert datei.read_text(encoding="utf-8") == "neu" + chr(10)
    assert editor.document().isModified() is False


def test_auch_der_testprotokoll_export_meldet_sich(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Alles, was Natter auf Wunsch auf die Platte schreibt, geht durch
    dieselbe Stelle – sonst hätte jede ihre eigene (oder gar keine)
    Behandlung."""
    from PySide6.QtWidgets import QFileDialog

    from ide.testrunner.ausfuehrung import Testergebnis

    gezeigt = _meldungen_abfangen(monkeypatch)
    fenster._letzte_testergebnisse = [
        Testergebnis(id="t.T.test_eins", status="bestanden", dauer=0.1, nachricht="")
    ]
    ziel = tmp_path / "protokoll.html"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *_a, **_k: (str(ziel), "")
    )
    monkeypatch.setattr(
        "ide.shell.hauptfenster.atomar_schreiben",
        lambda *_a, **_k: (_ for _ in ()).throw(OSError("voll")),
    )

    fenster._testergebnisse_exportieren_aktion()

    assert gezeigt, "Es kam keine Meldung."
    assert "protokoll.html" in gezeigt[0]
    assert "voll" in gezeigt[0]


def test_der_hinweis_nennt_die_haeufigen_gruende(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gezeigt = _meldungen_abfangen(monkeypatch)
    monkeypatch.setattr(
        "ide.shell.hauptfenster.atomar_schreiben",
        lambda *_a, **_k: (_ for _ in ()).throw(OSError("nein")),
    )

    geklappt = fenster.datei_schreiben_gemeldet(tmp_path / "x.txt", "inhalt")

    assert geklappt is False
    assert "USB-Stick" in gezeigt[0]
    assert "schreibgeschützt" in gezeigt[0]


@pytest.mark.parametrize(
    ("fehlernummer", "erwartet"),
    [(2, "gibt es nicht mehr"), (28, "kein Platz mehr frei")],
    ids=["stick_gezogen", "datentraeger_voll"],
)
def test_stick_weg_oder_voll_meldet_deutsch_mit_speichern_unter(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    fehlernummer: int, erwartet: str,
) -> None:
    """Punkt 675: ein deutscher Satz ohne Fehlernummer und ohne den
    Namen der Zwischendatei, dazu „Speichern unter …“, im Editor wie
    im Designer."""
    import os

    from ide.designer.canvas import DesignerCanvas

    gewarnt = _meldungen_abfangen(monkeypatch)
    angeboten: list[str] = []
    monkeypatch.setattr(
        HauptFenster, "_speichern_unter_anbieten",
        lambda self, text: angeboten.append(text) and False,
    )
    designer: list[str] = []
    monkeypatch.setattr(
        DesignerCanvas, "_meldung_zeigen",
        lambda self, text: designer.append(text),
    )
    datei = tmp_path / "u_arbeit.py"
    datei.write_text("alt\n", encoding="utf-8")
    editor = fenster.datei_oeffnen(datei)
    editor.insertPlainText("neu\n")
    formular = fenster.designer_oeffnen(_formular_anlegen(tmp_path / "f"))
    canvas = fenster._widget_zu_canvas[formular._qwidget]

    def _scheitern(_fd: int) -> None:
        raise OSError(fehlernummer, os.strerror(fehlernummer))

    monkeypatch.setattr(os, "fsync", _scheitern)
    assert not fenster._editor_speichern(editor)
    assert not canvas.speichern()

    assert angeboten, f"Kein „Speichern unter …“, nur: {gewarnt}"
    for text in (angeboten[-1], designer[-1]):
        assert erwartet in text
        assert "Errno" not in text and ".tmp" not in text


@pytest.mark.parametrize(
    ("fehlernummer", "erwartet"),
    [(2, "gibt es nicht mehr"), (28, "kein Platz mehr frei")],
    ids=["stick_gezogen", "datentraeger_voll"],
)
def test_unit_aus_dem_designer_und_diagramm_melden_deutsch(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    fehlernummer: int, erwartet: str,
) -> None:
    """Punkt 706: das Schreiben der Unit durch den Designer meldete
    weiter „[Errno 2] No such file or directory“ samt Zwischendatei,
    das Diagrammfenster den englischen Text des Systems."""
    import os

    from ide.designer.canvas import DesignerCanvas
    from ide.diagramm.fenster import speicherfehler_text

    designer: list[str] = []
    monkeypatch.setattr(
        DesignerCanvas, "_meldung_zeigen",
        lambda self, text: designer.append(text),
    )
    formular = fenster.designer_oeffnen(_formular_anlegen(tmp_path / "f"))
    canvas = fenster._widget_zu_canvas[formular._qwidget]

    def _scheitern(_fd: int) -> None:
        raise OSError(fehlernummer, os.strerror(fehlernummer))

    monkeypatch.setattr(os, "fsync", _scheitern)
    assert not canvas._unit_schreiben("x = 1\n", "Die Methode fehlt.")
    fehler = OSError(fehlernummer, os.strerror(fehlernummer), str(tmp_path / "a.pdiag"))

    for text in (designer[-1], speicherfehler_text(tmp_path / "a.pdiag", fehler)):
        assert erwartet in text
        assert "Errno" not in text and ".tmp" not in text
        assert os.strerror(fehlernummer) not in text


# -- Rückgängig ---------------------------------------------------------


def test_das_menue_macht_auch_im_designer_rueckgaengig(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Der Designer hörte auf Strg+Z, solange die Zeichenfläche den
    Fokus hatte – der Menüeintrag daneben tat in einem Designer-Tab
    gar nichts, weil er einen Texteditor suchte und keinen fand."""
    fenster.oeffnen(_formular_anlegen(tmp_path / "p"))
    canvas = fenster._aktueller_canvas
    knopf = canvas.formular.b_ein
    vorher = knopf.left
    canvas.verschieben(16, 0, knopf)
    assert knopf.left == vorher + 16

    fenster._bearbeiten_rueckgaengig()

    assert knopf.left == vorher


def test_das_menue_wiederholt_auch_im_designer(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    fenster.oeffnen(_formular_anlegen(tmp_path / "p"))
    canvas = fenster._aktueller_canvas
    knopf = canvas.formular.b_ein
    vorher = knopf.left
    canvas.verschieben(16, 0, knopf)
    fenster._bearbeiten_rueckgaengig()
    assert knopf.left == vorher  # sonst prüft das Wiederholen unten nichts

    fenster._bearbeiten_wiederholen()

    assert knopf.left == vorher + 16


def test_im_editor_bleibt_rueckgaengig_beim_text(
    fenster: HauptFenster, tmp_path: Path
) -> None:
    """Der Fall, der vorher schon ging, muss weiter gehen."""
    datei = tmp_path / "u_hilfe.py"
    datei.write_text("alt" + chr(10), encoding="utf-8")
    editor = fenster.datei_oeffnen(datei)
    editor.selectAll()
    editor.insertPlainText("neu" + chr(10))

    fenster._bearbeiten_rueckgaengig()

    assert "alt" in editor.toPlainText()


def test_uebergrosse_dateien_melden_sich_als_beschaedigt(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Punkt 548: Tief verschachtelte Klammern, eine Zahl mit mehr als
    4300 Ziffern und 300 ineinander liegende Panels flogen als
    `RecursionError` bzw. `ValueError` heraus, statt sich als beschädigt
    zu melden."""
    import json

    gezeigt = _meldungen_abfangen(monkeypatch)
    inhalte = {
        "tief": "[" * 100_000 + "]" * 100_000,
        "zahl": '{"format": "pfm/1", "class": "F", "x": ' + "1" * 5000 + "}",
    }
    panel: dict = {"name": "p0", "type": "Panel", "properties": {}}
    oben = panel
    for i in range(1, 300):
        kind = {"name": f"p{i}", "type": "Panel", "properties": {}}
        oben["children"] = [kind]
        oben = kind
    panels = {
        "format": "pfm/1", "class": "Form1", "type": "Form", "properties": {},
        "children": [panel],
    }

    for name, inhalt in inhalte.items():
        for endung in ("pfm", "pdiag"):
            datei = tmp_path / f"u_{name}.{endung}"
            datei.write_text(inhalt, encoding="utf-8")
            fenster.oeffnen(datei)
            assert "beschädigt" in fenster.statusBar().currentMessage(), datei.name
        projekt = tmp_path / f"{name}.natter"
        projekt.write_text(inhalt, encoding="utf-8")
        assert fenster.projekt_oeffnen_gemeldet(projekt) is None
        assert "beschädigt" in gezeigt[-1]

    tief = tmp_path / "u_panels.pfm"
    tief.write_text(json.dumps(panels), encoding="utf-8")
    fenster.oeffnen(tief)
    assert "beschädigt" in fenster.statusBar().currentMessage()
    assert fenster.editor_tabs.count() == 0


def test_designer_meldet_eine_unlesbare_unit_deutsch(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Punkt 710: konnte der Designer die Unit vor dem Anlegen einer
    Methode nicht lesen, stand „[Errno 2] No such file or directory“
    samt Pfad in Python-Schreibweise in der Meldung."""
    import shutil

    from ide.designer.canvas import DesignerCanvas

    meldungen: list[str] = []
    monkeypatch.setattr(
        DesignerCanvas, "_meldung_zeigen", lambda self, text: meldungen.append(text)
    )
    formular = fenster.designer_oeffnen(_formular_anlegen(tmp_path / "f"))
    canvas = fenster._widget_zu_canvas[formular._qwidget]

    canvas.unit_pfad.unlink(missing_ok=True)
    assert canvas._unit_lesen_oder_melden("Die Methode fehlt.") is None
    shutil.rmtree(canvas.unit_pfad.parent)
    assert canvas._unit_lesen_oder_melden("Die Methode fehlt.") is None

    assert "Die Datei gibt es nicht mehr." in meldungen[0]
    assert "USB-Stick" in meldungen[1]
    for text in meldungen:
        assert "Errno" not in text and "No such file" not in text


def test_designer_meldet_eine_gesperrte_unit_deutsch(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Punkt 715: eine von einem anderen Programm gesperrte Unit meldete
    „Permission denied“."""
    from ide.designer import canvas as canvas_modul
    from ide.designer.canvas import DesignerCanvas

    meldungen: list[str] = []
    monkeypatch.setattr(
        DesignerCanvas, "_meldung_zeigen", lambda self, text: meldungen.append(text)
    )
    formular = fenster.designer_oeffnen(_formular_anlegen(tmp_path / "f"))
    canvas = fenster._widget_zu_canvas[formular._qwidget]

    def gesperrt(_pfad):  # noqa: ANN001, ANN202
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(canvas_modul, "unit_lesen", gesperrt)
    assert canvas._unit_lesen_oder_melden("Die Methode fehlt.") is None

    assert "anderes Programm" in meldungen[0]
    assert "Permission" not in meldungen[0]


def test_umbenennen_bei_gesperrter_unit_meldet_deutsch(
    fenster: HauptFenster, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Punkt 719: `komponente_umbenennen` las die Unit zur Probe und ließ
    einen `PermissionError` bis in die allgemeine Fehlermeldung von
    Natter durch. Und vor dem Systemtext stand ein Leerzeichen mit
    Zeilenumbruch."""
    from ide.designer import canvas as canvas_modul
    from ide.designer.canvas import DesignerCanvas
    from ide.project.neu import projekt_erzeugen

    monkeypatch.setattr(DesignerCanvas, "_meldung_zeigen", lambda self, text: None)
    ordner = tmp_path / "f"
    projekt_erzeugen("gui", ordner, "F")
    pfm = ordner / "u_main.pfm"
    daten = json.loads(pfm.read_text(encoding="utf-8"))
    daten.setdefault("children", []).append({
        "type": "Button", "name": "b_ok",
        "properties": {"left": 10, "top": 10, "width": 80, "height": 25, "caption": "OK"},
    })
    pfm.write_text(json.dumps(daten), encoding="utf-8")
    formular = fenster.designer_oeffnen(pfm)
    canvas = fenster._widget_zu_canvas[formular._qwidget]
    knopf = canvas.formular.b_ok
    # Mit Ereignismethode: nur dann liest das Umbenennen die Unit.
    canvas.ereignis_handler_erzeugen(knopf, "on_click")

    def gesperrt(_pfad):  # noqa: ANN001, ANN202
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(canvas_modul, "unit_lesen", gesperrt)
    with pytest.raises(ValueError, match="anderes Programm") as fehler:
        canvas.komponente_umbenennen(knopf, "b_weiter")
    assert "Permission" not in str(fehler.value)
    assert canvas.name_von(knopf) == "b_ok"

    text = canvas_modul._schreibfehler_text(OSError(5, "Input/output error"), canvas.unit_pfad)
    assert text.startswith("Beim Zugriff auf den Datenträger")


@pytest.mark.parametrize(
    ("nummer", "englisch", "erwartet"),
    [
        (5, "Input/output error", "Beim Zugriff auf den Datenträger"),
        (22, "Invalid argument", "Windows hat den Zugriff abgelehnt"),
        (24, "Too many open files", "zu viele Dateien"),
        (13, "Permission denied", "Der Zugriff wurde verweigert"),
        (1, "Operation not permitted", "Der Zugriff auf die Datei ist gescheitert."),
    ],
)
def test_systemfehler_text_ersetzt_den_englischen_text(
    nummer: int, englisch: str, erwartet: str
) -> None:
    """Punkt 722: Fehler aus `open()` und `read()` tragen unter Windows
    den englischen Text der C-Bibliothek."""
    from ide.atomar import systemfehler_text

    text = systemfehler_text(OSError(nummer, englisch))
    assert erwartet in text
    assert englisch not in text


def test_systemfehler_text_behaelt_den_deutschen_text_von_windows() -> None:
    from ide.atomar import systemfehler_text

    fehler = OSError(22, "Unerwarteter Netzwerkfehler.", None, 59)
    assert systemfehler_text(fehler) == "Unerwarteter Netzwerkfehler."
