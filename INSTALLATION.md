# Betrieb und Diagnose

**[Anleitung für Arcane, Caddy und Yuvomi](INSTALL-MODUL.md)**

## Rahmen

Einen bereits laufenden Rahmen weiter mit seiner bestehenden LAN-Adresse abrufen lassen. Bei einer Erstinstallation im lokalen Gerätemenü Schedule Pull einrichten. Als Upstream die Basisadresse des Relay ohne Pfad angeben, denselben langen Token wie im Stack verwenden und einen zukünftigen ersten Abruf wählen.

Der Relay antwortet auf `/eink_pull` mit einer UTC-Zeit und einem individuellen Bildnamen. Während der Nachtpause gilt HTTP 200 mit `status: 204` im JSON. Standardmäßig sind 30 Minuten Abstand und eine Pause von 21 bis 6 Uhr eingerichtet. Die Stack-Variablen `EINK_INTERVAL_MINUTES`, `EINK_NIGHT_START` und `EINK_NIGHT_END` liefern Startwerte. Gespeicherte Einstellungen im Modul gehen vor. Ein bereits schlafendes Gerät erfährt die nächste Änderung bei seinem nächsten Abruf.

Die Übertragung nutzt RGB-Baseline-JPEG mit 1200 × 1600 Pixeln und fester Länge. Im Querformat dreht der Relay das 1600 × 1200 große Bild vor dem Speichern um 90 Grad im Uhrzeigersinn. Der Bildname endet dann auf `_L.jpg`, im Hochformat auf `_P.jpg`. Die Vorschau im Studio zeigt beide Varianten aufrecht.

Jeder Abruf erhält einen neuen, für maximal 15 Minuten gültigen Bildpfad. Im Standardmodus prüft der Relay zusätzlich die Signatur. Bei älterer Firmware kann `EINK_CLEAN_IMAGE_URL=true` erforderlich sein. Hier berechtigt bereits die gesamte temporäre Adresse zum Lesen. Niemals Bildadressen oder Geräte-Tokens veröffentlichen. Beim Neustart verfallen ausstehende Adressen. Das Gerät erhält beim nächsten Abruf eine neue Adresse.

## Modul

Der Browser sendet seine Yuvomi-Sitzung über denselben HTTPS-Host. Der Relay prüft die Sitzung bei Yuvomi vor jeder Anfrage. Nur ein Haushaltsadmin mit aktivem Modulrecht erhält Zugriff. Schreibzugriff erfordert zusätzlich das Modulrecht `write`, die konfigurierte Herkunft, einen sitzungsgebundenen CSRF-Schutz und beim Speichern den aktuellen Einstellungsstand. Das Modul arbeitet mit einer neuen Bildberechnung. Ob der Rahmen das Bild wirklich angezeigt hat, erkennt man an der separaten Rückmeldung, sofern die Firmware sie sendet.

| Symptom | Prüfung |
|---|---|
| „Lokaler Entwurf“ | Relay und Caddy prüfen. Die lokale Skizze zeigt Beispieldaten. |
| 401 nach Anmelden | Yuvomi neu anmelden und den externen Host verwenden. Prüfen, ob Caddy Cookies an den Relay weiterleitet. |
| 403 | Adminrolle, Modulaktivierung, HTTPS-Herkunft und Sitzung prüfen. Nach einem Relay-Neustart das Modul neu öffnen. |
| 409 | Ein anderer Browser hat gespeichert. Entwurf lokal sichern, „Vom Relay neu laden“ und Änderungen abgleichen. |
| 422 | Gültige Werte eingeben, Notiz ergänzen, Foto koppeln oder Inhalte reduzieren. |
| 503 bei Health | Lesbarkeit und gültiges JSON von `/data/dashboard-settings.json` prüfen. Bei Fehlern zuerst sichern und einen funktionierenden Stand wiederherstellen. |
| Ein Widget meldet fehlenden Zugriff | Nur das nötige Leserecht in Yuvomi ergänzen. Nach einem Tokenwechsel den Relay mit der neuen Umgebung neu erstellen. |
| Fehlendes Foto | Eigenes Display, Bildschirmschoner, Album und Berechtigung in Yuvomi prüfen. Im Vollbildmodus erscheint bei Fehlern das Dashboard. |
| Altes Bild | Unter Rahmen den nächsten Abruf prüfen. Im Log sollten SHOW und danach eine Bildübertragung erscheinen. PAUSE bedeutet Nachtpause. |
| Nach dem Update fehlen Dateien | Aus dem richtigen Commit neu bauen. Das Image prüft beim Build den Import und rendert eine Kinderansicht. |

Persönliche Daten im LAN schützen. Den Yuvomi-Token unter einem passenden Konto mit minimalen Rechten anlegen. Das Board filtert Termine und Aufgaben mit explizit eingeschränkter Sichtbarkeit heraus. Auf älteren Servern ohne Sichtbarkeitsfeld entscheidet die Sicht des Token-Inhabers. Vor dem Aufhängen die tatsächlich gezeigten Daten prüfen. Das Modul speichert Entwürfe nur auf Wunsch im Browser, einschließlich der Notiz. Das Volume und seine Sicherungen enthalten bei Nutzung der Fotofunktion ein Gerätegeheimnis.

Die Auswahl für ein Tagesfoto wird nur im Arbeitsspeicher gehalten. Nach einem Neustart kann Yuvomi ein anderes Bild liefern. Der Wechsel zwischen Dashboard und Foto richtet sich nach lokalen Zeitfenstern ab Mitternacht. Für einen regelmäßigen Wechsel ein Vielfaches des Abrufabstands einstellen. Kalender und Zusatzdaten werden bis zu einer Minute zwischengespeichert.

## Kalender und Tagesrätsel

Bei aktivierter Automatik fragt der Relay die drei lokalen Kalendertage parallel über die vorhandene Yuvomi-Verbindung ab. Bei einem Fehler an einem Folgetag bleibt die übrige Ansicht erhalten. Die Vorschau benennt die betroffene Quelle. Mehrtägige Termine werden anhand ihrer ID und ihres Beginns beziehungsweise ihrer Wiederholungskennung nur einmal angezeigt.

Die Datei `game-days.json` neben den Einstellungen enthält höchstens zwei lokale Datumswerte und die zuletzt ausgelieferte Spielstufe je Tag. Eine Vorschau oder ein Vollbildfoto ändert sie nicht. Fehlt ein Eintrag für gestern, berechnet der Relay das gestrige Rätsel mit der aktuellen Spielstufe. Bei einem Stufenwechsel kann die Vortagslösung dann abweichen. Beide Zusatzanzeigen lassen sich unter **Kinder → Suche des Tages** abschalten.

## Tests

Python 3.12, DejaVu Sans und Noto Color Emoji installieren. In einem lokalen virtuellen Python-Umfeld im Projektordner ausführen.

```sh
python -m pip install pillow==13.0.0
python -m unittest discover -s tests -v
python -m pip install playwright==1.62.0
python -m playwright install chromium
python tests/browser_smoke.py
docker build -t yuvomi-bloomin8:test ./service
```

Der [Workflow](.github/workflows/test.yml) prüft zusätzlich beide Compose-Dateien, die Caddy-Vorlage und den Geräteabruf über den laufenden Testcontainer. Yuvomi wird über einen lokalen HTTP-Testserver mit synthetischen Daten abgebildet. Der Test erzeugt keine Kopplung in einem echten Haushalt.
