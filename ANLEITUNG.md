# Kurzanleitung für Betreuer

## So hängt alles zusammen

- **Issues** sind die Berichte. Dort wird gemeldet, gefragt und der Status geändert.
- **Die Webseite** zeigt dieselben Berichte übersichtlich an. Sie baut sich nach jeder Änderung von selbst neu, das dauert ein bis zwei Minuten. Auf der Seite selbst ändert man nichts.
- **Fork** braucht man nur, um die Seite oder diese Anleitung zu ändern.

## Neuer Bericht

Wie jemand meldet, steht in [HOWTO.md](HOWTO.md). Diesen Link kannst du Testern schicken:
`https://github.com/Spock55000/stnh-reports/blob/main/HOWTO.md`

## Status ändern

1. Bericht unter **Issues** öffnen.
2. Rechts bei **Labels** auf das Zahnrad klicken.
3. Den alten Status abwählen, den neuen anklicken. Es soll immer nur **ein** Status gewählt sein.
4. Bei **fixed**, **rejected** oder **duplicate** unten auf **Close issue** klicken.

Üblicher Weg: **open → confirmed → accepted → fixed**. Fehlt etwas, dazwischen **needs info** und die Frage als Kommentar.

## Wer darf was?

- Melden und kommentieren darf jeder mit einem GitHub-Konto.
- Status ändern und schließen dürfen nur eingeladene Leute: **Settings → Collaborators → Add people**.

## Ältere Berichte aus Discord einspielen

**Actions → Import reports → Run workflow**. Die Zahl sagt, wie viele neue Berichte angelegt werden, `0` heißt alle. Doppelt wird nichts angelegt.

## Wenn die Seite nicht stimmt

**Actions → Build overview → Run workflow**. Bleibt der Lauf rot, darauf klicken und die Meldung ansehen.
