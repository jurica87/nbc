# SWISH 20 · NBC Baskets

Ein Basketball-Timing-Spiel mit genau einer Steuerung: Klicken, tippen oder bei fokussiertem Spielfeld Leertaste/Enter drücken.

## Spielen

- Erster Tap startet eine Runde von 20 Sekunden.
- Tippe, wenn der bewegte Ball in der orangefarbenen Zone unter dem Korb ist.
- Die helle Mitte gibt einen perfekten Treffer. Treffer bauen eine Serie auf.
- In den letzten fünf Sekunden zählen Treffer doppelt.
- Nach dem Ende startet der nächste Tap sofort eine neue Runde.

Der persönliche Bestwert wird unter `nbc.swish20.best.v1` im lokalen Browser-Speicher gespeichert. Es werden keine Spielstände, Namen oder Kennungen an einen Server geschickt. Keine Anmeldung, Bibliotheken, Tracker oder externen Schriftanbieter. Normale Abrufe der Dateien unterliegen den Regeln des jeweiligen Webservers.

Falls der Browser die Speicherung blockiert (zum Beispiel ein eingeschränktes eingebettetes Fenster), funktioniert das Spiel weiterhin und weist darauf hin, dass der Bestwert nur für diese Sitzung gilt. Ein Geräte-/Browserwechsel überträgt keinen Bestwert. Beim Öffnen als lokale Datei kann das Speicherverhalten je nach Browser abweichen.

Ein Wechsel in einen anderen Tab beendet eine laufende Runde. Es gibt keine Pause-Funktion, durch die man das Zeitlimit umgehen könnte. Die wesentliche Bewegung des Timing-Balls bleibt auch bei reduzierten Animationen erhalten; dekorative Partikel/Pulse entfallen.

## Direkt einbinden

Die Einzeldatei `NBC-SWISH20.html` enthält CSS, JavaScript, Schriften und Icon. Auf den eigenen Webspace legen und als iframe einbinden:

```html
<iframe
  src="/NBC-SWISH20.html"
  title="SWISH 20 – Basketball-Timing-Spiel"
  loading="lazy"
  style="display:block;width:100%;height:800px;height:min(800px,100svh);border:0;border-radius:20px"
></iframe>
```

Kein `sandbox` ohne passende Berechtigungen setzen: Dadurch können Skripte oder lokaler Speicher deaktiviert werden. Fremde Drittanbieter-Frames können ihren eigenen Speicherregeln unterliegen. Eine Mindestbreite von 280 px ist empfohlen. Die Seite bleibt zoombar; beim Spielen sind keine Wischgesten nötig.

Alternativ die verteilten Dateien mit ihren Ordnern hochladen und `swish20.html` öffnen. Das bisherige NBC-Spiel „Hoop Runner“ wird nicht ersetzt.

## Quellcode

- `swish20.html`: semantische Oberfläche und sichtbarer Spielstand.
- `css/swish20.css`: responsive Darstellung, lokale Schriften, Fokus und reduzierte Animationen.
- `js/swish20-core.js`: Zeitlimit, Timing, Punkte, Schwierigkeit und fehlertoleranter Bestwertspeicher.
- `js/swish20-ui.js`: Canvas-Court, Wurfanimationen, Eingaben und Browser-Anbindung.
- `fonts/*-OFL.txt`: Lizenzen der eingebetteten Schriftarten.

Keine Installation erforderlich. Optional lokal über HTTP starten:

```sh
python3 -m http.server 8080 --bind 127.0.0.1
```

Danach `http://127.0.0.1:8080/swish20.html` öffnen. Ohne HTTP lässt sich die gebündelte `NBC-SWISH20.html` direkt öffnen.

## Tests und Einzeldatei bauen

```sh
node --test tests/swish20-core.test.cjs
python3 tools/build_swish20.py
```

Die Engine verwendet eine absolute Rundendauer statt einer Bildanzahl; eine langsame Bildrate verlängert eine Runde nicht. Würfe während des kurzen Wurf-Cooldowns werden ignoriert. Bestwerte sind bewusst nur persönliche Werte, keine manipulationssichere Online-Rangliste.
