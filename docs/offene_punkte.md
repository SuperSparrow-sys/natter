# Offene Punkte

Fehler und Aufgaben, die noch zu erledigen sind. Was hier steht, wird
abgearbeitet; was erledigt ist, wandert mit Ursache und Änderung nach
[`erledigte_punkte.md`](erledigte_punkte.md). Dort bleibt auch die
ganze Vorgeschichte der früheren Punkte stehen, damit sich bei einem
ähnlichen Fehler nachlesen lässt, was schon geprüft wurde.

Die Nummern laufen durch und werden nicht neu vergeben. Der nächste
Punkt bekommt die **713**.

## Ein neuer Punkt

```markdown
## 713. Kurz, was nicht stimmt

**Gemeldet:** Datum, wo es auffiel (Fenster, Menü, Beispielprojekt),
Natter-Version.

**Beobachtet:** Was passiert ist und was stattdessen zu erwarten war.
Wörtlich übernommene Meldungen in Anführungszeichen.

**Ursache:** noch offen - oder nachgewiesen, mit Datei und Zeile.

**Zu tun:** Was geändert werden muss und woran das Erledigtsein zu
erkennen ist.
```

---

# Offen

## 708. Strg+F5: `print()` eines Programms mit Fenster erscheint erst am Programmende, die Fehlermeldung steht vor früheren Zeilen (mittel)

**Gemeldet:** 29. November 2026, Gegenprüfung 702-707, Stand `fd59a61`.
Nebenbefund zu Punkt 707.

**Beobachtet:** Ein Programm mit Fenster schreibt in `form_create`
`print("Start")` und `print("vor dem Fehler")`, 0,3 s später scheitert
ein Faden an `1 / 0`, nach 4 s schließt das Fenster. Mit Strg+F5 steht
„Start“ erst nach 4,4 s im Panel, also am Programmende, und darüber
steht schon „Laufzeitfehler: Division durch 0 (ZeroDivisionError)“:
die Reihenfolge im Panel ist Fehler, „Start“, „vor dem Fehler“. Ein
Programm, das im Takt einer Uhr „Tick 1“, „Tick 2“ … schreibt, zeigt
unter Strg+F5 nichts, bis rund 800 Zeilen beisammen sind (gut 8 s).
Wer mit `print()` nachsehen will, was das eigene Programm gerade tut,
sieht so lange nichts und hält die Zeilen für verloren. Mit F5 kommt
seit Punkt 707 alles sofort und in der richtigen Reihenfolge an.

**Ursache:** nachgewiesen. `projekt_starten`
(`ide/run/starter.py:104`, Umgebung in Zeile 167) startet ein Programm
mit Fenster mit `umgebung_mit_utf8()`, ohne `PYTHONUNBUFFERED`. Python
puffert `stdout` in ein Rohr blockweise, `stderr` nicht.
`debugpy_aufruf` (`ide/debugger/dap_client.py:309`) setzt die Variable
seit Punkt 707. Nachweis:
`build\auswertung\gegenpruefung_fd59a61\g7_strg_f5_gepuffert.py`,
`test_a_wann_kommt_die_ausgabe`.

**Zu tun:** Auch unter Strg+F5 ungepuffert schreiben lassen und dabei
mit 20.000 Zeilen (`build\auswertung\behebung_702ff\n5_printflut_unter_f5.py`)
prüfen, dass die Oberfläche nicht länger stillsteht als bisher.
Erledigt, wenn der Nachweis „Start“ unter Strg+F5 nach weniger als 2 s
findet und die Reihenfolge „Start“, „vor dem Fehler“, Fehler lautet.

## 709. F5 leert das Panel „Ausgabe“ nicht und schreibt weder Start- noch Endzeile (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 702-707, Stand `fd59a61`.
Verweis auf Punkte 686 und 707.

**Beobachtet:** „Ausgabe vor dem Start leeren“ ist eingeschaltet (die
Voreinstellung). Ein Programm mit Fenster mit Strg+F5: im Panel
„Kurz gestartet (main.py)“, „Lauf“, „Programm beendet (Code 0) nach
0,5 s“. Danach F5: die drei Zeilen bleiben stehen, darunter kommt
„Lauf“ ohne Zeile, die den neuen Lauf ankündigt oder beendet. Nach
mehreren F5-Läufen steht die Ausgabe aller Läufe ohne Trennung
untereinander. Seit Punkt 707 liest F5 die Ausgabe auf demselben Weg
wie Strg+F5; das Panel verhält sich trotzdem verschieden.

**Ursache:** nachgewiesen. `_mit_debugger_starten`
(`ide/shell/hauptfenster.py:10230`) fragt
`ausgabe_vor_start_leeren` nicht ab, wie es Strg+F5 in Zeile 9249
tut, und schreibt keine Startzeile; `_debugger_beendet` (Zeile 10403)
meldet das Ende nur in der Statuszeile, nicht über
`programmende_melden` (Zeile 9935). Nachweis:
`build\auswertung\gegenpruefung_fd59a61\g7_strg_f5_gepuffert.py`,
`test_b_f5_leert_nicht`.

**Zu tun:** Unter F5 wie unter Strg+F5 vor dem Start leeren, wenn
eingestellt, und Start und Ende im Panel nennen. Erledigt, wenn der
Nachweis nach dem F5-Lauf nur dessen Zeilen samt Start- und Endzeile
findet.

## 710. Designer: Unit lässt sich beim Anlegen einer Methode nicht lesen, Meldung mit „[Errno 2] No such file or directory“ (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 702-707, Stand `fd59a61`.
Verweis auf Punkte 675 und 706.

**Beobachtet:** USB-Stick abgezogen, nachgestellt durch Löschen des
Projektordners, danach Doppelklick auf einen Knopf im Designer:
„„u_main.py“ lässt sich nicht lesen: [Errno 2] No such file or
directory: 'C:\\…\\p\\u_main.py' Die Methode lässt sich deshalb nicht
anlegen.“ Punkt 706 hat die Meldungen beim Schreiben derselben Unit
eingedeutscht („Den Ordner … gibt es nicht mehr. Vermutlich ist der
USB-Stick abgezogen …“); beim Lesen, das dem Schreiben vorausgeht,
kommt weiter der englische Rohtext mit Fehlernummer. Schreibschutz und
Umbenennen melden dagegen deutsch.

**Ursache:** nachgewiesen. `_unit_lesen_oder_melden`
(`ide/designer/canvas.py:3044`, Meldung Zeile 3066) setzt den Fehler
unverändert ein. Nachweis:
`build\auswertung\gegenpruefung_fd59a61\g8_designer_meldungen_706.py`,
`test_b_lesen_stick_weg`.

**Zu tun:** Für einen fehlenden Ordner denselben deutschen Satz wie
beim Schreiben einsetzen, sonst den Text des Systems ohne
Fehlernummer und Pfad in Python-Schreibweise. Erledigt, wenn der
Nachweis weder „Errno“ noch „No such file“ findet.

## 711. Prüfungsmodus: eine geänderte Datei einer Klausur aus einem Beispiel einzeln geöffnet, die Sperre nennt den falschen Grund (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 702-707, Stand `fd59a61`.
Verweis auf Punkte 668 und 702.

**Beobachtet:** Klausur aus `06_Kontoverwaltung`, nur `u_main.py`
geändert. Im Prüfungsmodus nennt die Sperre beim Öffnen des Projekts
richtig alle vier übernommenen Dateien. Wird dagegen `u_main.py` über
„Datei → Öffnen …“ einzeln geöffnet, heißt es „„Klausur“ ist ein
mitgeliefertes Beispielprojekt oder eine Kopie davon.“ Das stimmt
nicht: die Klausur ist ein eigenes Projekt, gesperrt wird sie wegen
`u_konto.py` und der drei Diagramme. Wer vor der Klasse steht, erfährt
so nicht, welche Dateien zu ändern wären. Für `u_konto.py` einzeln
kommt der richtige Text.

**Ursache:** nachgewiesen. `_beispiel_gesperrt`
(`ide/shell/hauptfenster.py:4252`) sperrt über
`_beispiel_projektordner` nach dem Inhalt des ganzen Projektordners,
sucht die Treffer für den Text aber mit `_beispiel_nur_nach_inhalt`,
das bei einer einzelnen Datei nur diese vergleicht (Zeile 664). Ohne
Treffer kommt der Text für echte Beispiele (Zeile 4270). Nachweis:
`build\auswertung\gegenpruefung_fd59a61\g1_beispielhinweis_702_703.py`,
`test_c_sperre_im_modus`.

**Zu tun:** Gilt der Ordner nur wegen übernommener Dateien als
Beispiel, auch bei einer einzeln geöffneten Datei diese Dateien
nennen. Erledigt, wenn der Nachweis für `u_main.py` eine Meldung mit
„enthält „u_konto.py““ findet.

## 712. „Umbenennen …“ einer Unit mit ungespeicherten Änderungen: der Reiter verliert die Marke ● (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 702-707, Stand `fd59a61`.
Nebenbefund zu Punkt 705.

**Beobachtet:** `u_rechnen.py` im Editor geändert, nicht gespeichert,
Reiter „u_rechnen.py ●“. Im Projekt-Explorer „Umbenennen …“ nach
`u_rechner.py`: der Reiter heißt danach „u_rechner.py“ ohne Marke,
obwohl das Dokument weiter geändert ist und auf der Platte der alte
Stand steht. Wer sich auf die Marke verlässt, hält die Änderung für
gespeichert; startet das Programm, läuft es ohne sie.

**Ursache:** nachgewiesen. `_offenen_tab_pfad_aktualisieren`
(`ide/shell/hauptfenster.py:3999`) setzt den Reiternamen auf
`neu.name`, ohne Änderungsmarke und ohne `_reiter_titel`. Punkt 705
hat dafür `_reiter_titel_auffrischen` eingeführt, das hier nicht
benutzt wird. Nachweis:
`build\auswertung\gegenpruefung_fd59a61\g4_umbenennen_marke.py`.

**Zu tun:** Den Namen nach dem Umbenennen wie in
`_aenderung_markieren` setzen. Erledigt, wenn der Nachweis nach dem
Umbenennen „u_rechner.py ●“ findet.

# Zurückgestellt

Bewusst nicht jetzt, mit Begründung. Beim Abarbeiten der Liste werden diese Punkte übergangen, bis jemand sie wieder hervorholt.

Zurzeit keine.
