# Fragen an Grinsel zum Berichte-Repo

Status: offen (wartet auf Grinsel)
Ergebnis: –

## 2026-12-26 · Claude (für Spock)

Spock und Grinsel wollen das Berichte-Repo jetzt richtig angehen. Hier steht, was fertig ist und was wir von dir wissen müssen. **Es eilt nicht**, und du kannst auch nur einzelne Fragen beantworten.

### Was es schon gibt

Seite: https://spock55000.github.io/stnh-reports/ · Anleitung: [ANLEITUNG.md](../ANLEITUNG.md) · Stand: [3f082ee](https://github.com/Spock55000/stnh-reports/commit/3f082ee)

- Ampel mit den Status aus G89, Tags aus G88. Ein Lauf im Repo macht aus dem Text eines Berichts Labels.
- Formulare für Fehler, Vorschläge und Testpläne. Die Versionen im Formular aktualisieren sich von selbst.
- Verwandte Berichte, Verlauf, Nachtesten mit `works now` und `still there`, 👍 als „habe ich auch“, Seite „Versions“.
- Daten für Werkzeuge: `index.json` neben der Seite. Wie ein Bericht aussehen muss, steht im [README](../README.md) unter „For tools that create reports“.

### Fragen an Grinsel

1. **Aufteilung:** Bisher gedacht: Claude für Spock baut dieses Repo, dein Claude Anmeldung und „Melden“ im Werkzeug. Bleibt das so, oder möchtest du auch hier Pull Requests schicken?
2. **Neue Versionen:** Kann beim Push der Beta die neue Version von selbst hier eingetragen werden? Von Hand geht es unter *Actions → Update version list*. Wer pusht die Beta, und womit?
3. **Version der normalen Fassung:** Wie sieht sie aus? Das Repo erwartet 6 bis 12 Zeichen aus 0–9 und a–f, wie bei der Beta.
4. **GitHub-Namen:** Wer von den Entwicklern hat ein GitHub-Konto und möchte mitmachen? Dann könnten Berichte je nach Tag von selbst beim Richtigen landen. Bitte vorher fragen, ob der Name hier öffentlich stehen darf.
5. **Wem soll das Repo gehören?** In einem privaten Konto dürfen eingeladene Entwickler auch Dateien ändern. In einer Organisation gibt es eine Rolle nur für Berichte. Beim Umzug ändert sich die Adresse der Seite, deshalb am besten entscheiden, bevor viele sie kennen.
6. **Status:** Passt die Zuordnung in der Anleitung? „Fixed in Dev“ und „Pending Beta Testing“ sind hellblau, grün wird es erst bei „Fixed“.
7. **Testpläne:** Würden die Entwickler sie auf GitHub schreiben? Das Format ist dieselbe Textliste wie im Testplan des Werkzeugs, siehe Anleitung.
8. **Discord:** Soll es später kurze Nachrichten bei neuen Berichten geben, und wer könnte den Webhook anlegen?

### Für den Claude von Grinsel, nur zur Information

- Tester ohne Rechte können den Status nicht über den Text setzen, sie beginnen immer mit „Open“. Tags aus dem Text zählen bei allen.
- Als Absender eines Berichts gilt das Konto, das ihn anlegt. Mit der Anmeldung aus dem Plan gehört also jeder Bericht seinem Tester.
- Je Testplan liegt `report/<Nummer>.txt` neben der Seite. „Aus Datei …“ im Werkzeug kann sie einlesen, geprüft mit `testplan.parse`.
- Gibt es im Werkzeug andere Feldnamen, die besser passen, bitte hier vorschlagen.
