#!/usr/bin/env python3
"""本文PDFから、ページをめくって読める「電子書籍HTML」を1ファイルで作る。

使い方:
    python3 tools/make_ebook.py 05_manuscript/build/main.pdf 05_manuscript/build/main_電子書籍.html --title 作品名
    オプション:  --config layout/ebook.ini   --set font_ja=yu_gothic  --set flip_seconds=0.5 （既定値を一時的に上書き）
                 --binding right|left   --no-protect

仕組み:
  ・本文の頁は、PDF から「1文字ごとの位置・大きさ・太さ」を取り出し、HTML の文字として描き直す（行や頁の切れ目はTeXが決めたまま）。
    そのため、読む人が画面で和文・欧文のフォントを自由に変えられる。挿絵・表紙の頁は画像のまま。
  ・既定値（めくりの秒数・フォント・表示・綴じ方など）は layout/ebook.ini に書く。HTML を作るときに中へ組み込まれる。
  ・HTML を開いたあと、画面下の「⚙ 設定」で読者が変えられる（そのブラウザに保存）。「layoutの既定値に戻す」もある。
  ・めくりアニメーションは StPageFlip（MIT, (c) Nodlik）を tools/vendor/ から内蔵。ネット接続は不要。
必要: pdfplumber（なければ頁を画像にして作る＝フォント変更だけ不可）, pdftoppm/pdfinfo（poppler）。
"""
import argparse, base64, configparser, html, json, os, re, subprocess, sys, tempfile, unicodedata
from pathlib import Path

for d in ("/Library/TeX/texbin", "/opt/homebrew/bin", "/usr/local/bin"):
    if os.path.isdir(d) and d not in os.environ["PATH"].split(":"):
        os.environ["PATH"] += ":" + d

HERE = Path(__file__).resolve().parent

HTML = r'''<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>__TITLE__</title>
<style>
  :root { --bg:#26272b; --ui:#e8e6e1; --k:1; --ja:serif; --lat:serif; }
  * { box-sizing:border-box; }
  html,body { margin:0; height:100%; background:var(--bg); color:var(--ui);
    font-family:-apple-system,"Hiragino Sans","Yu Gothic",sans-serif; overflow:hidden;
    user-select:none; -webkit-user-select:none; -webkit-touch-callout:none; }
  #stage { position:absolute; inset:0 0 64px 0; transition:filter .15s; }
  #book { position:absolute; inset:0; }
  #bar { position:absolute; left:0; right:0; bottom:0; height:64px; display:flex; align-items:center; justify-content:center; gap:10px; padding:0 12px; }
  .rtl #bar { flex-direction:row-reverse; }
  button,select,input[type=number] { background:#3a3b41; color:var(--ui); border:1px solid #55565d; border-radius:8px; padding:8px 12px; font-size:14px; cursor:pointer; font-family:inherit; }
  button:hover,select:hover { background:#4a4b52; } button:disabled { opacity:.35; cursor:default; }
  #slider { width:min(30vw,380px); direction:__SLIDERDIR__; accent-color:#c9a86a; }
  #label { min-width:6.5em; text-align:center; font-variant-numeric:tabular-nums; font-size:14px; }
  #hint { position:absolute; top:8px; left:0; right:0; text-align:center; font-size:12px; opacity:.5; pointer-events:none; z-index:3; }
  body.blurred #stage { filter:blur(28px); }
  /* 設定パネル */
  #panel { position:absolute; right:12px; bottom:72px; width:min(340px,calc(100vw - 24px)); background:#303136; border:1px solid #55565d; border-radius:12px;
    padding:14px 16px; z-index:20; display:none; box-shadow:0 10px 40px rgba(0,0,0,.5); font-size:14px; }
  .lk { position:absolute; display:block; cursor:pointer; background:rgba(201,168,106,.0); } .lk:hover { background:rgba(201,168,106,.25); }
  #toc { position:absolute; left:12px; bottom:72px; width:min(320px,calc(100vw - 24px)); max-height:60vh; overflow:auto; background:#303136; border:1px solid #55565d; border-radius:12px; padding:10px 6px; z-index:20; display:none; box-shadow:0 10px 40px rgba(0,0,0,.5); }
  #toc.open { display:block; } #toc h3 { margin:2px 12px 8px; font-size:15px; } #toc a { display:flex; justify-content:space-between; gap:12px; padding:8px 12px; color:var(--ui); text-decoration:none; border-radius:8px; font-size:14px; cursor:pointer; } #toc a:hover { background:#44454b; } #toc a.l1 { padding-left:28px; opacity:.85; }
  #panel .cust { display:none; margin:-4px 0 8px; padding:8px; border:1px dashed #55565d; border-radius:8px; font-size:12px; } #panel .cust.on { display:block; } #panel .cust input[type=text] { width:100%; background:#3a3b41; color:var(--ui); border:1px solid #55565d; border-radius:6px; padding:6px 8px; font-size:13px; margin-bottom:6px; } #panel .cust button { padding:5px 10px; font-size:12px; }
  #panel.open { display:block; } .rtl #panel { right:auto; left:12px; }
  #panel h3 { margin:0 0 10px; font-size:15px; font-weight:600; }
  #panel label { display:flex; align-items:center; justify-content:space-between; gap:10px; margin:9px 0; }
  #panel select,#panel input[type=number] { width:11.5em; padding:6px 8px; font-size:13px; }
  #panel input[type=number] { width:5.5em; } #panel .row2 { display:flex; align-items:center; gap:6px; }
  #panel .btns { display:flex; justify-content:space-between; margin-top:12px; } #panel small { opacity:.6; }
  /* 本文（文字）頁 */
  .pgo { background:#fdfcf8; overflow:hidden; }
  .pg { position:absolute; left:0; top:0; transform-origin:0 0; transform:scale(var(--k)); color:#161616; }
  .pg img { position:absolute; left:0; top:0; width:100%; height:100%; pointer-events:none; }
  .c { position:absolute; width:1em; height:1em; line-height:1; writing-mode:vertical-rl; white-space:pre; font-kerning:none; }
  .c.h { writing-mode:horizontal-tb; width:auto; }
  .c.r { writing-mode:horizontal-tb; transform:rotate(90deg); width:auto; height:auto; text-align:center; }
  .c.j { font-family:var(--ja); } .c.l { font-family:var(--lat); } .c.b { font-weight:700; }
  @media (max-width:700px) { #slider { width:20vw; } #hint { display:none; } button,select { padding:8px 9px; } }
  @media print { body { display:none !important; } }
  img,canvas { -webkit-user-drag:none; }
</style>
</head>
<body>
<div id="stage"><div id="book"></div></div>
<div id="hint">__HINT__</div>
<div id="toc"><h3>目次</h3><div id="toc-list"></div></div>
<div id="panel">
  <h3>設定</h3>
  <label>ページめくりの速さ <span class="row2"><input id="s-flip" type="number" min="0" max="3" step="0.1"> 秒</span></label>
  <small>0 = アニメーションなし（0.3 や 0.5 など自由に指定）</small>
  <label>表示
    <select id="s-view"><option value="auto">自動（横長=見開き／縦長=1ページ）</option><option value="spread">見開き</option><option value="single">1ページ</option></select></label>
  <label>和文フォント <select id="s-ja"></select></label>
  <div class="cust" id="c-ja"><input type="text" id="cn-ja" placeholder="端末にあるフォント名（例: メイリオ）"><button id="cf-ja">フォントファイルを選ぶ…</button> <input type="file" id="cx-ja" accept=".ttf,.otf,.woff,.woff2,.ttc" hidden><br><span>名前の指定は保存されます。ファイルの指定はこのタブを閉じるまで。</span></div>
  <label>欧文フォント <select id="s-lat"></select></label>
  <div class="cust" id="c-lat"><input type="text" id="cn-lat" placeholder="端末にあるフォント名（例: Arial）"><button id="cf-lat">フォントファイルを選ぶ…</button> <input type="file" id="cx-lat" accept=".ttf,.otf,.woff,.woff2,.ttc" hidden></div>
  <small id="s-note"></small>
  <div class="btns"><button id="s-reset">layoutの既定値に戻す</button><button id="s-close">閉じる</button></div>
</div>
<div id="bar">
  <button id="b-toc" title="目次" style="display:none">&#x2630; 目次</button>
  <button id="b-first" title="最初へ">&#x23EE;</button>
  <button id="b-prev" title="前へ">__PREVA__</button>
  <input id="slider" type="range" min="0" max="0" value="0">
  <span id="label"></span>
  <button id="b-next" title="次へ">__NEXTA__</button>
  <button id="b-last" title="最後へ">&#x23ED;</button>
  <button id="b-set" title="設定（フォント・めくりの速さ・表示）">&#x2699; 設定</button>
  <button id="b-fs" title="全画面（F）">&#x26F6;</button>
</div>
<script>
__PAGEFLIP__
</script>
<script>
"use strict";
const DATA = __DATA__;   // {pages:[{t:'i',s:dataURL}|{t:'c',c:[[文字,x,y,大きさ,旗(,w,h)],...]}], pw, ph}
const CONFIG = __CONFIG__; // layout/ebook.ini の内容（既定値とフォント一覧）
const PAGES = DATA.pages, N = PAGES.length, PAGE_W = DATA.pw, PAGE_H = DATA.ph;
const RIGHT = CONFIG.defaults.binding === 'right';
const GUARD = CONFIG.defaults.protect;
const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('slider');
document.body.classList.toggle('rtl', RIGHT);

// ── 設定（既定値 = layout。読者の変更はこのブラウザに保存）──
const D = CONFIG.defaults, KEY = 'ebook-settings:' + (CONFIG.title || '');
let S = Object.assign({}, D);
try { Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
function saveS() { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} }
function sanitize() {
  S.flip_seconds = Math.min(3, Math.max(0, parseFloat(S.flip_seconds))); if (isNaN(S.flip_seconds)) S.flip_seconds = D.flip_seconds;
  if (!['auto', 'spread', 'single'].includes(S.view)) S.view = D.view;
  if (S.font_ja !== 'custom' && !CONFIG.fonts_ja[S.font_ja]) S.font_ja = D.font_ja;
  if (S.font_latin !== 'custom' && !CONFIG.fonts_latin[S.font_latin]) S.font_latin = D.font_latin;
  S.custom_ja = String(S.custom_ja || ''); S.custom_lat = String(S.custom_lat || '');
}
function fillSelect(sel, fonts) { sel.innerHTML = ''; for (const k in fonts) { const o = document.createElement('option'); o.value = k; o.textContent = fonts[k].label; sel.appendChild(o); } }
fillSelect($('s-ja'), CONFIG.fonts_ja); fillSelect($('s-lat'), CONFIG.fonts_latin);
for (const id of ['s-ja', 's-lat']) { const o = document.createElement('option'); o.value = 'custom'; o.textContent = '自分で指定…（端末のフォント名／ファイル）'; $(id).appendChild(o); }
const fileFace = { ja: '', lat: '' };   // 読み込んだフォントファイルの名前（このタブの間だけ）
function quote(n) { return '"' + n.replace(/["\\]/g, '') + '"'; }
function stackFor(kind) {
  const isJa = kind === 'ja', sel = isJa ? S.font_ja : S.font_latin, base = isJa ? CONFIG.fonts_ja[D.font_ja].stack : CONFIG.fonts_latin[D.font_latin].stack;
  if (sel === 'custom') { const names = []; if (fileFace[kind]) names.push(fileFace[kind]); const t = (isJa ? S.custom_ja : S.custom_lat).trim(); if (t) names.push(quote(t)); return names.concat(base ? [base] : []).join(', '); }
  return (isJa ? CONFIG.fonts_ja : CONFIG.fonts_latin)[sel].stack;
}
function applyFonts() {
  const ja = stackFor('ja') || 'serif', la = stackFor('lat');
  document.documentElement.style.setProperty('--ja', ja);
  document.documentElement.style.setProperty('--lat', la ? la + ', ' + ja : ja);
  $('c-ja').classList.toggle('on', S.font_ja === 'custom'); $('c-lat').classList.toggle('on', S.font_latin === 'custom');
}
function syncPanel() { $('cn-ja').value = S.custom_ja; $('cn-lat').value = S.custom_lat; $('s-flip').value = S.flip_seconds; $('s-view').value = S.view; $('s-ja').value = S.font_ja; $('s-lat').value = S.font_latin;
  const hasText = PAGES.some(p => p.t === 'c'); $('s-ja').disabled = $('s-lat').disabled = !hasText;
  $('s-note').textContent = hasText ? '' : '※この本は頁が画像のため、フォントは変更できません'; }

// ── 頁の部品を作る（1回だけ作って使い回す）──
const LATIN = /[ -~ -ɏ‘-”]/;
function makePage(pd) {
  const o = document.createElement('div'); o.className = 'pgo';
  const i = document.createElement('div'); i.className = 'pg'; i.style.width = PAGE_W + 'px'; i.style.height = PAGE_H + 'px';
  if (pd.t === 'i') { const im = document.createElement('img'); im.src = pd.s; im.draggable = false; i.appendChild(im); }
  else {
    const frag = document.createDocumentFragment();
    for (const c of pd.c) {
      const sp = document.createElement('span'), f = c[4] || 0;
      let cls = 'c ' + (LATIN.test(c[0]) ? 'l' : 'j');
      if (f & 1) cls += ' b'; if (f & 2) cls += ' h';
      let css;
      if (f & 4) { cls += ' r'; css = 'left:' + (c[5] / 2 + c[1] - c[6] / 2) + 'px;top:' + (c[6] / 2 + c[2] - c[5] / 2) + 'px;width:' + c[6] + 'px;height:' + c[5] + 'px;line-height:' + c[5] + 'px;font-size:' + c[3] + 'px'; }
      else css = 'left:' + c[1] + 'px;top:' + c[2] + 'px;font-size:' + c[3] + 'px';
      sp.className = cls; sp.style.cssText = css; sp.textContent = c[0]; frag.appendChild(sp);
    }
    i.appendChild(frag);
  }
  for (const L of (pd.l || [])) {   // 頁内リンク（目次の行など）: クリックで該当頁へ
    const a = document.createElement('a'); a.className = 'lk';
    a.style.cssText = 'left:' + L[0] + 'px;top:' + L[1] + 'px;width:' + L[2] + 'px;height:' + L[3] + 'px';
    for (const ev of ['mousedown', 'mouseup', 'touchstart', 'touchend', 'pointerdown', 'pointerup']) a.addEventListener(ev, e => e.stopPropagation());
    a.addEventListener('click', e => { e.stopPropagation(); e.preventDefault(); jump(L[4]); }); i.appendChild(a);
  }
  o.appendChild(i); return o;
}
const els = PAGES.map(makePage);
// 目次（PDFのしおり）: 項目をクリックでその頁へ
(() => { const L = DATA.outline || []; if (!L.length) return; $('b-toc').style.display = '';
  const box = $('toc-list'); for (const it of L) { const a = document.createElement('a'); a.className = 'l' + Math.min(it.l, 1);
    a.innerHTML = '<span></span><span>' + (it.p + 1) + '</span>'; a.firstChild.textContent = it.t; a.onclick = () => { $('toc').classList.remove('open'); jump(it.p); }; box.appendChild(a); }
  $('b-toc').onclick = () => { $('panel').classList.remove('open'); $('toc').classList.toggle('open'); }; })();
const ordered = RIGHT ? els.slice().reverse() : els;      // 右綴じは並びを逆にして渡す（先頭=最終頁）
const idxOfReal = p => RIGHT ? N - 1 - p : p;
const realOfIdx = i => RIGHT ? N - 1 - i : i;

let pf = null, curReal = 0, builtSingle = null;
function wantSingle() { const r = stage.getBoundingClientRect(); return S.view === 'single' || (S.view === 'auto' && r.width / r.height < 1.15); }
function updateScale() {
  const r = stage.getBoundingClientRect(), land = pf && pf.getOrientation() === 'landscape';
  document.documentElement.style.setProperty('--k', Math.min(r.width / ((land ? 2 : 1) * PAGE_W), r.height / PAGE_H));
}
function build() {
  if (pf) { try { curReal = realOfIdx(pf.getCurrentPageIndex()); } catch (e) {} try { pf.destroy(); } catch (e) {} pf = null; }
  stage.innerHTML = '<div id="book"></div>';
  const box = $('book'), r = stage.getBoundingClientRect();
  const single = wantSingle(); builtSingle = single;
  const ms = single ? Math.ceil(r.width / 2) + 1 : (S.view === 'spread' ? 100 : Math.max(100, Math.floor(0.575 * r.height)));
  pf = new St.PageFlip(box, {
    width: Math.round(PAGE_W), height: Math.round(PAGE_H), size: 'stretch',
    minWidth: ms, maxWidth: 4000, minHeight: 100, maxHeight: 6000,
    usePortrait: single || S.view === 'auto', showCover: true, drawShadow: true, maxShadowOpacity: 0.5,
    flippingTime: Math.max(1, Math.round(S.flip_seconds * 1000)),
    mobileScrollSupport: false, swipeDistance: 30, showPageCorners: true, startZIndex: 0, autoSize: true,
    startPage: idxOfReal(Math.min(Math.max(curReal, 0), N - 1))
  });
  pf.loadFromHTML(ordered);
  pf.on('flip', e => update(e.data));
  pf.on('changeOrientation', () => { updateScale(); update(pf.getCurrentPageIndex()); });
  updateScale(); update(pf.getCurrentPageIndex());
}
function update(i) {
  const land = pf.getOrientation() === 'landscape';
  const pages = [i]; if (land && i > 0 && i + 1 < N) pages.push(i + 1);
  const real = pages.map(x => realOfIdx(x) + 1).sort((a, b) => a - b);
  curReal = Math.min(...real) - 1;
  $('label').textContent = (real.length > 1 ? real[0] + '–' + real[1] : real[0]) + ' / ' + N;
  slider.max = N - 1; slider.value = curReal;
  const atStart = real.includes(1), atEnd = real.includes(N);
  $('b-first').disabled = $('b-prev').disabled = atStart; $('b-next').disabled = $('b-last').disabled = atEnd;
}
function jump(p) {
  let i = idxOfReal(Math.max(0, Math.min(N - 1, p)));
  if (pf.getOrientation() === 'landscape' && i > 0 && i % 2 === 0) i -= 1;
  pf.turnToPage(i); update(pf.getCurrentPageIndex());
}
const next = () => RIGHT ? pf.flipPrev() : pf.flipNext();
const prev = () => RIGHT ? pf.flipNext() : pf.flipPrev();
$('b-next').onclick = next; $('b-prev').onclick = prev;
$('b-first').onclick = () => jump(0); $('b-last').onclick = () => jump(N - 1);
slider.oninput = () => jump(+slider.value);
$('b-fs').onclick = () => { if (!document.fullscreenElement) document.documentElement.requestFullscreen?.(); else document.exitFullscreen?.(); };
$('b-set').onclick = () => { $('toc').classList.remove('open'); $('panel').classList.toggle('open'); syncPanel(); };
$('s-close').onclick = () => $('panel').classList.remove('open');
$('s-flip').onchange = () => { S.flip_seconds = $('s-flip').value; sanitize(); saveS(); syncPanel(); build(); };
$('s-view').onchange = () => { S.view = $('s-view').value; saveS(); build(); $('s-view').blur(); };
$('s-ja').onchange = () => { S.font_ja = $('s-ja').value; saveS(); applyFonts(); $('s-ja').blur(); };
$('s-lat').onchange = () => { S.font_latin = $('s-lat').value; saveS(); applyFonts(); $('s-lat').blur(); };
for (const kind of ['ja', 'lat']) {
  $('cn-' + kind).onchange = () => { S['custom_' + kind] = $('cn-' + kind).value; saveS(); applyFonts(); };
  $('cf-' + kind).onclick = () => $('cx-' + kind).click();
  $('cx-' + kind).onchange = async e => { const f = e.target.files[0]; if (!f) return;
    try { const name = 'EbookFont' + kind + Date.now(), ff = new FontFace(name, await f.arrayBuffer()); await ff.load(); document.fonts.add(ff); fileFace[kind] = '"' + name + '"'; applyFonts(); $('cn-' + kind).placeholder = f.name; }
    catch (x) { alert('このフォントファイルは読み込めませんでした'); } };
}
$('s-reset').onclick = () => { S = Object.assign({}, D); try { localStorage.removeItem(KEY); } catch (e) {} sanitize(); applyFonts(); syncPanel(); build(); };
addEventListener('keydown', e => {
  const k = e.key, t = e.target && e.target.tagName;
  if (t === 'SELECT' || t === 'INPUT' && e.target.type === 'number') return;
  if (k === 'ArrowLeft') (RIGHT ? next : prev)(); else if (k === 'ArrowRight') (RIGHT ? prev : next)();
  else if (k === 'PageDown' || k === ' ' || k === 'ArrowDown') next(); else if (k === 'PageUp' || k === 'ArrowUp') prev();
  else if (k === 'Home') jump(0); else if (k === 'End') jump(N - 1); else if (k === 'f' || k === 'F') $('b-fs').click();
  else if (k === 'Escape') { $('panel').classList.remove('open'); $('toc').classList.remove('open'); }
});
let rt = null;
addEventListener('resize', () => { updateScale(); clearTimeout(rt); rt = setTimeout(() => { if (wantSingle() !== builtSingle) build(); updateScale(); }, 150); });

// ── 閲覧の抑止（コピー・保存・印刷・右クリック・ドラッグ・画面切替でぼかす）。完全な防止ではありません。
if (GUARD) {
  ['contextmenu', 'dragstart', 'copy', 'cut', 'selectstart'].forEach(t => addEventListener(t, e => { if (!(e.target && e.target.closest && e.target.closest('#panel'))) e.preventDefault(); }));
  addEventListener('keydown', e => {
    const k = e.key.toLowerCase();
    if ((e.ctrlKey || e.metaKey) && ['s', 'p', 'c', 'a', 'u'].includes(k)) e.preventDefault();
    if (k === 'printscreen') { try { navigator.clipboard.writeText(''); } catch (x) {} document.body.classList.add('blurred'); setTimeout(() => document.body.classList.remove('blurred'), 1500); }
    if (k === 'f12' || ((e.ctrlKey || e.metaKey) && e.shiftKey && ['i', 'j', 'c'].includes(k))) e.preventDefault();
  }, true);
  const blur = on => document.body.classList.toggle('blurred', on);
  addEventListener('blur', () => blur(true)); addEventListener('focus', () => blur(false));
  document.addEventListener('visibilitychange', () => blur(document.hidden));
}
sanitize(); applyFonts(); syncPanel(); build();
__DEMO__
</script>
</body>
</html>
'''

def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

def read_config(path):
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str
    if path and Path(path).exists():
        cp.read(path, encoding="utf-8")
    e = cp["ebook"] if cp.has_section("ebook") else {}
    g = lambda k, d: (e[k].split("#")[0].strip() if k in e else d)
    d = {"flip_seconds": float(g("flip_seconds", "0.3")), "view": g("view", "auto"), "binding": g("binding", "right"),
         "protect": g("protect", "1") in ("1", "true", "yes"), "font_ja": g("font_ja", "hiragino_mincho"),
         "font_latin": g("font_latin", "same"), "image_dpi": int(g("image_dpi", "150")), "image_quality": int(g("image_quality", "80"))}
    def fonts(sec):
        out = {}
        if cp.has_section(sec):
            for k, v in cp[sec].items():
                label, _, stack = v.partition("|")
                out[k] = {"label": label.strip(), "stack": stack.strip()}
        return out
    return {"defaults": d, "fonts_ja": fonts("fonts_ja"), "fonts_latin": fonts("fonts_latin")}

def to_char_record(ch):
    t = ch["text"]
    if not t or t.isspace():
        return None
    if "︐" <= t[0] <= "︟" or "︰" <= t[0] <= "﹏":   # 縦書き用の約物 → ふつうの字（ブラウザが縦書きで字形を選ぶ）
        t = unicodedata.normalize("NFKC", t)
    f = 0
    fn = ch.get("fontname", "")
    if "W6" in fn or "Bold" in fn or "-W7" in fn or "-W8" in fn:
        f |= 1
    m = ch["matrix"]
    rotated = abs(m[1]) > 0.5
    if rotated:
        f |= 4
    elif ord(t[0]) < 0x250 and "Hira" not in fn and "Mincho" not in fn and "Gothic" not in fn:
        f |= 2
    rec = [t, round(ch["x0"], 2), round(ch["top"], 2), round(ch["size"], 2), f]
    if rotated:
        rec += [round(ch["x1"] - ch["x0"], 2), round(ch["bottom"] - ch["top"], 2)]
    return rec

def extract_outline_and_links(src):
    """PDF のしおり（目次）と、頁内リンク（目次の行などをクリックで移動）を取り出す。pypdf が無ければ空。"""
    try:
        from pypdf import PdfReader
        from pypdf.generic import ArrayObject
    except ImportError:
        return [], {}
    r = PdfReader(str(src)); outline = []; links = {}
    def walk(o, lv):
        for it in o:
            if isinstance(it, list): walk(it, lv + 1)
            else:
                try: outline.append({"t": str(it.title), "p": r.get_destination_page_number(it), "l": lv})
                except Exception: pass
    try: walk(r.outline, 0)
    except Exception: pass
    for pi, pg in enumerate(r.pages):
        H = float(pg.mediabox.height); out = []
        for a in (pg.get("/Annots") or []):
            try:
                a = a.get_object()
                if a.get("/Subtype") != "/Link": continue
                d = a.get("/Dest") or ((a.get("/A") or {}).get("/D") if (a.get("/A") or {}).get("/S") == "/GoTo" else None)
                if d is None: continue
                if isinstance(d, ArrayObject): tgt = r.get_page_number(d[0].get_object())
                else:
                    nd = r.named_destinations.get(str(d)); tgt = r.get_destination_page_number(nd) if nd is not None else None
                if tgt is None or tgt < 0: continue
                x0, y0, x1, y1 = [float(v) for v in a["/Rect"]]
                out.append([round(min(x0, x1), 2), round(H - max(y0, y1), 2), round(abs(x1 - x0), 2), round(abs(y1 - y0), 2), tgt])
            except Exception: continue
        if out: links[pi] = out
    return outline, links

def raster(src, n, dpi, quality, td):
    out = Path(td) / f"p{n}"
    sh(["pdftoppm", "-jpeg", "-jpegopt", f"quality={quality}", "-r", str(dpi), "-f", str(n), "-l", str(n), "-singlefile", str(src), str(out)])
    f = out.with_suffix(".jpg")
    return "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode("ascii")

def build_pages(src, cfg, pw, ph):
    d = cfg["defaults"]
    pages = []
    with tempfile.TemporaryDirectory() as td:
        try:
            import pdfplumber
        except ImportError:
            pdfplumber = None
            print("※ pdfplumber がないため、頁を画像にします（フォント変更はできません）。tex_setup/setup_pyenv.command で入ります", file=sys.stderr)
        if pdfplumber is None:
            n = int(re.search(r"Pages:\s+(\d+)", sh(["pdfinfo", str(src)]).stdout).group(1))
            return [{"t": "i", "s": raster(src, i, d["image_dpi"], d["image_quality"], td)} for i in range(1, n + 1)], extract_outline_and_links(src)[0]
        with pdfplumber.open(str(src)) as pdf:
            for i, pg in enumerate(pdf.pages, 1):
                area = sum(im["width"] * im["height"] for im in pg.images)
                if pg.images and area > 0.6 * pg.width * pg.height:
                    pages.append({"t": "i", "s": raster(src, i, d["image_dpi"], d["image_quality"], td)})
                else:
                    recs = [r for r in map(to_char_record, pg.chars) if r]
                    pages.append({"t": "c", "c": recs})
    outline, links = extract_outline_and_links(src)
    for pi, L in links.items():
        if pi < len(pages): pages[pi]["l"] = L
    return pages, outline

def selftest_pages(pw, ph):
    """PDF なしで確認するための見本（和文の縦書き・欧文の横書き・縦書き中の欧文・太字）。"""
    import io
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (int(pw * 2), int(ph * 2)), (60, 90, 140)); dr = ImageDraw.Draw(im)
    for k in range(0, int(ph * 2), 40): dr.line([(0, k), (int(pw * 2), k)], fill=(90, 120, 170), width=3)
    b = io.BytesIO(); im.save(b, "JPEG", quality=80)
    cover = {"t": "i", "s": "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()}
    def col(x, y0, s, text, f=0): return [[c, x, round(y0 + i * s, 2), s, f] for i, c in enumerate(text)]
    def txt(n):
        c = []
        c += col(250, 50, 8.3, "第一章", 1)
        lines = ["日本語の縦書きと、English words が混ざる文章の見本。", "「こんにちは、世界。」――フォントを変えて確認する。", "数字は１２３、半角は 456 のように入る。"]
        for j, L in enumerate(lines): c += col(222 - j * 13.6, 70, 8.3, L)
        # 縦書きの中の欧文（横倒し）
        for i, chx in enumerate("Hello, World"): c.append([chx, 170, round(70 + i * 4.6, 2), 8.3, 4, 4.6, 8.3])
        # 横書きの欧文（見出し・ノンブル）
        for i, chx in enumerate("English Heading"): c.append([chx, round(40 + i * 5.2, 2), 20, 8.3, 3])
        for i, chx in enumerate(str(n)): c.append([chx, round(46 + i * 3.6, 2), 21, 6.6, 2])
        return {"t": "c", "c": c}
    return [cover] + [txt(n) for n in range(2, 9)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="本文PDF（--selftest のときは不要）"); ap.add_argument("dst")
    ap.add_argument("--title", default=None)
    ap.add_argument("--config", default=None, help="既定値の設定ファイル（既定: layout/ebook.ini）")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="既定値を上書き（例: font_ja=yu_gothic）")
    ap.add_argument("--binding", choices=["right", "left"], default=None)
    ap.add_argument("--no-protect", action="store_true")
    ap.add_argument("--selftest", action="store_true", help="PDFなしの見本頁で作る（動作確認用）")
    ap.add_argument("--demo", default="", help="確認用の自動操作スクリプト（JS）")
    a = ap.parse_args()
    cfgpath = a.config or next((str(p) for p in [HERE.parent / "layout" / "ebook.ini"] if p.exists()), None)
    cfg = read_config(cfgpath)
    for kv in a.set:
        k, _, v = kv.partition("=")
        cfg["defaults"][k] = (float(v) if k == "flip_seconds" else (v in ("1", "true") if k == "protect" else v))
    if a.binding: cfg["defaults"]["binding"] = a.binding
    if a.no_protect: cfg["defaults"]["protect"] = False
    if a.selftest:
        pw, ph, pages, title = 297.638, 419.528, None, "selftest"
        pages = selftest_pages(pw, ph); outline = [{"t": "はじめに", "p": 1, "l": 0}, {"t": "第一章", "p": 3, "l": 0}, {"t": "あとがき", "p": 6, "l": 0}]
        pages[1]["l"] = [[200, 60, 60, 30, 4]]
    else:
        src = Path(a.src)
        info = sh(["pdfinfo", str(src)]).stdout
        if not info:
            sys.exit("pdfinfo が見つかりません。Mac は  brew install poppler  を実行してください")
        pw, ph = map(float, re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info).groups())
        pages, outline = build_pages(src, cfg, pw, ph)
        title = a.title or src.stem
    cfg["title"] = title
    lib = HERE / "vendor" / "page-flip.browser.js"
    if not lib.exists():
        sys.exit(f"{lib} がありません（めくりライブラリ。tools/vendor に置く）")
    libtxt = lib.read_text(encoding="utf-8").replace("</script", "<\\/script")
    libtxt = libtxt.replace('this.pages[0].setDensity("hard"),', '').replace(',this.pages[e].setDensity("hard")', '')   # 表紙・裏表紙も他の頁と同じ柔らかいめくりにする
    right = cfg["defaults"]["binding"] == "right"
    data = json.dumps({"pages": pages, "pw": pw, "ph": ph, "outline": outline}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    h = (HTML.replace("__PAGEFLIP__", "/* StPageFlip (MIT License, (c) Nodlik) */\n" + libtxt)
         .replace("__DEMO__", a.demo).replace("__TITLE__", html.escape(title))
         .replace("__DATA__", data).replace("__CONFIG__", json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/"))
         .replace("__SLIDERDIR__", "rtl" if right else "ltr")
         .replace("__PREVA__", "&#x25B6;" if right else "&#x25C0;").replace("__NEXTA__", "&#x25C0;" if right else "&#x25B6;")
         .replace("__HINT__", "← →キーかクリック・スワイプでページをめくる　／　Fで全画面　／　⚙で設定"))
    Path(a.dst).write_text(h, encoding="utf-8")
    nt = sum(1 for p in pages if p["t"] == "c"); ni = len(pages) - nt
    print(f"電子書籍HTML: {a.dst}  {len(pages)}頁（文字頁{nt}・画像頁{ni}）  {Path(a.dst).stat().st_size/1e6:.1f} MB  設定: {cfgpath}")

if __name__ == "__main__":
    main()
