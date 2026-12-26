"""The page "New report" (new.html, see new.js). names.json has the empires and maps of the release that a player can choose."""
from __future__ import annotations

import html
import json

CSS = """fieldset{border:0;padding:0;margin:0;min-width:0}#form label.f{display:block;margin:12px 0}#form label.f>span,#form .cap{display:block;font-weight:600;margin-bottom:4px}#form .f input,#form .f select,#form .f textarea{width:100%}textarea{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--fg);min-height:96px;resize:vertical}
.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:0 16px}.picks{display:flex;flex-wrap:wrap;gap:8px 18px}.picks label{display:flex;align-items:center;gap:6px}#same{border-left:6px solid var(--acc)}"""


def page(versions: dict, repo: str, T, tags: list[str], root, offered: list[str]) -> str:
    esc = lambda s: html.escape(s, quote=True)
    names = json.loads((root / "names.json").read_text(encoding="utf-8"))
    choices = lambda values: "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in values)
    listed = lambda i, values: f'<datalist id="{i}">{choices(values)}</datalist>'
    line = lambda name, more="": f'<label class="f">{T(name)}<input type="text" name="{esc(name)}" autocomplete="off" {more}></label>'
    area = lambda name, more="": f'<label class="f">{T(name)}<textarea name="{esc(name)}" {more}></textarea></label>'
    pick = lambda name, values: f'<label class="f">{T(name)}<select name="{esc(name)}"><option value=""></option>{choices(values)}</select></label>'
    return f'''<h1>{T("New report")}</h1><p class="mut">{T("This page is being tried out. It sends nothing itself: at the end GitHub opens with the finished text, and you create the report there.")}</p>
<form id="form" data-repo="{esc(repo)}"><section><div class="picks"><label><input type="radio" name="kind" value="bug" checked>{T("Bug")}</label><label><input type="radio" name="kind" value="suggestion">{T("Suggestion")}</label></div>
<div class="two"><label class="f">{T("Mod version")}<select name="version">{choices(offered)}</select></label><fieldset id="other" hidden disabled><label class="f">{T("Other mod version")}<input type="text" name="Other mod version" autocomplete="off" required></label></fieldset>{line("Stellaris version", f'list="games" value="{esc((versions.get("game") or [""])[0])}"')}</div>
<label class="f">{T("Title")}<input type="text" name="title" maxlength="150" autocomplete="off" required></label></section>
<section id="same" hidden><h2>{T("Is it one of these?")}</h2><ul class="short" id="like"></ul><p class="mut">{T("Then please open it and give it a 👍 or write a note there.")}</p></section>
<fieldset data-for="bug"><section><span class="cap">{T("Tags")}</span><div class="picks">{"".join(f'<label><input type="checkbox" name="Tags" value="{esc(t)}">{esc(t)}</label>' for t in tags)}</div>
<p id="crash" hidden>{T("With a crash we need your crash folder. Get it ready here, you can add it on GitHub:")} <a href="files.html" target="_blank">{T("Files for your report")}</a></p>
{area("Summary", "required")}{area("Problem", 'required placeholder="1. &#10;2. &#10;3. "')}{line("What / Where", 'placeholder="STH_borg.12"')}<div class="two">{line("Empire", 'list="empires"')}{line("Map", 'list="maps"')}{line("Year", 'inputmode="numeric"')}</div>
<details><summary>{T("More details")}</summary><div class="two">{pick("Game mode", ("Singleplayer", "Multiplayer"))}{pick("OS", ("Windows", "Linux", "macOS"))}{pick("Store", ("Steam", "GOG", "Microsoft Store / Game Pass", "other"))}{pick("Save game", ("not available", "from the start", "from the end", "from the start and the end"))}{line("Recent action")}{line("Recent event")}</div>{area("Cause")}{area("Suggested fix")}</details></section></fieldset>
<fieldset data-for="suggestion" hidden disabled><section>{area("Now")}{area("Suggestion", "required")}{area("Why")}</section></fieldset>
<p><button class="big">{T("Continue")}</button> <button type="button" class="plain" id="clear">{T("Empty the form")}</button></p>
<section id="ready" role="status" hidden><p id="note"></p><p><a class="big" id="go" target="_blank" rel="noopener">{T("Open on GitHub")}</a></p><p class="mut">{T("Add pictures and files there, then click <b>Create</b>.")}</p></section></form>
{listed("games", versions.get("game", []))}{listed("empires", names["empires"])}{listed("maps", names["maps"])}<script src="new.js"></script>'''
