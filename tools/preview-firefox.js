#!/usr/bin/env node
// Zeichnet eine Vorschau des Firefox-Stils: ein nachgebautes Browserfenster (gleiche Element-Namen
// wie in Firefox), dargestellt von Chromium mit der echten src/firefox/luna*.css.
// KEIN Firefox-Screenshot; Abstände und Größen gibt im echten Browser Firefox vor.
// Aufruf:  node tools/preview-firefox.js [AUSGABE.png] [blue|olive|silver]      (braucht playwright)
const path = require("path");
const fs = require("fs");
const { pathToFileURL } = require("url");
const { chromium } = require("playwright");

const root = path.resolve(__dirname, "..");
const out = path.resolve(process.argv[2] || path.join(root, "tests/screenshots/phase4b/firefox-blue.png"));
const variant = process.argv[3] || "blue";
const url = p => pathToFileURL(path.join(root, p)).href;
const css = url(`src/firefox/luna${variant === "blue" ? "" : "-" + variant}.css`);
const button = (id, attrs = "") => `<toolbarbutton id="${id}" ${attrs}><img class="toolbarbutton-icon"></toolbarbutton>`;
const tab = (label, attrs = "") => `<tab class="tabbrowser-tab" ${attrs}><div class="tab-background"></div>
  <div class="tab-content"><span class="tab-label">${label}</span><span class="tab-close-button">×</span></div></tab>`;

const html = `<!DOCTYPE html><html id="main-window"><head><meta charset="utf-8"><style>
@font-face { font-family: Tahoma; src: url("${url("src/fonts/wine-tahoma/tahoma.ttf")}"); }
* { box-sizing: border-box; }
body { margin: 0; width: 900px; height: 420px; font: 11px Tahoma; background: #fff; position: relative; }
#navigator-toolbox { display: block; }
#TabsToolbar { display: block; height: 32px; padding: 2px 4px 0; }
#tabbrowser-tabs { display: flex; height: 100%; }
.tabbrowser-tab { position: relative; width: 190px; margin-right: 2px; }
.tab-background { position: absolute; inset: 0; }
.tab-content { position: relative; display: flex; justify-content: space-between; align-items: center; height: 100%; padding: 4px 9px 0; }
.tab-close-button { font-size: 14px; }
#nav-bar { display: flex; align-items: center; height: 38px; padding: 0 6px; gap: 2px; }
#nav-bar toolbarbutton { display: flex; }
#urlbar { position: relative; flex: 1; height: 26px; margin: 0 6px; }
.urlbar-background { position: absolute; inset: 0; }
#urlbar > span { position: relative; display: block; line-height: 26px; padding-left: 8px; }
#PersonalToolbar { display: flex; height: 26px; padding: 2px 8px; gap: 4px; }
.bookmark-item { padding: 3px 8px; border: 1px solid transparent; }
menupopup { position: absolute; left: 560px; top: 100px; width: 210px; background: var(--panel-background);
  border: 1px solid var(--panel-border-color); padding: var(--panel-padding); box-shadow: 2px 2px 3px #0005; }
menuitem { display: block; padding-left: 26px; }
menuseparator { display: block; }
p { position: absolute; left: 24px; top: 130px; font-size: 13px; color: #555; }
#statuspanel-label { position: absolute; left: 0; bottom: 0; padding: 3px 8px; }
</style><link rel="stylesheet" href="${css}"></head><body>
<div id="navigator-toolbox">
 <div id="TabsToolbar"><div id="tabbrowser-tabs" orient="horizontal">${tab("Startseite", "selected")}${tab("Nachrichten")}${tab("Neuer Tab")}</div></div>
 <div id="nav-bar">${button("back-button")}${button("forward-button", "disabled")}${button("reload-button")}${button("home-button")}
  <div id="urlbar"><div class="urlbar-background"></div><span>https://www.example.org/</span></div>${button("stop-button")}</div>
 <div id="PersonalToolbar"><toolbarbutton class="bookmark-item">Lesezeichen</toolbarbutton><toolbarbutton class="bookmark-item">Wetter</toolbarbutton></div>
</div>
<p>Webseiten bleiben unverändert.</p>
<menupopup><menuitem>In neuem Tab öffnen</menuitem><menuitem _moz-menuactive="true">Link kopieren</menuitem><menuseparator></menuseparator>
<menuitem disabled="true">Einfügen</menuitem><menuitem>Seite speichern unter…</menuitem></menupopup>
<div id="statuspanel-label">https://www.example.org/seite</div></body></html>`;

(async () => {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    const page_file = path.join(fs.mkdtempSync(path.join(require("os").tmpdir(), "xpo-")), "firefox.html");
    fs.writeFileSync(page_file, html);
    const browser = await chromium.launch();
    const page = await browser.newPage({ viewport: { width: 900, height: 420 }, deviceScaleFactor: 2 });
    await page.goto(pathToFileURL(page_file).href);
    // Firefox zeichnet list-style-image selbst in das Symbol
    await page.evaluate(() => Promise.all([...document.querySelectorAll(".toolbarbutton-icon")].map(i => {
        i.src = getComputedStyle(i.parentElement).listStyleImage.slice(5, -2);
        return i.decode();
    })));
    await page.hover("#reload-button");
    await page.screenshot({ path: out });
    await browser.close();
    fs.rmSync(path.dirname(page_file), { recursive: true });
    console.log(out);
})();
