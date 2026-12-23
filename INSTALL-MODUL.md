# BLOOMIN8 einrichten oder aktualisieren

## Kurzupdate von 2.0 auf 2.1

1. Das Datenvolume sichern. In Arcane den **bestehenden** Git-Stack aktualisieren, das Image neu bauen und den Container neu erstellen. Die bisherigen Variablen, das Volume, die Caddy-Regeln und die Bindung des Rahmens bleiben erhalten.
2. Sobald `/health` erfolgreich antwortet, das [Modul](https://github.com/Maximilian85/yuvomi-bloomin8/tree/main/modules/yuvomi-bloomin8) in Yuvomi ersetzen, **2.1.0** aktivieren und die Seite neu laden.
3. Die gespeicherte Kinderansicht erhält die automatische Kalenderansicht direkt. Die Vorlage muss dafür nicht erneut ausgewählt werden. Bestehende andere Vorlagen behalten ihre bisherige Tagesauswahl. Bei Bedarf unter **Inhalte → Kalender** die Automatik ändern oder unter **Layout** den weißen Hintergrund einschalten.
4. Die Vorschau prüfen. Geänderte Einstellungen mit **Für Rahmen speichern** bestätigen. Der nächste Abruf außerhalb der Nachtpause übernimmt das Bild.

## 1. Bestehende Installation sichern

Für das Update den vorhandenen Stack und seinen Projektnamen beibehalten. Das Volume `dashboard-settings` sichern, den bisher verwendeten Git-Stand sowie die Umgebungsvariablen privat festhalten. Einen zweiten Relay auf Port 8088 braucht es nicht. Der Rahmen behält seine funktionierende Upstream-Adresse, das Abrufprotokoll und seinen Token.

Die bisherigen sechs Renderer-Einstellungen bleiben erhalten. Fehlende Felder bekommen Standardwerte. Beim ersten Speichern schreibt der Relay das erweiterte Format. Alte Browserentwürfe lassen sich unter **Layout → Entwürfe auf diesem Gerät** ausdrücklich übernehmen. Die automatische Platzaufteilung ersetzt die alten, rein lokalen Angaben zu Kachelbreite und -höhe.

## 2. Relay in Arcane

Im bestehenden Git-Stack die Quelle `https://github.com/Maximilian85/yuvomi-bloomin8.git` und [compose.arcane.yml](compose.arcane.yml) verwenden. Für einen reproduzierbaren Stand kann der geprüfte Commit anstelle von `main` ausgecheckt werden. Der Build erfolgt aus `./service`. Wer bisher [compose.eink.yml](compose.eink.yml) verwendet, bleibt beim bisherigen Volume `bloomin8-data` und setzt jetzt auch die beiden Yuvomi-Variablen.

| Variable | Wert oder Zweck |
|---|---|
| `YUVOMI_URL` | Intern aus dem Container erreichbare Yuvomi-Basisadresse, etwa `http://yuvomi:3000` im gemeinsamen Docker-Netz. Bei getrennten Netzen die erreichbare NAS-Adresse mit Yuvomi-Port verwenden. |
| `YUVOMI_API_TOKEN` | Lesender Token aus Yuvomi → Einstellungen → Haushalt → API-Zugriff. Zum Start reicht `calendar:read`. |
| `EINK_PULL_TOKEN` | Derselbe geheime Wert wie im Rahmen, mindestens 24 Zeichen. |
| `EINK_PUBLIC_URL` | Die vom Rahmen im WLAN erreichbare Relay-Adresse, etwa `http://synology.lan:8088`. |
| `EINK_UI_ORIGIN` | Exakte öffentliche HTTPS-Adresse von Yuvomi ohne Pfad, etwa `https://household.example.org`. Leer deaktiviert die Studio-API. |
| `EINK_CLEAN_IMAGE_URL` | Bisherigen Wert beibehalten. Bei `true` erhält die Firmware eine temporäre Bildadresse ohne Query-Parameter. |
| `EINK_DEVICE_ID` | Optionaler Filter für diesen Rahmen. |
| `TZ` | Standard `Europe/Berlin`. Der Kalendertag und die Nachtpause folgen dieser Zone. |
| `EINK_SETTINGS_TOKEN` | Nur für den separaten LAN-Zugang. Ohne Bedarf leer lassen. |

**Image neu bauen und Container neu erstellen.** Die Einstellungen liegen im Volume unter `/data`. Unter `http://synology.lan:8088/health` muss der Dienst `{"ok": true}` melden. Den Hostnamen durch die lokale Adresse ersetzen. In der Firewall den Zugriff auf den Rahmen, den Caddy-Host und bei Bedarf lokale Verwaltungsgeräte begrenzen.

## 3. Caddy vor Yuvomi

Caddy muss den Relay über das private Netz oder Tailscale erreichen. Im bestehenden Yuvomi-Siteblock diese Regeln vor dem allgemeinen `handle` einfügen. `synology.internal` durch den aus Caddy erreichbaren Host ersetzen. Die vorhandene Datenschutzseite und die Weiterleitung an Yuvomi bleiben erhalten.

```caddyfile
@bloomin8 path /api/extensions/yuvomi-bloomin8/settings /api/extensions/yuvomi-bloomin8/preview /api/extensions/yuvomi-bloomin8/display
handle @bloomin8 {
    request_body {
        max_size 8KB
    }
    reverse_proxy synology.internal:8088
}
```

Der vollständige Pfad muss beim Relay ankommen. `handle_path` würde das Präfix entfernen. [Beispiel mit Datenschutzseite](Caddyfile.example). Nur diese drei Routen weiterleiten. `/images/`, `/eink_pull`, `/eink_signal`, `/dashboard-settings`, `/diagnostics` und `/health` bleiben im LAN.

Für eine normale Caddy-Installation mit der Datei unter `/etc/caddy/Caddyfile` die bestehende Konfiguration sichern, bearbeiten, danach prüfen und neu laden.

```sh
sudo caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile &&
sudo caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
```

Von außen ohne Sitzung prüfen. Ersetze den Beispielhost.

```sh
curl -sS -o /dev/null -w '%{http_code}\n' https://household.example.org/api/extensions/yuvomi-bloomin8/settings
```

Erwartet wird HTTP 401. HTML deutet auf eine falsche Weiterleitung, 502 auf einen unerreichbaren Relay. Bei 503 die HTTPS-Adresse, Yuvomi-Verbindung und den Volumestatus prüfen.

## 4. Modul aktualisieren

1. Als Admin **Einstellungen → Module → Eigenes Modul hinzufügen → GitHub** öffnen. Falls diese Funktion fehlt, kann der Betreiber dafür `MODULES_ALLOW_WEB_INSTALL=true` aktivieren und Yuvomi neu starten.
2. [Diesen Ordnerlink](https://github.com/Maximilian85/yuvomi-bloomin8/tree/main/modules/yuvomi-bloomin8) einfügen. Bei vorhandener Web-Installation **Ersetzen** wählen.
3. Unter **Aktive Module** die neue Version ausdrücklich aktivieren und die Seite neu laden. Eine manuelle Installation stattdessen im eigenen Modulordner aktualisieren.
4. **BLOOMIN8 → Layout → Kinder** auswählen. **Lösung zeigen** ein- und ausblenden. Bei funktionierender Verbindung erscheinen die echten Termine und eine aufrechte Vorschau.
5. Mit **Für Rahmen speichern** übernehmen. Der Relay speichert sofort. Der Rahmen meldet sich zum zuletzt vereinbarten Zeitpunkt. Unter **Rahmen → Vom Relay neu laden** stehen dann Akku, Abruf und gegebenenfalls Bestätigung.

## 5. Optionale Daten

| Inhalt | Voraussetzung |
|---|---|
| Kalender und Geburtstage | `calendar:read` |
| Aufgaben | `tasks:read` |
| Wetter mit optionalem Kleidungstipp | `weather:read` und Wetter in Yuvomi einrichten |
| Dienstplan | `schedule:read` für die Schichten in Yuvomi |
| Familiennotiz | Kurzer eigener Text im Relay, bis 120 Zeichen |
| Suchspiel, Tagesablauf und Englisch | Keine zusätzlichen Rechte |
| Fotos | Eigenes gekoppeltes Yuvomi-Display mit freigegebenem Bildschirmschoner |

Für Immich die vorhandene Yuvomi-Anbindung mit einem für den Rahmen geeigneten Album verwenden. Lege in Yuvomi **ein eigenes Display für BLOOMIN8** an. Erlaube diesem Display den Bildschirmschoner und erzeuge einen Einmalcode. Unter **BLOOMIN8 → Rahmen → Immich über Yuvomi** den Code eingeben und erst danach Fotos einschalten. Ein neues Koppeln trennt das bisherige Gerät desselben Displays. Keine Codes eines anderen Wandtabletts verwenden.

Der Relay braucht keinen Immich-Schlüssel. Das Display-Cookie liegt im privaten Datenvolume. Bei Abschaltung die Kopplung im Modul entfernen und das Gerät auch in Yuvomi widerrufen. Unterstützt die installierte Yuvomi-Version die Display-Kopplung noch nicht, bleiben die Vorlagen ohne Foto nutzbar.

## 6. Abnahme und Rückkehr

Zwei automatische Abrufe abwarten. Uhrzeit, Lage und Lesbarkeit am echten Bildschirm prüfen. Die Aufgabe bleibt am selben Kalendertag gleich. Am nächsten Tag muss ein neues Suchmotiv erscheinen. Optional die Nachtpause und den ersten Abruf nach ihrem Ende prüfen.

Zum Rückwechsel die neue Caddy-Regel entfernen, die vorherige Stack-Version mit gesichertem Volume wiederherstellen und die passende frühere Modulversion erneut aktivieren. Vor dem Downgrade das alte Einstellungsformat zurückspielen, weil der ältere Relay neue Schlüssel ablehnt. Keine Volumes löschen. [Mehr zur Diagnose](INSTALLATION.md).
