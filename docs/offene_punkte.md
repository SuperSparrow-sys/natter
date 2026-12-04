# Offene Punkte

Fehler und Aufgaben, die noch zu erledigen sind. Was hier steht, wird
abgearbeitet; was erledigt ist, wandert mit Ursache und Änderung nach
[`erledigte_punkte.md`](erledigte_punkte.md). Dort bleibt auch die
ganze Vorgeschichte der früheren Punkte stehen, damit sich bei einem
ähnlichen Fehler nachlesen lässt, was schon geprüft wurde.

Die Nummern laufen durch und werden nicht neu vergeben. Der nächste
Punkt bekommt die **727**.

## Ein neuer Punkt

```markdown
## 727. Kurz, was nicht stimmt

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

## 723. F5 nach einem übergebenen Lauf: die Endzeile des alten Laufs landet unter dem neuen Start, mit falscher Dauer, oder fehlt (gering)

**Gemeldet:** 4. Dezember 2026, Gegenprüfung 720-722, Stand `75e7d97`.
Nebenwirkung von Punkt 720.

**Beobachtet:** Ein Programm mit Fenster, unter F5 gestartet, endet mit
`sys.exit(3)`; seine Sitzung ist zu Ende, der Prozess ist an
`laufender_prozess` übergeben und inzwischen auch zu Ende. Ein neuer
Start in den bis zu 500 ms, bevor `_laufzeit_uhr` das Ende bemerkt:
a) F5: im Panel steht „L mit Debugger gestartet (main.py)“, darunter
„Programm beendet (Code 3) nach 0,0 s – …“ (die Endzeile des alten
Laufs, gemessen ab dem neuen Start), am Ende des neuen Laufs „Programm
beendet (Code 3) – …“ ohne Dauer. Die Statuszeile des neuen Laufs
lautet schon 0,7 s nach dem Start „Debugger beendet, das Programm
endete mit Rückgabewert 3.“, während der Debugger läuft; die
Ladeanzeige des neuen Laufs ist beendet.
b) Strg+F5 (ebenso die einzelne Datei): die Endzeile des F5-Laufs
fehlt ganz. Bis 720 schrieb `_offene_debug_endzeile_schreiben` sie
vor den neuen Start (Punkt 714).
Die Lücke ist kein Sonderfall: weil ein Start bis zum Prozessende
abgelehnt wird (Punkt 724), trifft ein wiederholtes F5 sie leicht. In
`p1_uebergabe_f5.py` (`test_f`) geschah das in allen drei F5-Runden
(„… gestartet“, darunter „Programm beendet (Code 0) nach 0,4 s“).
Strg+F5 nach Strg+F5 verliert die Endzeile in derselben Lücke schon
vor 720.

**Ursache:** nachgewiesen. `_mit_debugger_starten`
(`ide/shell/hauptfenster.py:10298`) schreibt nur die Endzeile aus
`_debug_ende`; ein beendeter, übergebener Prozess bleibt
`laufender_prozess`. `_programmende_pruefen` (Zeile 9922) meldet sein
Ende danach mit dem `_start_zeitpunkt` des neuen Laufs, setzt diesen
auf `None`, überschreibt die Statuszeile (Zeile 9942 ff.) und beendet
über `programmende_melden` die Ladeanzeige. Die Startwege ohne
Debugger (Zeilen 9272, 9359) überschreiben `laufender_prozess`, ohne
die Endzeile des beendeten Prozesses zu schreiben. Nachweis:
`build\auswertung\gegenpruefung_75e7d97\p3_luecke_und_konsole.py`
(`test_a_start_in_der_luecke`, drei Fälle), Ausgabe in
`p3_ergebnis.txt`.

**Zu tun:** Vor jedem Start die Endzeile eines schon beendeten
`laufender_prozess` schreiben (wie `_programmende_pruefen`, aber
sofort) und ihn freigeben. Erledigt, wenn `test_a` in allen drei Fällen
grün ist: zwei Endzeilen, die alte über dem neuen Start, beide mit
Dauer.

---

## 724. F5 direkt nach dem Schließen des Programmfensters wird fast eine Sekunde lang mit „läuft bereits“ abgelehnt (gering)

**Gemeldet:** 4. Dezember 2026, Gegenprüfung 720-722, Stand `75e7d97`.
Grenze aus der Behebung von Punkt 720, dort als „gute halbe Sekunde“
beschrieben.

**Beobachtet:** Ein Programm mit Fenster schließt sich; danach wird F5
alle 20 ms versucht. Angenommen wird der Start erst 0,71 bis 0,84 s
nach dem Schließen (drei Runden), mit Strg+F5 nach 0,23 bis 0,33 s.
Bis dahin steht in der Statuszeile „F läuft bereits - zuerst über
„Start → Stopp“ beenden.“, obwohl kein Fenster mehr zu sehen ist und
die Statuszeile kurz zuvor „Debugger beendet.“ gemeldet hat. Wer dem
Rat folgt, bekommt „Programm über „Start → Stopp“ beendet“ statt des
Rückgabewerts. Im Unterricht ist das Schließen und sofortige Neustarten
eines Spiels oder Formulars ein üblicher Ablauf; der erste Druck auf F5
bleibt dann ohne Wirkung, der zweite trifft leicht die Lücke aus
Punkt 723.

**Ursache:** nachgewiesen. Nach dem Schließen des Fensters endet
zuerst die Sitzung (debugpy), der Prozess erst rund eine halbe Sekunde
später. In dieser Zeit ist er seit 720 `laufender_prozess`, und
`_laeuft_schon` (`ide/shell/hauptfenster.py:9302`) lehnt mit dem
allgemeinen Satz ab. Die Statuszeile „Debugger beendet.“ setzt
`_debugger_beendet` (Zeile 10475) auch, wenn der Prozess noch läuft.
Nachweis:
`build\auswertung\gegenpruefung_75e7d97\p1_uebergabe_f5.py`
(`test_f_neustart_nach_fensterschliessen`), Ausgabe in
`p1_ergebnis.txt`. Die Sätze „… wird noch geladen“ dort stammen von
der Ladeanzeige, die im Testlauf kein sichtbares Fenster findet.

**Zu tun:** Ein Start, während ein übergebener F5-Prozess nur noch
endet, soll ohne zweiten Tastendruck laufen und die Oberfläche nicht
anhalten, etwa vorgemerkt und nach dem Prozessende ausgeführt, sofern
das innerhalb von 1 s geschieht; danach wie bisher ablehnen. Erledigt,
wenn in `test_f` der erste Druck auf F5 zum Start führt, keine Pause
der Ereignisschleife über 0,1 s entsteht und die Endzeile des alten
Laufs über dem neuen Start steht.

---

## 725. Schreibschutz: statt „Die Datei ist schreibgeschützt.“ steht seit 722 eine Vermutung, im Designer zweimal (gering)

**Gemeldet:** 4. Dezember 2026, Gegenprüfung 720-722, Stand `75e7d97`.
Nebenwirkung von Punkt 722.

**Beobachtet:** Die `.pfm` eines Formulars ist schreibgeschützt. Der
Designer meldet: „„u_haupt.pfm“ konnte nicht gespeichert werden: Der
Zugriff wurde verweigert. Vielleicht ist die Datei schreibgeschützt
oder in einem anderen Programm geöffnet. … Häufige Gründe: der
USB-Stick ist abgezogen, der Datenträger ist voll, die Datei ist
schreibgeschützt oder in einem anderen Programm geöffnet.“ Bis 722
stand vorn „Die Datei ist schreibgeschützt.“: Natter weiß es, weil
`atomar_schreiben` den Schreibschutz selbst prüft. Das Diagrammfenster
(`speicherfehler_text`) meldet ebenso die Vermutung statt des Befunds.
Am Rand: ein ungültiger Dateiname („a<b.txt“) liefert EINVAL und damit
„… oft weil die Verbindung zum Netzlaufwerk abgerissen ist.“; ob ein
solcher Name über die Dialoge erreichbar ist, ist nicht geprüft.

**Ursache:** nachgewiesen. `systemfehler_text` (`ide/atomar.py:126`)
übernimmt `strerror` nur, wenn der Fehler `winerror` trägt; der
deutsche Text des eigenen `PermissionError` aus `atomar_schreiben`
(Zeile 54) hat keinen und wird durch den Satz zu EACCES (Zeile 119)
ersetzt. `ide/designer/canvas.py:3310` ff. hängt die „Häufigen Gründe“
an, sobald `schreibfehler_grund` nichts liefert. Nachweis:
`build\auswertung\gegenpruefung_75e7d97\p2_systemfehler_722.py`
(`test_b_designer_pfm_schreibgeschuetzt`, `test_a`, Fall
`eigener_text_atomar`), Ausgabe in `p2_ergebnis.txt`.

**Zu tun:** Den eigenen Satz zum Schreibschutz erhalten und keinen
Grund doppelt nennen. Erledigt, wenn `test_b` grün ist und der Fall
`eigener_text_atomar` „Die Datei ist schreibgeschützt.“ ergibt.

---

## 726. Drei weitere Meldungen zeigen den englischen Text der C-Bibliothek (gering)

**Gemeldet:** 4. Dezember 2026, Gegenprüfung 720-722, Stand `75e7d97`.
Rest von Punkt 722, der nur die Aufrufer im Designer, im Diagramm und
in `datei_schreiben_gemeldet` erfasst.

**Beobachtet:** Mit Fehlern, wie `open()` sie unter Windows liefert:
a) Datenbank-Export in einen nicht mehr vorhandenen Ordner:
„„t.csv“ lässt sich nicht schreiben: No such file or directory“, ohne
Punkt am Ende.
b) Codefenster des Diagramms, Schreibfehler EIO: „k.py lässt sich nicht
schreiben: Input/output error.“
c) CSV-Ansicht, Lesefehler EIO: „„d.csv“ lässt sich nicht lesen.
Input/output error.“
Nach demselben Muster, nicht eigens ausgelöst: der Formular-Import
(„Import fehlgeschlagen: … lässt sich nicht lesen (…)“).

**Ursache:** nachgewiesen. Dort steht weiter `fehler.strerror`:
`ide/database/panel.py:1564`, `ide/diagramm/codefenster.py:245`,
`ide/viewers/csv_ansicht.py:142`, `ide/shell/hauptfenster.py:8538`.
Nachweis:
`build\auswertung\gegenpruefung_75e7d97\p2_systemfehler_722.py`
(`test_d_uebrige_strerror_stellen`), Ausgabe in `p2_ergebnis.txt`.

**Zu tun:** An diesen Stellen `schreibfehler_grund` und
`systemfehler_text` verwenden wie in den Aufrufern aus 722. Erledigt,
wenn keine Meldung aus `test_d` ein Wort aus `ENGLISCH` enthält.

# Zurückgestellt

Bewusst nicht jetzt, mit Begründung. Beim Abarbeiten der Liste werden diese Punkte übergangen, bis jemand sie wieder hervorholt.

Zurzeit keine.
