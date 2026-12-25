# Tatenburg

Aufbau-Strategiespiel fürs Handy, in dem gute Taten statt Geld die Währung sind.
Kleine Ausbauten laufen immer. Der Burgfried und die drei großen Bosse kosten ein
Königssiegel, und das gibt es nur für eine gute Tat.

## Starten

```
npm start      # http://localhost:8080
npm test       # Spielregeln, inklusive simuliertem Durchlauf bis zum Drachen
```

Kein Build, keine Abhängigkeiten. Für Homescreen und Offline-Betrieb müssen die
Dateien auf einem beliebigen statischen HTTPS-Server liegen (z. B. GitHub Pages).

## Auf GitHub Pages stellen

1. Settings → Pages → Source: „Deploy from a branch“, Branch mit dem Spiel, Ordner `/ (root)`, Save.
2. Nach ein, zwei Minuten liegt es unter `https://<konto>.github.io/<repository>/`.
3. Auf dem Handy öffnen und „Zum Home-Bildschirm“ wählen.

Die Seite ist öffentlich, der Spielstand bleibt auf dem Gerät. Bei privaten
Repositories braucht Pages einen bezahlten GitHub-Tarif.

## Aufbau

- `src/data.js`: Taten, Gegner, Preise, Zeiten. Hier wird balanciert.
- `src/game.js`: Regeln ohne Oberfläche.
- `src/turm.js`: Minispiel „Zahlenturm“, die Parodie auf Fake-Werbung.
- `src/art.js`: bindet die Bilder aus `bilder/` ein.
- `tools/origami.py`: zeichnet diese Bilder. Nur nötig, wenn du sie ändern willst.
  Mit Namen aufrufen, um einzelne neu zu zeichnen, z. B. `python3 tools/origami.py mine-3`.
- `src/tiefe.js`: 3D-Effekt des Dioramas (Neigen, Finger, Maus).
- `src/ui.js`: Anzeige und Speichern (`localStorage`, nur auf dem Gerät).
- `sw.js`: Offline-Betrieb.
