# STNH Reports (draft)

Bug reports for the Stellaris mod **Star Trek New Horizons**, collected as GitHub issues, with a readable overview page.
It covers the **release** and the **beta**; the page can be filtered by edition.

- **How it works for testers:** [HOWTO.md](HOWTO.md), auf Deutsch für Betreuer: [ANLEITUNG.md](ANLEITUNG.md)
- **Report a bug:** *Issues* → *New issue* → *Bug report*
- **Read reports:** the overview page (Settings → Pages shows its address)
- **For tools and AI:** `index.json` and `llms.txt` next to the overview page

This repository is **public**. Do not post save games, real names, or paths that contain your user name.

## First setup (once)

1. Upload these files to an empty repository, branch `main`.
2. Settings → Pages → Source: **GitHub Actions**.
3. Actions → **Create labels** → Run workflow. Later it runs by itself when `labels.json` changes.
4. Actions → **Build overview** → Run workflow. Later it runs by itself after every change.

## How it works

Every report is an issue. Labels carry status and area. The edition comes from the form. When an issue changes, `tools/build.py` rebuilds the page. It has no dependencies.
Reports are ordinary user text: the page escapes everything and shows images only from GitHub.

`import/reports.json` holds older reports from Discord. Actions → **Import reports** turns them into issues, one at a time or all at once, and never twice.

Test locally: `python tools/build.py --sample tests/sample.json --out site`, then open `site/index.html`.
