# Yuvomi BLOOMIN8 · 2.0.0-rc.1

Ein Familienboard für den 13,3-Zoll-Rahmen. In Yuvomi wählt ihr eine Vorlage, prüft das Bild und speichert es für den nächsten Abruf. Der Rahmen kann zwischen den Aktualisierungen schlafen.

**[Installation und Update](INSTALL-MODUL.md)** · **[Modul für Yuvomi](https://github.com/Maximilian85/yuvomi-bloomin8/tree/main/modules/yuvomi-bloomin8)** · **[Caddy-Beispiel](Caddyfile.example)** · **[Tests](https://github.com/Maximilian85/yuvomi-bloomin8/actions/workflows/test.yml)**

## Das erste Board

- **Familie** zeigt Kalender, die nächsten Geburtstage und ein englisches Wort. Freie Kalenderzeilen können Termine von morgen zeigen.
- **Kinder** kombiniert Termine, einen eigenen Tagesablauf, ein Suchbild und drei englische Wörter. Im Suchfeld zählt nur die Landschaft. Die Abbildung in der Überschrift ist das Beispiel. „Lösung zeigen“ markiert die Treffer ausschließlich im Studio.
- **Kalender** nutzt den ganzen Rahmen für bis zu fünf Termine in großer Schrift.
- **Fotos** zeigt ein Bild über den Yuvomi-Bildschirmschoner. Auf Wunsch wechseln Vollbild und Dashboard. Fotos sind in den anderen Vorlagen ausgeschaltet.

Unter **Inhalte** lassen sich die Bausteine verschieben und abschalten. Der aktive Baustein öffnet seine Optionen. Bei Platzmangel erklärt die Vorschau, was zu ändern ist. Unter **Kinder** gibt es drei Spielstufen, vier Landschaften, zwölf Suchmotive und sieben Mitmachideen. Das Rätsel wechselt mit dem lokalen Kalendertag. Figuren, die englischen Wörter und die Bilderfolge funktionieren auch ohne externe Bilderdienste.

## Betrieb

Der [Relay](service/) lädt die gewählten Yuvomi-Daten, erzeugt ein Baseline-JPEG und beantwortet die Abrufe des Rahmens. Das [Modul](modules/yuvomi-bloomin8/) verwendet die Yuvomi-Sitzung über eine eng begrenzte Caddy-Route. Die Bilder des Rahmens bleiben im lokalen Netz. Den Relay-Port nicht im Internet veröffentlichen.

- [Betrieb, Tests und Fehlerdiagnose](INSTALLATION.md)
- [Yuvomi-Modulvertrag](https://github.com/ulsklyc/yuvomi/blob/main/MODULES.md)
- [BLOOMIN8 Schedule Pull API](https://github.com/ARPOBOT-BLOOMIN8/eink_canvas_home_assistant_component/blob/main/docs/Schedule_Pull_API.md)

Dieser Release-Kandidat benötigt vor dem dauerhaften Einsatz eine Abnahme mit der eigenen Yuvomi-Version und Rahmen-Firmware. Die automatisierten Tests verwenden synthetische Haushaltsdaten.
