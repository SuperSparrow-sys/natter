# Offene Punkte

Fehler und Aufgaben, die noch zu erledigen sind. Was hier steht, wird
abgearbeitet; was erledigt ist, wandert mit Ursache und Änderung nach
[`erledigte_punkte.md`](erledigte_punkte.md). Dort bleibt auch die
ganze Vorgeschichte der früheren Punkte stehen, damit sich bei einem
ähnlichen Fehler nachlesen lässt, was schon geprüft wurde.

Die Nummern laufen durch und werden nicht neu vergeben. Der nächste
Punkt bekommt die **723**.

## Ein neuer Punkt

```markdown
## 720. Kurz, was nicht stimmt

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

## 720. F5: Ein Programm, das nach dem Ende der Sitzung noch aufräumt, gilt als beendet; ein neuer Start lässt es unerreichbar weiterlaufen (mittel)

**Gemeldet:** 29. November 2026, Gegenprüfung 716-719, Stand `d9d5017`.
Lücke der Punkte 716 und 718.

**Beobachtet:** Ein Programm mit Fenster registriert über `atexit` eine
Aufräumarbeit (20 bzw. 68 s) und endet mit `sys.exit(3)`.
a) F5 oder Strg+F5 1,5 s nach dem Ende der Sitzung: Natter wartet 1 s,
schreibt „Programm beendet nach 6,3 s – der Rückgabewert stand noch
nicht fest.“ und startet das neue Programm. Das alte läuft daneben
weiter, „Start → Stopp“ beendet nur das neue („Debugger gestoppt“),
das alte bleibt am Leben. Mit Strg+F5 gestartet, lehnt Natter in
derselben Lage einen zweiten Start ab („… läuft bereits und wird noch
geladen …“).
b) Nach einer Minute schreibt Natter „Programm beendet nach 69,4 s –
der Rückgabewert stand noch nicht fest.“; das Programm läuft weiter.
„Start → Stopp“ meldet dann „Es läuft gerade nichts, was sich stoppen
ließe.“ und erreicht es nicht, ein neuer Start wird angenommen.
c) Projekt wechseln oder Natter schließen in der Aufräumzeit: keine
Frage nach dem laufenden Programm (unter Strg+F5 kommt sie), das alte
Programm läuft weiter, seine Endzeile erscheint Sekunden später unter
dem neuen Projekt.

**Ursache:** nachgewiesen. Den Prozess eines beendeten Laufs mit F5
kennt nur `_debug_ende`. `_programm_laeuft`
(`ide/shell/hauptfenster.py:9289`) sieht ihn nicht, also lehnt
`_laeuft_schon` keinen Start ab, und `closeEvent` und
`_laufendes_programm_klaeren` fragen nicht. Ein neuer Start ruft
`_offene_debug_endzeile_schreiben(warten=1.0)` (Zeilen 9259, 9346,
10286), das `_debug_ende` nach höchstens 1 s verwirft, ohne den Prozess
zu beenden (Zeile 10496). `_debug_ende_melden` (Zeile 10490) gibt nach
600 Versuchen auf und verwirft `_debug_ende` ebenso; danach findet der
Zweig für ein aufräumendes Programm in `_debugger_stoppen_aktion`
(Zeile 10804) nichts mehr, und `kindprozesse_beenden` (Zeile 7551)
kennt den Prozess nie. Nachweis:
`build\auswertung\gegenpruefung_d9d5017\n1_f5_ablauf.py`
(`test_c_aufraeumen_ueber_60_s`, `test_d_neustart_waehrend_des_aufraeumens`,
Vergleich `test_d2_strg_f5_mit_aufraeumen_vergleich`) und
`n3_wartezeit_umfeld.py` (`test_i_projektwechsel_waehrend_des_aufraeumens`);
Ausgaben in `n1_n2_ergebnis.txt` und `n3_ergebnis.txt`.

**Zu tun:** Den Prozess eines Laufs mit F5 so lange wie ein laufendes
Programm behandeln, wie er lebt, unabhängig davon, ob die Endzeile
schon steht: Start ablehnen wie bei Strg+F5, „Stopp“ und
`kindprozesse_beenden` erreichen ihn, Frage beim Schließen und beim
Projektwechsel. Erledigt, wenn `test_c` und `test_d` grün sind und
F5 in der Lage von `test_d2` denselben Bescheid gibt wie Strg+F5.

---

## 721. Neustart gleich nach einem Lauf mit F5 hält die Oberfläche bis 2,2 s an, oft für eine Endzeile, die gleich wieder gelöscht wird (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 716-719, Stand `d9d5017`.
Nebenwirkung von Punkt 716.

**Beobachtet:** F5 oder Strg+F5 direkt nach dem Ende eines Laufs mit F5
hält die Ereignisschleife an: 0,54 bis 0,83 s nach einem Programm, das
sich selbst schließt, 2,11 bis 2,17 s nach einem Programm mit 3 s
`atexit`. Die Behebung von 716 nennt „höchstens 1 s“. Mit der
Voreinstellung „Ausgabe vor dem Start leeren“ (an) steht danach nur
„G mit Debugger gestartet (main.py)“ im Panel: die Endzeile, für die
gewartet wurde, ist sofort wieder gelöscht, die Statuszeile
überschrieben. Ohne Leeren fehlt in der Endzeile des alten Laufs die
Ausgabe aus seiner Aufräumzeit („aufgeräumt“ erscheint nur beim zweiten
Lauf, der nicht unterbrochen wird).

**Ursache:** nachgewiesen. Jeder Startweg ruft zuerst
`_ausgabe_leser_beenden` (wartet bis 1 s, solange der alte Prozess das
Rohr offen hält, und hängt den Leser danach ab), dann
`_offene_debug_endzeile_schreiben(warten=1.0)` (noch einmal bis 1 s)
und erst danach `ausgabe_vor_start_leeren` (`ide/shell/hauptfenster.py`,
Zeilen 9259, 9346, 10286, Wartezeit Zeile 10511). Nachweis:
`build\auswertung\gegenpruefung_d9d5017\n1_f5_ablauf.py`
(`test_g_neustart_pause`) und `n3_wartezeit_umfeld.py`
(`test_g2_neustart_mit_leeren`).

**Zu tun:** Nur warten, wenn die Endzeile stehen bleibt, und Leser und
Prozess zusammen höchstens die genannte Sekunde abwarten; die Ausgabe
bis zum Ende der Wartezeit noch übernehmen. Erledigt, wenn
`test_g2` unter 0,2 s bleibt und `test_g` nirgends über 1,1 s liegt.

---

## 722. Lese- und Schreibfehler ohne deutschen Satz zeigen weiter den englischen Text der C-Bibliothek (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 716-719, Stand `d9d5017`.
Rest von Punkt 719 b.

**Beobachtet:** Seit 719 steht der Systemtext in derselben Zeile, aber
weiter englisch: „„u_main.py“ lässt sich nicht lesen: Input/output
error.“, ebenso „Invalid argument.“ und „Too many open files.“; beim
Speichern aus dem Editor „„a.py“ konnte nicht gespeichert werden:
Input/output error.“. Fehler aus Windows-Aufrufen tragen dagegen
deutschen Text ohne Punkt am Ende („Das System kann den angegebenen
Pfad nicht finden“); der doppelte Punkt aus dem Nachweis zu 719
(„Unerwarteter Netzwerkfehler..“) entsteht nur mit dem dort von Hand
gebauten Fehler.

**Ursache:** nachgewiesen. `_schreibfehler_text`
(`ide/designer/canvas.py:175`), über `_lesefehler_text` (Zeile 193) auch
für Lesefehler, und der Rückfall in `datei_schreiben_gemeldet`
(`ide/shell/hauptfenster.py:6184`) setzen `fehler.strerror` ein. Fehler
aus `open()` und `read()` bekommen ihn unter Windows von der
C-Bibliothek, englisch (`open()` auf einen fehlenden Ordner: „No such
file or directory“). Nachweis:
`build\auswertung\gegenpruefung_88a5cb3\g3_unit_lesen_715.py`
(`test_b_andere_fehlerarten`, Ausgabe in
`build\auswertung\gegenpruefung_d9d5017\alte_nachweise_g234.log`) und
`build\auswertung\gegenpruefung_d9d5017\n2_meldungen_719.py`
(`test_c_datei_schreiben_gemeldet`, `test_d_strerror_aus_windows`).

**Zu tun:** Für die häufigen `errno`-Werte (EIO, EINVAL, EMFILE, EACCES
ohne `winerror`) einen deutschen Satz bilden, sonst einen allgemeinen
deutschen Satz ohne Systemtext. Erledigt, wenn keine Meldung aus
`test_b` und `test_c` ein Wort aus `ENGLISCH` in `g3_unit_lesen_715.py`
enthält.

# Zurückgestellt

Bewusst nicht jetzt, mit Begründung. Beim Abarbeiten der Liste werden diese Punkte übergangen, bis jemand sie wieder hervorholt.

Zurzeit keine.
