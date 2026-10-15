/**
 * themes-preview.js —— 生成主题色板预览页（内置模板）。
 *
 * 由 scripts/themes-preview.sh 调用，读取环境变量：
 *   WVP_THEMES_DIR  主题目录（skill/themes）
 *   WVP_TARGET      输出目录（相对/绝对路径均可）
 *   WVP_RECS        推荐主题 id（空格分隔，输出时打 ★）
 *
 * 输出：<WVP_TARGET>/themes-preview.html
 * 模板内置在本文件里，不依赖任何外部文件 —— agent 无需现场写 HTML。
 */
"use strict";
const fs = require("fs");
const path = require("path");

const themesDir = process.env.WVP_THEMES_DIR;
const target = process.env.WVP_TARGET;
if (!themesDir || !target) {
  console.error("需要 WVP_THEMES_DIR / WVP_TARGET");
  process.exit(1);
}
const recs = new Set(
  (process.env.WVP_RECS || "")
    .split(/\s+/)
    .filter(Boolean),
);

const themes = fs
  .readdirSync(themesDir)
  .filter((d) => fs.existsSync(path.join(themesDir, d, "theme.json")))
  .map((d) => JSON.parse(fs.readFileSync(path.join(themesDir, d, "theme.json"), "utf8")));

const esc = (s) =>
  String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

const rows = themes
  .map((t) => {
    const p = t.preview || {};
    const sw = ["shell", "surface", "text", "accent"]
      .map((k) =>
        p[k] ? `<div class="sw" style="background:${esc(p[k])}"><span>${k}</span></div>` : "",
      )
      .join("");
    const star = recs.has(t.id) ? "★ " : "";
    return `<div class="card${recs.has(t.id) ? " rec" : ""}">
      <div class="swatch">${sw}</div>
      <div class="info">
        <h3>${star}${esc(t.nameZh)} <code>${esc(t.id)}</code></h3>
        <p class="desc">${esc(t.descriptionZh || "")}</p>
        <p class="bf">适合：${esc((t.bestFor || []).join(" / "))}</p>
      </div>
    </div>`;
  })
  .join("\n");

const html = `<!doctype html>
<html lang="zh"><head><meta charset="utf-8"><title>主题色板预览</title>
<style>
body{font-family:system-ui,sans-serif;background:#111;color:#eee;margin:0;padding:32px;max-width:980px;margin:auto}
h1{font-size:22px}h2{font-size:15px;color:#888;font-weight:400;margin:0 0 24px}
.card{display:flex;gap:20px;background:#1b1b1f;border:1px solid #2a2a30;border-radius:12px;padding:16px;margin-bottom:14px}
.card.rec{border-color:#ffb347;box-shadow:0 0 0 1px #ffb347}
.swatch{display:flex;gap:8px;flex-shrink:0}
.sw{width:64px;height:64px;border-radius:10px;display:flex;align-items:flex-end;padding:6px;font-size:10px;color:rgba(255,255,255,.85);text-shadow:0 1px 2px rgba(0,0,0,.6);border:1px solid rgba(255,255,255,.15)}
.info{flex:1}.info h3{margin:0 0 6px;font-size:16px}
code{background:#000;padding:2px 6px;border-radius:4px;font-size:12px;color:#9fe}
.desc{margin:0 0 6px;font-size:13px;color:#bbb;line-height:1.6}
.bf{font-size:12px;color:#888;margin:0}
</style></head><body>
<h1>主题色板预览（★ = agent 推荐）</h1>
<h2>${themes.length} 套主题 · 颜色 / 字体 / 气质全由主题 token 决定，换主题不破坏章节代码</h2>
${rows}
</body></html>`;

const out = path.resolve(target, "themes-preview.html");
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html);
console.log("themes-preview.html -> " + out);
