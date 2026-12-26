// Takes names out of save games, logs and crash folders and packs them into one .zip. Everything happens in the browser, nothing is sent
const HEAD = 4e6, LIMIT = 25 * 1024 * 1024;                  // the names stand at the very start; GitHub takes 25 MB
const CRC = Uint32Array.from({length: 256}, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1; return n });
const crc = (b, c = 0) => { c = ~c; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return ~c >>> 0 };
const chars = b => { let s = ""; for (let i = 0; i < b.length; i += 8192) s += String.fromCharCode(...b.subarray(i, i + 8192)); return s };   // one character per byte, so nothing else changes
const bytes = s => Uint8Array.from(s, c => c.charCodeAt(0));
const bad = () => new Error("unknown file");

async function entries(file) {
  const tail = new Uint8Array(await file.slice(Math.max(0, file.size - 65557)).arrayBuffer()), v = new DataView(tail.buffer), out = {};
  let e = tail.length - 22;
  while (e >= 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  if (e < 0) throw bad();
  const from = v.getUint32(e + 16, true), d = new Uint8Array(await file.slice(from, from + v.getUint32(e + 12, true)).arrayBuffer()), w = new DataView(d.buffer);
  for (let p = 0, n = v.getUint16(e + 10, true); n--;) {
    if (w.getUint32(p, true) !== 0x02014b50) throw bad();
    const name = chars(d.subarray(p + 46, p + 46 + w.getUint16(p + 28, true))), x = {flags: w.getUint16(p + 8, true), method: w.getUint16(p + 10, true), crc: w.getUint32(p + 16, true), packed: w.getUint32(p + 20, true), size: w.getUint32(p + 24, true)};
    const at = w.getUint32(p + 42, true), local = new DataView(await file.slice(at, at + 30).arrayBuffer());
    const start = at + 30 + local.getUint16(26, true) + local.getUint16(28, true);
    if (x.flags & 1 || ![0, 8].includes(x.method) || name in out) throw bad();
    out[name] = {...x, data: file.slice(start, start + x.packed)};
    p += 46 + w.getUint16(p + 28, true) + w.getUint16(p + 30, true) + w.getUint16(p + 32, true);
  }
  return out;
}

function rename(text) {                                      // null: the list of players is not complete yet
  const m = /(?:^|\n)player=\s*\{[^]*?\n\}/.exec(text), names = [];
  if (!m) return null;
  const block = m[0].replace(/(\sname=)"((?:[^"\\]|\\.)*)"/g, (_, a, n) => { names.push(new TextDecoder().decode(bytes(n))); return `${a}"Player ${names.length}"` });
  if (!names.length || names.length !== (m[0].match(/\scountry=/g) || []).length) throw bad();
  return {names, text: text.slice(0, m.index) + block + text.slice(m.index + m[0].length)};
}

async function pack(stream) {
  let sum = 0, size = 0;
  const count = new TransformStream({transform(b, c) { sum = crc(b, sum); size += b.length; c.enqueue(b) }});
  const data = await new Response(stream.pipeThrough(count).pipeThrough(new CompressionStream("deflate-raw"))).blob();
  return {method: 8, crc: sum, size, packed: data.size, data};
}

async function repack(x) {
  let head = [], held = 0, names = null;
  const edit = new TransformStream({
    transform(b, c) {
      if (names) return c.enqueue(b);
      head.push(b); held += b.length;
      const all = new Uint8Array(held); let at = 0;
      for (const h of head) { all.set(h, at); at += h.length }
      const got = rename(chars(all));
      if (got) { names = got.names; head = []; c.enqueue(bytes(got.text)) } else if (held > HEAD) throw bad(); else head = [all];
    },
    flush() { if (!names) throw bad() }});
  const entry = await pack((x.method ? x.data.stream().pipeThrough(new DecompressionStream("deflate-raw")) : x.data.stream()).pipeThrough(edit));
  return {names, entry};
}

function zip(files) {
  const parts = [], list = []; let at = 0;
  for (const [name, x] of files) {
    const n = new TextEncoder().encode(name), h = new DataView(new ArrayBuffer(30)), c = new DataView(new ArrayBuffer(46));
    const same = (v, o) => { v.setUint16(o, 20, true); v.setUint16(o + 2, n.length === name.length ? 0 : 0x800, true); v.setUint16(o + 4, x.method, true); v.setUint16(o + 8, 0x21, true); v.setUint32(o + 10, x.crc, true); v.setUint32(o + 14, x.packed, true); v.setUint32(o + 18, x.size, true); v.setUint16(o + 22, n.length, true) };
    h.setUint32(0, 0x04034b50, true); same(h, 4);
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); same(c, 6); c.setUint32(42, at, true);
    parts.push(h.buffer, n, x.data); list.push(c.buffer, n); at += 30 + n.length + x.packed;
  }
  const e = new DataView(new ArrayBuffer(22)), size = list.reduce((s, b) => s + b.byteLength, 0);
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, size, true); e.setUint32(16, at, true);
  return new Blob([...parts, ...list, e.buffer], {type: "application/zip"});
}

async function cleanSave(file) {
  const all = await entries(file);
  if (Object.keys(all).sort().join() !== "gamestate,meta") throw bad();   // nothing unknown goes along
  const {names, entry} = await repack(all.gamestate), data = zip([["gamestate", entry], ["meta", all.meta]]), raw = new Uint8Array(await data.arrayBuffer());
  return {names, entry: {method: 0, crc: crc(raw), size: raw.length, packed: raw.length, data}};
}

const RULES = [
  [/([\\/]Users[\\/]+|(?<![\w.])[\\/]home[\\/]+)(?!(?:Public|Default|All Users|Shared)(?:[\\/]|$))[^\\/:*?"<>|\r\n]{1,64}/gim, "$1<user>"],
  [/\b((?:USERNAME|USERDOMAIN|COMPUTERNAME|HOSTNAME)=)[^\s;]+/g, "$1<user>"],
  [/\b7656119\d{10}\b/g, "<steam id>"],
  [/(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,64}(?:\.[\w-]{1,64})*\.[a-z]{2,}\b/gi, "<mail>"],
  [/(Audio device: )[^\r\n]+/g, "$1<device>"]];              // headphones often carry the name of their owner
const PLAYER = [/^([ \t]*name=)"[^"\r\n]*"/gm, '$1"Player"'];  // only in settings.txt, elsewhere it is a word of the game

async function cleanText(file, name) {
  let rest = "", found = 0;
  const rules = /settings\.txt$/i.test(name) ? [...RULES, PLAYER] : RULES;
  const wash = s => { for (const [rx, to] of rules) s = s.replace(rx, (...m) => { found++; return to.replace("$1", () => m[1]) }); return bytes(s) };
  const edit = new TransformStream({
    transform(b, c) {
      if (b.includes(0)) throw bad();                        // not a plain text
      const s = rest + chars(b), end = s.lastIndexOf("\n") + 1;   // whole lines only, a name could be cut in two
      rest = s.slice(end);
      if (end) c.enqueue(wash(s.slice(0, end)));
    },
    flush(c) { if (rest) c.enqueue(wash(rest)) }});
  return {entry: await pack(file.stream().pipeThrough(edit)), found};
}

function crashFolder(files) {                                // [path, file]; of several crashes only the newest
  const dir = p => p.split("/").slice(0, -1).join("/"), last = p => dir(p).split("/").pop();
  const all = [...new Set(files.filter(([p]) => /\/(exception\.txt|meta\.yml)$/.test(p)).map(([p]) => dir(p)))].sort((a, b) => a < b ? 1 : -1);
  return files.filter(([p]) => all.length && dir(p) === all[0]).map(([p, f]) => [`${last(p)}/${p.split("/").pop()}`, f]);
}

async function clean(files) {                                // [name, file] → what goes into the .zip and what does not
  const list = [], out = [];
  for (const [name, file] of files) {
    const row = {name}; list.push(row);
    try {
      if (/\.sav$/i.test(name)) { const x = await cleanSave(file); row.names = x.names; out.push([name, x.entry]) }
      else if (/\.(log|txt|yml|csv)$/i.test(name)) { const x = await cleanText(file, name); row.found = x.found; out.push([name, x.entry]) }
      else row.left = /\.dmp$/i.test(name) ? "memory" : "unknown";
    } catch (e) { if (typeof console !== "undefined") console.warn(name, e); row.left = "unknown" }
  }
  const main = files.find(([n]) => n.includes("/")) || files.find(([n]) => /\.sav$/i.test(n)) || files[0];
  return {list, blob: out.length ? zip(out) : null, name: main ? main[0].split("/")[0].replace(/\.\w+$/, "") + ".zip" : ""};   // GitHub takes .zip, but not .sav
}

if (typeof document !== "undefined") addEventListener("DOMContentLoaded", () => {
  const $ = i => document.getElementById(i), own = (e, s) => { e.dataset.t = s; e.innerHTML = tr(s); return e }, say = s => own($("state"), s);
  let url = "", turn = 0;
  const line = r => {
    const li = document.createElement("li"), add = s => li.append(own(document.createElement("span"), s));
    li.append(`${r.name}: `);
    if (r.names) li.append(r.names.map((n, i) => `${n} → Player ${i + 1}`).join(", "));
    else if (r.left === "memory") add("left out, it is a copy of the memory and can contain your account");
    else if (r.left) add("left out, this page does not know such files");
    else if (r.found) { add("places replaced"); li.append(` (${r.found})`) }
    else add("nothing to replace");
    return li;
  };
  const go = async () => {
    const mine = ++turn, files = [...$("files").files].map(f => [f.name, f]).concat(crashFolder([...$("folder").files].map(f => [f.webkitRelativePath, f])));
    $("done").hidden = true; $("list").replaceChildren(); URL.revokeObjectURL(url); say("");
    if (!files.length) return $("folder").files.length ? say("This is not a crash folder.") : null;
    say("Working …");
    const got = await clean(files);
    if (mine !== turn) return;
    $("list").replaceChildren(...got.list.map(line));
    if (!got.blob) return say("There is nothing to send.");
    if (got.blob.size > LIMIT) return say("The new file is larger than 25 MB, GitHub does not take it. Please choose fewer files.");
    url = URL.createObjectURL(got.blob);
    $("get").href = url; $("get").download = $("get").textContent = got.name;
    say("Done."); $("done").hidden = false;
  };
  for (const i of ["files", "folder"]) $(i).addEventListener("change", go);
});
if (typeof module !== "undefined") module.exports = {clean, crashFolder};
