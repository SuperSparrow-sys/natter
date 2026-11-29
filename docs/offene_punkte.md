# Offene Punkte

Fehler und Aufgaben, die noch zu erledigen sind. Was hier steht, wird
abgearbeitet; was erledigt ist, wandert mit Ursache und Änderung nach
[`erledigte_punkte.md`](erledigte_punkte.md). Dort bleibt auch die
ganze Vorgeschichte der früheren Punkte stehen, damit sich bei einem
ähnlichen Fehler nachlesen lässt, was schon geprüft wurde.

Die Nummern laufen durch und werden nicht neu vergeben. Der nächste
Punkt bekommt die **720**.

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

## 716. F5: „Stopp“ kurz nach dem Programmende schreibt zwei Endzeilen; „Stopp“ und gleich F5 verliert den neuen Lauf (mittel)

**Gemeldet:** 29. November 2026, Gegenprüfung 713-715, Stand `88a5cb3`.
Nebenwirkung der Punkte 713 und 714.

**Beobachtet:** a) Ein Programm mit Fenster schließt sich selbst. Kommt
„Start → Stopp“ 100 bis 400 ms danach, stehen im Panel zwei Endzeilen:
„Programm über „Start → Stopp“ beendet“ und darunter „Programm beendet
(Code 1) – Code 1 heißt: mit einem Fehler geendet.“; die Statuszeile
springt von „Debugger gestoppt“ auf „Debugger beendet, das Programm
endete mit Rückgabewert 1“. Das Programm hatte mit 0 geendet.
b) In dieser Zeit gilt die Sitzung noch als laufend, F5 meldet laut
`_laeuft_schon` „… läuft bereits - zuerst über „Start → Stopp“
beenden.“ Folgen „Stopp“ und gleich wieder F5, läuft das neue
Programm, aber Natter hat es vergessen: über seiner
Ausgabe steht „Programm beendet (Code 1) nach 0,0 s“, die Statuszeile
meldet „Debugger beendet“, `debug_sitzung` ist `None`, und ein weiteres
„Stopp“ erreicht das laufende Programm nicht mehr. Ein weiterer Start
wird danach nicht mehr abgelehnt (aus dem Code, nicht ausprobiert).
Gegenprobe mit dem Stand `5e7f2cb`: keine doppelte Endzeile, der neue
Lauf bleibt erhalten und lässt sich stoppen.

**Ursache:** nachgewiesen. Seit Punkt 713 wartet der Lesefaden nach
`terminated` in `_rueckgabewert` (`ide/debugger/debug_sitzung.py:333`)
auf den Prozess, gemessen rund 0,55 s bei jedem Lauf. So lange gilt die
Sitzung als laufend. Kommt in dieser Zeit „Stopp“, beendet
`DebugSitzung.beenden` den Prozess, `prozess.wait` kehrt mit 1 zurück,
und der Zweig für `terminated` (Zeile 331) sendet `beendet` trotzdem;
er fragt `client.gestoppt` nicht ab, anders als der Ausgang der
Schleife (Zeile 247). `_debugger_beendet`
(`ide/shell/hauptfenster.py:10445`) prüft nicht, von welcher Sitzung
das Signal kommt, schreibt die zweite Endzeile (die Zeile zum Stopp
ist seit Punkt 714 neu) und setzt `debug_sitzung = None`, nach einem
neuen Start also die neue Sitzung. Nachweis:
`build\auswertung\gegenpruefung_88a5cb3\g2_endzeilen_714.py`
(`test_f_stopp_kurz_vor_dem_ende`, 100, 200 und 400 ms) und
`g4_wettlauf_713_714.py` (`test_a_stopp_waehrend_des_wartens`,
`test_b_stopp_und_sofort_f5`); Gegenprobe in
`gegenprobe_5e7f2cb.txt`.

**Zu tun:** Nach einem Stopp kein `beendet` mehr senden, auch nicht nach
dem Warten in `_rueckgabewert`, und in `_debugger_beendet` nur Signale
der aktuellen Sitzung annehmen. Erledigt, wenn `test_f` für alle
Abstände genau eine Endzeile findet und `test_a` und `test_b` grün
sind.

---

## 717. F5: Rückgabewert über 2^31 meldet „In Natter ist etwas schiefgegangen: OverflowError“ und einen negativen Code (mittel)

**Gemeldet:** 29. November 2026, Gegenprüfung 713-715, Stand `88a5cb3`.
Nebenwirkung von Punkt 713.

**Beobachtet:** Ein Programm mit Fenster endet mit `sys.exit(-1)`, wie
es aus anderen Sprachen bekannt ist, oder ein Konsolenprogramm endet
durch Strg+C (`KeyboardInterrupt`). Unter F5 geht ein `OverflowError`
an `sys.excepthook`; in Natter ist das die Meldung „In Natter ist etwas
schiefgegangen: OverflowError“ mit dem Satz, es sei ein Fehler in
Natter selbst. Im Panel steht „Programm beendet (Code -1)“ bzw.
„(Code -1073741510)“, unter Strg+F5 „Code 4294967295“ bzw. der Wert von
0xC000013A. Gegenprobe mit `5e7f2cb`: keine Meldung, Code 0 (falsch,
aber ohne Absturzmeldung).

**Ursache:** nachgewiesen. `DebugSitzung.beendet` ist `Signal(int)`
(`ide/debugger/debug_sitzung.py:38`), also 32 Bit mit Vorzeichen.
`_rueckgabewert` (Zeile 333) liefert jetzt den Rückgabewert des
Prozesses, unter Windows eine Zahl ohne Vorzeichen bis 2^32-1. Beim
`emit` meldet shiboken den Überlauf über `sys.excepthook` und gibt den
Wert gekürzt weiter. Nachweis:
`build\auswertung\gegenpruefung_88a5cb3\g4_wettlauf_713_714.py`,
`test_d_ueberlauf` und `test_e_strg_c_im_konsolenprogramm`.

**Zu tun:** Den Rückgabewert ohne Überlauf übergeben (etwa als
`object`) und im Panel dieselbe Zahl wie bei Strg+F5 nennen. Erledigt,
wenn beide Nachweise grün sind und F5 dieselbe Zahl wie Strg+F5 zeigt.

---

## 718. F5: braucht das Programm nach dem Ende länger als 1 s, steht wieder „Code 0“ im Panel (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 713-715, Stand `88a5cb3`.
Grenze von Punkt 713.

**Beobachtet:** Ein Programm mit Fenster registriert eine Aufräumarbeit
über `atexit`, die 3 s dauert, und endet mit `sys.exit(3)`. Strg+F5
meldet „Programm beendet (Code 3)“, F5 „Programm beendet (Code 0)“ und
„… endete mit Rückgabewert 0. 0 heißt: ohne Fehler.“ Schon ohne solche
Arbeit endet der Prozess hier erst 0,54 bis 0,56 s nach `terminated`
(sechs Fälle); auf einem langsameren Schulrechner bleibt von der
Sekunde wenig übrig.

**Ursache:** nachgewiesen. `_rueckgabewert`
(`ide/debugger/debug_sitzung.py:333`) wartet höchstens
`_ENDE_ABWARTEN = 1.0` s (Zeile 32) und nimmt danach
`_letzter_exitcode`, der in diesen Fällen 0 ist, also den Wert, den
Punkt 713 beseitigen sollte. Nachweis:
`build\auswertung\gegenpruefung_88a5cb3\g1_rueckgabewert_713.py`,
Fall `atexit` (Zeiten je Fall in `g1_ergebnis.txt`).

**Zu tun:** Nach Ablauf der Wartezeit keinen Code 0 behaupten: auf das
Ende weiter warten, ohne die Oberfläche aufzuhalten, oder die Endzeile
ohne Code schreiben. Erledigt, wenn der Fall `atexit` unter F5 Code 3
meldet.

---

## 719. Designer: Komponente umbenennen bei gesperrter Unit endet in „In Natter ist etwas schiefgegangen: PermissionError“ (gering)

**Gemeldet:** 29. November 2026, Gegenprüfung 713-715, Stand `88a5cb3`.
Nebenbefund zu Punkt 715.

**Beobachtet:** a) Ein anderes Programm hält `u_main.py` ohne Freigabe
offen (nachgestellt mit `CreateFileW`). Im Objektinspektor bekommt
„b_ok“ den Namen „b_weiter“: `komponente_umbenennen` wirft
`PermissionError: [Errno 13] Permission denied`, das in der
allgemeinen Fehlermeldung von Natter landet („Das ist ein Fehler in
Natter selbst“). Formular, `.pfm` und Unit bleiben unverändert. Der
Doppelklick auf einen Knopf meldet denselben Zustand seit Punkt 715
deutsch.
b) Andere Lesefehler in `_unit_lesen_oder_melden` (nachgestellt) zeigen
weiter den Systemtext mit Leerzeichen vor dem Zeilenumbruch, etwa
„„u_main.py“ lässt sich nicht lesen: “, Umbruch, „Invalid argument“
(EINVAL, so meldet die C-Bibliothek unter anderem eine abgerissene
Netzverbindung) oder „Input/output error“. Beim Löschen einer
Komponente mit gesperrter Unit: „„u_main.py“ konnte nicht gespeichert
werden: “, Umbruch, „Zugriff verweigert“.

**Ursache:** nachgewiesen. a) `komponente_umbenennen`
(`ide/designer/canvas.py:2800`) liest die Unit zur Probe und fängt nur
`UnicodeDecodeError`; `_name_zeile_bearbeiten`
(`ide/inspector/eigenschaften_tabelle.py:714`) fängt nur `ValueError`
und `TypeError`. b) `_schreibfehler_text` (`ide/designer/canvas.py:178`)
setzt dem Systemtext einen Zeilenumbruch voran, die Aufrufer
(Zeilen 3078 und 3299) ein Leerzeichen davor. Nachweis:
`build\auswertung\gegenpruefung_88a5cb3\g3_unit_lesen_715.py`
(`test_c1_umbenennen_bei_sperre`, `test_b_andere_fehlerarten`,
`test_c2_loeschen_bei_sperre`).

**Zu tun:** Beim Umbenennen einen `OSError` beim Lesen der Unit als
`ValueError` mit demselben deutschen Satz wie beim Doppelklick melden;
das Leerzeichen vor dem Umbruch entfernen. Erledigt, wenn `test_c1`
grün ist und keine Meldung aus `test_b` und `test_c2` „ \n“ enthält.

# Zurückgestellt

Bewusst nicht jetzt, mit Begründung. Beim Abarbeiten der Liste werden diese Punkte übergangen, bis jemand sie wieder hervorholt.

Zurzeit keine.
