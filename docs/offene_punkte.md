# Offene Punkte

Fehler und Aufgaben, die noch zu erledigen sind. Was hier steht, wird
abgearbeitet; was erledigt ist, wandert mit Ursache und Änderung nach
[`erledigte_punkte.md`](erledigte_punkte.md). Dort bleibt auch die
ganze Vorgeschichte der früheren Punkte stehen, damit sich bei einem
ähnlichen Fehler nachlesen lässt, was schon geprüft wurde.

Die Nummern laufen durch und werden nicht neu vergeben. Der nächste
Punkt bekommt die **716**.

## Ein neuer Punkt

```markdown
## 716. Kurz, was nicht stimmt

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

## 713. F5: „Programm beendet (Code 0)“ im Panel, obwohl das Programm mit einem Fehler geendet hat (mittel)

**Gemeldet:** 29. November 2026, Gegenprüfung 708-712, Stand `34f7293`.
Nebenbefund zu Punkt 709.

**Beobachtet:** Ein Programm mit Fenster scheitert beim Laden von
`u_main.py` an `int("abc")`. Unter Strg+F5 steht im Panel die
Fehlermeldung und darunter „Programm beendet (Code 1) nach 0,5 s – Code
1 heißt: mit einem Fehler geendet. Die Fehlermeldung steht darüber.“
Unter F5 hält der Debugger am Fehler, nach „Fortsetzen“ steht unter
derselben Fehlermeldung „Programm beendet (Code 0) nach 2,8 s“. Ebenso
bei `sys.exit(3)` und `os._exit(3)`: Strg+F5 meldet Code 3, F5 Code 0,
die Statuszeile „das Programm endete mit Rückgabewert 0. 0 heißt: ohne
Fehler.“ Der Prozess selbst endet jedes Mal mit 1 bzw. 3. Die
Statuszeile lag schon vorher falsch; seit Punkt 709 steht die falsche
Zahl auch im Panel, im selben Wortlaut wie bei Strg+F5, und
widerspricht der Fehlermeldung direkt darüber.

**Ursache:** nachgewiesen. `DebugSitzung` (`ide/debugger/debug_sitzung.py:64`)
beginnt mit `_letzter_exitcode = 0` und setzt ihn nur aus dem
DAP-Ereignis `exited` (Zeile 326). debugpy schickt in diesen Fällen nur
`terminated` (bei `os._exit` nicht einmal das, dann endet die Sitzung
über die abgerissene Verbindung, Zeile 246), `beendet` meldet also 0.
`_debugger_beendet` und `_debug_ende_melden`
(`ide/shell/hauptfenster.py:10434`, `10455`) übernehmen den Wert. Der
Rückgabewert stünde in `client.prozess`. Nachweis:
`build\auswertung\gegenpruefung_34f7293\g3_f5_rueckgabewert.py`
(alle drei Fälle, Ereignisse und Rückgabewert des Prozesses).

**Zu tun:** Den Rückgabewert aus dem Prozess nehmen, wenn er feststeht,
und nur sonst aus `exited`. Erledigt, wenn der Nachweis unter F5 Code 3,
3 und 1 findet.

---

## 714. F5: nach „Start → Stopp“ und bei wartendem Konsolenfenster fehlt die Endzeile, die Strg+F5 schreibt (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 708-712, Stand `34f7293`.
Nebenbefund zu Punkt 709.

**Beobachtet:** a) Ein Programm mit Fenster, das im Takt einer Uhr
„Tick 1“, „Tick 2“ … schreibt, mit F5 gestartet und über „Start →
Stopp“ beendet: im Panel steht „Tick mit Debugger gestartet (main.py)“,
die Tick-Zeilen und sonst nichts, auch nach 3 s nicht. Dasselbe mit
Strg+F5 endet mit „Programm über „Start → Stopp“ beendet“.
b) Ein Konsolenprogramm ist fertig, sein Fenster wartet auf die
Eingabetaste. Strg+F5 schreibt „Programm beendet - das Konsolenfenster
wartet auf die Eingabetaste. Ein neuer Start schließt es.“, F5 nur die
Startzeile. Ein neuer Start schließt das Fenster, eine Endzeile für den
alten Lauf kommt nie.
c) Die Endzeile von F5 kommt rund 0,6 s nach dem Ende der Sitzung (fünf
Läufe: 0,55 bis 0,66 s). Wer in dieser Zeit neu startet, verliert sie;
mit „Ausgabe vor dem Start leeren“ ausgeschaltet steht der F5-Lauf dann
ohne Ende im Panel.
Punkt 709 sollte Start und Ende unter F5 wie unter Strg+F5 nennen; in
diesen Fällen bleibt der Lauf offen, und im Unterricht sieht es aus, als
liefe das Programm noch.

**Ursache:** nachgewiesen. `_debugger_stoppen_aktion`
(`ide/shell/hauptfenster.py:10729`) schreibt die Zeile zum Stopp nur
für ein Programm aus Strg+F5 (Zeile 10753); `DebugSitzung.beenden`
meldet nach einem Stopp kein `beendet`, so kommt auch
`_debug_ende_melden` nicht zum Zug. Den wartenden Zustand prüft nur
`_programmende_pruefen` (Zeile 9929), dessen Uhr F5 nicht startet;
`_wartendes_fenster_schliessen` (Zeile 9374) beendet die
Debug-Sitzung ohne Endzeile. Für c) setzt jeder Start `_debug_ende`
auf `None` (Zeilen 9257, 9344, 10271). Nachweis:
`build\auswertung\gegenpruefung_34f7293\g2_f5_start_ende_709.py`,
`test_a_stopp_mitten_im_lauf`, `test_e_konsole_unter_f5`,
`test_d_f5_und_strg_f5_hintereinander`, `test_g_verzoegerung_der_endzeile`.

**Zu tun:** Unter F5 nach einem Stopp dieselbe Zeile wie bei Strg+F5
schreiben, bei wartendem Konsolenfenster dieselbe Zeile wie bei Strg+F5,
und eine beim neuen Start noch offene Endzeile vorher schreiben statt
verwerfen. Erledigt, wenn `test_a` und `test_d` grün sind und
`test_e` unter F5 die Zeile zum wartenden Fenster zeigt.

---

## 715. Designer: eine von einem anderen Programm gesperrte Unit meldet „Permission denied“ (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 708-712, Stand `34f7293`.
Nebenbefund zu Punkt 710.

**Beobachtet:** Ein anderes Programm hält `u_main.py` ohne Freigabe
offen (Virenscanner, Synchronisation eines Netzlaufwerks, ein Editor),
nachgestellt mit `CreateFileW` ohne Freigabe. Doppelklick auf einen
Knopf im Designer: „„u_main.py“ lässt sich nicht lesen: “, neue Zeile,
„Permission denied“, darunter „Die Methode lässt sich deshalb nicht
anlegen.“ Der englische Text kommt aus der C-Bibliothek, nicht von
Windows. Fehlende Datei und fehlender Ordner melden seit Punkt 710
deutsch; an anderen Stellen fragt Natter in diesem Fall „… gerade in
einem anderen Programm geöffnet?“ (`ide/shell/hauptfenster.py:3631`).
Vor dem Zeilenumbruch steht außerdem ein Leerzeichen.

**Ursache:** nachgewiesen. `_unit_lesen_oder_melden`
(`ide/designer/canvas.py:3069`) nimmt für alle übrigen Fehler
`_schreibfehler_text` (Zeile 178), und das setzt
`fehler.strerror` ein; für `PermissionError` ist das unter Windows
„Permission denied“. Nachweis:
`build\auswertung\gegenpruefung_34f7293\g4_designer_beispiel_umbenennen.py`,
`test_710_unit_lesen`.

**Zu tun:** Für `PermissionError` beim Lesen einen deutschen Satz
einsetzen, der ein anderes Programm als Grund nennt. Erledigt, wenn der
Nachweis kein „Permission denied“ mehr findet.

# Zurückgestellt

Bewusst nicht jetzt, mit Begründung. Beim Abarbeiten der Liste werden diese Punkte übergangen, bis jemand sie wieder hervorholt.

Zurzeit keine.
