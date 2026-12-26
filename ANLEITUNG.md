# Kurzanleitung für Betreuer

## So hängt alles zusammen

- **Issues** sind die Berichte. Dort wird gemeldet, gefragt und der Status geändert.
- **Die Webseite** zeigt dieselben Berichte übersichtlich an. Sie baut sich nach jeder Änderung von selbst neu, das dauert ein bis zwei Minuten. Auf der Seite selbst ändert man nichts.
- **Fork** braucht man nur, um die Seite oder diese Anleitung zu ändern.

## Neuer Bericht

Wie jemand meldet, steht in [HOWTO.md](HOWTO.md). Diesen Link kannst du Testern schicken:
`https://github.com/Spock55000/stnh-reports/blob/main/HOWTO.md`

## Ampel und Status

| Ampel | Status auf GitHub | Im Werkzeug |
|---|---|---|
| ● dunkelorange, neu | open | gemeldet |
| ◉ gelb, gesehen | seen | – |
| ◉ gelb, gesehen | confirmed | bestätigt |
| ? dunkelblau, Frage offen | question | – |
| → hellblau, in Bearbeitung | to be fixed | angenommen |
| → hellblau, in Bearbeitung | fixed in dev | in Entwicklung behoben |
| → hellblau, in Bearbeitung | pending beta testing | bitte nachtesten |
| ✓ grün, gelöst | fixed | behoben |
| ✗ weinrot, zurückgewiesen | working as intended | so gewollt |
| ✗ weinrot, zurückgewiesen | user error | Bedienfehler |
| ✗ weinrot, zurückgewiesen | rejected | abgelehnt |
| = grau, doppelt | duplicate | – |

**Mit der Maus:** Bericht unter **Issues** öffnen, rechts bei **Labels** auf das Zahnrad, den neuen Status anklicken. Der alte verschwindet von selbst. Bei Grün, Rot und Grau wird der Bericht auch von selbst geschlossen.

**Mit einem Kommentar:** je eine eigene Zeile, das geht nur mit Rechten im Repo.

```
Status: To be Fixed
Fixed in: 7e555e79
```

`Fixed in:` allein genügt für „gelöst“. Die Version oder der Push steht dann mit dem Datum auf der Seite.

**Von selbst:** Antwortet ein Entwickler auf einen neuen Bericht, wird er gelb. Das gilt nicht für den Besitzer des Repos und nicht für den, der den Bericht geschrieben hat.

## Notizen

Notizen sind die Kommentare unter dem Bericht. Sie stehen auch auf der Seite. **Alles ist öffentlich.**

## Tags

Es sind dieselben wie im Werkzeug und im Forum. Der Tester wählt sie im Formular, daraus werden von selbst Labels. Ändern kann man sie rechts bei **Labels**. Die Liste aller Tags und Status steht in `labels.json`.

## Versionen im Formular

Die Liste aktualisiert sich jede Nacht von selbst. Übernommen werden nur Versionen aus Berichten vom Team oder aus Berichten, die schon jemand angesehen hat. Von Hand geht es in `versions.json`, neue Einträge kommen nach vorn. Falsche gehören dort unter `never`.
Weil der Lauf dabei selbst ins Repo schreibt, in Fork vor dem Ändern immer erst **Pull**.

## Wer darf was?

- Melden und kommentieren darf jeder mit einem GitHub-Konto.
- Status und Tags ändern dürfen nur eingeladene Leute: **Settings → Collaborators → Add people**.

## Ältere Berichte aus Discord einspielen

**Actions → Import reports → Run workflow**. Die Zahl sagt, wie viele neue Berichte angelegt werden, `0` heißt alle. Doppelt wird nichts angelegt.

## Wenn die Seite nicht stimmt

**Actions → Build overview → Run workflow**. Stimmen Labels nicht, dort auf **Set labels** sehen. Bleibt der Lauf rot, darauf klicken und die Meldung ansehen.
