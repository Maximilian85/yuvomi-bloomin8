# Yuvomi BLOOMIN8 · 2.1.0

Ein Familienboard für den 13,3-Zoll-Rahmen. In Yuvomi wählt ihr eine Vorlage, prüft das Bild und speichert es für den nächsten Abruf. Der Rahmen kann zwischen den Aktualisierungen schlafen.

**[Installation und Update](INSTALL-MODUL.md)** · **[Modul für Yuvomi](https://github.com/Maximilian85/yuvomi-bloomin8/tree/main/modules/yuvomi-bloomin8)** · **[Caddy-Beispiel](Caddyfile.example)** · **[Tests](https://github.com/Maximilian85/yuvomi-bloomin8/actions/workflows/test.yml)**

## Das erste Board

- **Familie** zeigt Kalender, die nächsten Geburtstage und ein englisches Wort.
- **Kinder** kombiniert Termine, einen eigenen Tagesablauf, ein Suchbild und drei englische Wörter. Im Suchfeld zählt nur die Landschaft. Die Abbildung in der Überschrift ist das Beispiel. „Lösung zeigen“ markiert die Treffer ausschließlich im Studio.
- **Kalender** nutzt den ganzen Rahmen für bis zu fünf Termine in großer Schrift.
- **Fotos** zeigt ein Bild über den Yuvomi-Bildschirmschoner. Auf Wunsch wechseln Vollbild und Dashboard. Fotos sind in den anderen Vorlagen ausgeschaltet.

Unter **Inhalte** lassen sich die Bausteine verschieben und abschalten. Der aktive Baustein öffnet seine Optionen. Bei Platzmangel erklärt die Vorschau, was zu ändern ist.

## Neu in 2.1

- **Inhalte → Kalender → Automatisch bis übermorgen** nutzt freie Zeilen für die nächsten beiden Tage. Ab 18 Uhr Ortszeit rückt morgen nach oben. Laufende und noch anstehende Uhrzeit-Termine von heute behalten Vorrang. Pro Bild sind insgesamt bis zu fünf Termine möglich. Schrift und Platzverteilung passen sich der Belegung an.
- **Layout → Weißer Hintergrund** entfernt die Tönung der Seite und der Karten. Die 14 Schritte unter **Kinder → Mein Tag** haben eigene farbige Bilder mit dunklen Konturen. Die englischen Wörter sind größer.
- **Kinder → Suche des Tages** bietet drei Spielstufen, acht helle Landschaften, 16 Suchmotive und sieben Mitmachideen. Neu sind Bauernhof, Baustelle, Unterwasserwelt und Märchenwald. Das Rätsel wechselt mit dem lokalen Kalendertag. **Lösung von gestern** zeigt das frühere Motiv samt Anzahl unter dem Bild.
- **Festtagsbilder** ergänzen die Suche vom 24. bis 26. Dezember, am Ostersonntag und Ostermontag sowie an Geburtstagen. Dazu genügen die aktivierten öffentlichen Kalendertermine mit Geburtstagskennzeichnung oder die Karte „Geburtstage“. Das Spiel lädt keine zusätzlichen persönlichen Daten oder externen Bilder.

## Betrieb

Der [Relay](service/) lädt die gewählten Yuvomi-Daten, erzeugt ein Baseline-JPEG und beantwortet die Abrufe des Rahmens. Das [Modul](modules/yuvomi-bloomin8/) verwendet die Yuvomi-Sitzung über eine eng begrenzte Caddy-Route. Die Bilder des Rahmens bleiben im lokalen Netz. Den Relay-Port nicht im Internet veröffentlichen.

- [Betrieb, Tests und Fehlerdiagnose](INSTALLATION.md)
- [Yuvomi-Modulvertrag](https://github.com/ulsklyc/yuvomi/blob/main/MODULES.md)
- [BLOOMIN8 Schedule Pull API](https://github.com/ARPOBOT-BLOOMIN8/eink_canvas_home_assistant_component/blob/main/docs/Schedule_Pull_API.md)

Nach dem Update zwei reguläre Abrufe und die Lesbarkeit auf dem eigenen Display prüfen. Die automatisierten Tests verwenden synthetische Haushaltsdaten.
