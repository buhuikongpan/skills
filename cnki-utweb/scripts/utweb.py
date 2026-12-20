#!/usr/bin/env python
"""utweb.py — 哈工程毕设系统（u.cnki.net/utWeb）界面驱动 CLI

架构（fastarch 改造版）：
  登录  = 常驻浏览器 + CDP 附着，serve --wait-login 开窗并探针等登录，人工操作
  浏览器 = 系统默认浏览器（Chromium 系）；不支持 CDP 时回退 Chrome/Edge，UTWEB_CHROME 可覆盖
  读    = 直接打 utapi HTTP（token 从 CDP 实时读 sessionStorage，CDP 挂了退 session.json）
  写    = 走页面 DOM（textarea 穿透 Vue / UEditor 实例匹配），全条件等待、无固定 sleep
  兜底  = form/fill 自动 serve --restore、自动跳列表进表单；未登录给 wait-login 指引
  快照  = 成功路径只回读文本；失败才落全套 html/txt/png；dump 命令保留调试（--png 可选）

  python utweb.py serve [--restore] [--wait-login] [--timeout N]
  python utweb.py wait-login [--timeout N]   # 单独等登录
  python utweb.py status                     # url / logged_in / form_items
  python utweb.py list [--json]              # API：文档列表（isSubmit/hasSubmit）
  python utweb.py audit [--json]             # API：审核状态字典 + 列表状态
  python utweb.py draft-read [--json]        # API：当前草稿内容 + 附件
  python utweb.py token-save                 # 当前登录态存 session.json
  python utweb.py restart [--restore]        # 按端口 PID 重启（页面卡死时用）
  python utweb.py nav <route> [--dump --png] # 跳转（SPA 内 hash 跳）
  python utweb.py dump [--name X] [--png]    # 落盘快照调试
  python utweb.py form                       # 打开「开题报告」表单并打印字段
  python utweb.py fill X.md [--save|--submit|--force|--no-attach|--name]
  python utweb.py submit [--yes]
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.request

STATE = pathlib.Path(os.environ.get("UTWEB_HOME") or (pathlib.Path.home() / ".utweb")).resolve()
PROFILE = STATE / "profile"
DUMPS = STATE / "dumps"
LOGS = STATE / "logs"
SESSION_FILE = STATE / "session.json"

PORT = int(os.environ.get("UTWEB_PORT", "9333"))
DP = os.environ.get("UTWEB_DP", "hrbeu")
BASE = "https://u.cnki.net/utWeb/"
API = "https://u.cnki.net/utapi"

DOC_TYPE = os.environ.get("UTWEB_DOC_TYPE", "008_004_001_001")
LIST_ROUTE = "document/proposal?customType=008_004_001&code=008_004"
HOME_ROUTE = "home/index"
SUBJECT_ID = os.environ.get("UTWEB_SUBJECT_ID", "4107")
STUDENT_ID = os.environ.get("UTWEB_STUDENT_ID", "8355")

BROWSER_FALLBACKS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

# CDP 只能驱动 Chromium 内核
CHROMIUM_HINTS = ("chrome", "chromium", "msedge", "brave", "vivaldi", "yandex", "opera")


def looks_chromium(exe: str) -> bool:
    name = os.path.basename(exe).lower()
    return any(h in name for h in CHROMIUM_HINTS)


def default_browser_exe() -> str:
    """系统默认浏览器的可执行文件路径；取不到返回空串。"""
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\http\UserChoice") as k:
                prog = winreg.QueryValueEx(k, "ProgId")[0]
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, prog + r"\shell\open\command") as k:
                cmd = winreg.QueryValueEx(k, "")[0]
        except OSError:
            return ""
        m = re.match(r'\s*"([^"]+)"', cmd) or re.match(r"\s*(\S+\.exe)", cmd, re.I)
        return m.group(1) if m else ""
    if sys.platform == "darwin":
        return ""  # macOS 无稳定查询接口，直接走候选路径
    try:
        out = subprocess.run(["xdg-settings", "get", "default-web-browser"],
                             capture_output=True, text=True, timeout=3).stdout.strip()
    except Exception:
        return ""
    if not out:
        return ""
    return shutil.which(out[:-8] if out.endswith(".desktop") else out) or ""

CTRL_JS = r"""() => Array.from(document.querySelectorAll(
 'input,textarea,select,button,a,iframe,.el-select,[contenteditable]')).map((el, i) => ({
  i, tag: el.tagName.toLowerCase(), type: el.type || '', id: el.id || '',
  cls: String(el.className || '').slice(0, 70), ph: el.placeholder || '',
  val: (el.value || '').slice(0, 60),
  txt: (el.innerText || el.textContent || '').trim().slice(0, 40),
  src: el.tagName === 'IFRAME' ? (el.id || '') + ':' + (el.src || '').slice(0, 80) : '',
  vis: !!(el.offsetWidth || el.offsetHeight), dis: !!el.disabled }))"""

LOGIN_JS = r"""() => {
  let st = null;
  try { st = JSON.parse(sessionStorage.getItem('ut_user_store') || 'null'); } catch (e) {}
  const tok = (st && st.token) || '';
  return { url: location.href, hasToken: !!tok, token: tok, school: (st && st.schoolCode) || '' };
}"""

WAIT_BODY_JS = r"""() => ((document.body && document.body.innerText) || '').trim().length > 40"""
WAIT_MSG_JS = r"""() => {
  const m = document.querySelector('.el-message'), b = document.querySelector('.el-message-box');
  return !!(m && m.offsetWidth) || !!(b && b.offsetWidth);
}"""
DISMISS_BOX_JS = r"""() => {
  const box = document.querySelector('.el-message-box');
  if (!box || !box.offsetWidth) return false;
  for (const t of ['确定', '知道了', '关闭', '取消']) {
    const b = Array.from(box.querySelectorAll('.el-button'))
      .find(b => (b.innerText || '').trim() === t);
    if (b) { b.click(); return 'closed:' + t; }
  }
  return false;
}"""

# label 是多行：第 1 行字段名，其余行是约束提示（（不低于200字）/填写格式/富文本注意事项）
FORM_MAP_JS = r"""() => {
  const linesOf = (el) => el ? el.innerText.split(String.fromCharCode(10)).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean) : [];
  return Array.from(document.querySelectorAll('.el-form-item')).map((fi, i) => {
    const lines = linesOf(fi.querySelector('.el-form-item__label'));
    const title = (lines[0] || '').split('（')[0].split('(')[0].trim();
    const ta = fi.querySelector('textarea');
    const ue = fi.querySelector('iframe[id^=ueditor]');
    return {
      i, title, note: lines.slice(1).join(' '),
      taId: ta ? ta.id : '', ueditor: ue ? ue.id : '',
      upload: !!fi.querySelector('.el-upload'),
      value: ta ? ta.value : '',
    };
  });
}"""

READ_FORM_JS = r"""() => {
  const linesOf = (el) => el ? el.innerText.split(String.fromCharCode(10)).map(s => s.replace(/\s+/g, ' ').trim()).filter(Boolean) : [];
  const rows = Array.from(document.querySelectorAll('.el-form-item')).map((fi, i) => {
    const lines = linesOf(fi.querySelector('.el-form-item__label'));
    const title = (lines[0] || '').split('（')[0].split('(')[0].trim();
    const ta = fi.querySelector('textarea');
    const ue = fi.querySelector('iframe[id^=ueditor]');
    let text = ta ? ta.value : '';
    if (ue) { try { text = ue.contentDocument.body.innerText; } catch (e) { text = ''; } }
    return { i, title, note: lines.slice(1).join(' '), text: text.trim() };
  });
  return {
    items: rows,
    buttons: Array.from(document.querySelectorAll('.el-button'))
      .filter(b => b.offsetWidth || b.offsetHeight).map(b => b.innerText.trim()),
    attachments: Array.from(document.querySelectorAll('.el-upload-list__item-name')).map(e => e.innerText.trim()),
  };
}"""

SET_TEXTAREA_JS = r"""(args) => {
  const idx = args[0], text = args[1];
  const fi = document.querySelectorAll('.el-form-item')[idx];
  const ta = fi && fi.querySelector('textarea');
  if (!ta) return { ok: false, err: 'no textarea' };
  const proto = Object.getPrototypeOf(ta);
  Object.getOwnPropertyDescriptor(proto, 'value').set.call(ta, text);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  ta.dispatchEvent(new Event('change', { bubbles: true }));
  ta.dispatchEvent(new Event('blur', { bubbles: true }));
  return { ok: true, len: ta.value.length };
}"""

SET_UEDITOR_JS = r"""(args) => {
  const idx = args[0], html = args[1];
  const fi = document.querySelectorAll('.el-form-item')[idx];
  const frame = fi && fi.querySelector('iframe[id^=ueditor]');
  if (!frame) return { ok: false, err: 'no iframe' };
  const body = frame.contentDocument && frame.contentDocument.body;
  const insts = (window.UE && window.UE.instants) || {};
  const key = Object.keys(insts).find(k => insts[k] && insts[k].iframe && insts[k].iframe.id === frame.id);
  const ue = key ? insts[key] : null;
  const plain = (h) => (h || '').replace(/<[^>]*>/g, '').replace(/\s/g, '').length;
  const want = plain(html);
  if (ue) {
    ue.setContent(html);
    try { ue.sync(); } catch (e) {}
  }
  const domLen = () => (body.innerText || '').replace(/\s/g, '').length;
  if (!ue || Math.abs(domLen() - want) > 2) {
    body.innerHTML = html;
    body.dispatchEvent(new Event('input', { bubbles: true }));
    if (ue) { try { ue.sync(); } catch (e) {} }
  }
  return { ok: Math.abs(domLen() - want) <= 2, key: key || '(dom)', want, got: domLen() };
}"""


# ------------------------------------------------------------------ utils
def route_url(route: str) -> str:
    """hash 路由必须带 dp=<校代码>，否则被重定向到「域名不一致」错误页。"""
    route = route.lstrip("/")
    if route.startswith("http"):
        return route
    if "#" not in route:
        route = "#/" + route
    head, _, query = route.partition("?")
    if "dp=" not in query:
        query = (query + "&dp=" + DP) if query else ("dp=" + DP)
    return BASE + head + "?" + query


def browser_path() -> tuple[str, str]:
    """返回 (可执行文件, 选用理由)。默认浏览器是 Chromium 系就用它，否则回退。"""
    env = os.environ.get("UTWEB_CHROME", "")
    if env:
        if not os.path.exists(env):
            raise SystemExit(f"UTWEB_CHROME 指向的路径不存在：{env}")
        return env, "环境变量 UTWEB_CHROME"
    default = default_browser_exe()
    if default and os.path.exists(default):
        if looks_chromium(default):
            return default, "系统默认浏览器"
        why = f"默认浏览器 {os.path.basename(default)} 不支持 CDP，回退"
    else:
        why = "回退"
    for cand in BROWSER_FALLBACKS:
        if os.path.exists(cand):
            return cand, f"{why} {os.path.basename(cand)}"
    for name in ("chrome", "google-chrome", "chromium", "microsoft-edge", "msedge"):
        found = shutil.which(name)
        if found:
            return found, f"{why} PATH 内的 {name}"
    raise SystemExit("未找到 Chromium 系浏览器（Chrome/Edge 等）；设置环境变量 UTWEB_CHROME 指向可执行文件")


def cdp_alive() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def cdp_pids() -> list[int]:
    """按 CDP 端口找监听 PID（只杀这个 PID，不按进程名批量杀）。"""
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="gbk", errors="replace").stdout
    except Exception:
        return []
    pids = set()
    for line in out.splitlines():
        if f":{PORT}" in line and "LISTENING" in line.upper():
            tail = line.split()[-1]
            if tail.isdigit():
                pids.add(int(tail))
    return sorted(pids)


def attach(pw):
    if not cdp_alive():
        raise SystemExit(f"CDP {PORT} 无响应：先运行  python utweb.py serve [--restore]")
    browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
    ctx = browser.contexts[0]
    pages = [pg for pg in ctx.pages if not pg.is_closed()]
    return browser, ctx, (pages[-1] if pages else ctx.new_page())


def slug(url: str) -> str:
    tail = url.split("#", 1)[-1] or "root"
    return re.sub(r"[^0-9A-Za-z]+", "_", tail).strip("_")[:60] or "root"


def snapshot(page, name: str | None = None, full: bool = True) -> pathlib.Path | None:
    """full=False 时只落 html+txt（无 png/controls），供失败诊断的轻量档。"""
    DUMPS.mkdir(parents=True, exist_ok=True)
    name = name or time.strftime("%m%d_%H%M%S_") + slug(page.url)
    try:
        (DUMPS / f"{name}.html").write_text(page.content(), encoding="utf-8")
        (DUMPS / f"{name}.txt").write_text(page.inner_text("body"), encoding="utf-8")
        if full:
            try:
                page.screenshot(path=str(DUMPS / f"{name}.png"), full_page=True)
            except Exception:
                page.screenshot(path=str(DUMPS / f"{name}.png"))
            (DUMPS / f"{name}.controls.json").write_text(
                json.dumps({"url": page.url, "controls": page.evaluate(CTRL_JS)},
                           ensure_ascii=False, indent=1), encoding="utf-8")
        return DUMPS / name
    except Exception as e:
        print(f"[snapshot] 失败：{e}")
        return None


def fail_snapshot(page, name: str):
    print(f"[fail] 存全套诊断快照: {snapshot(page, name, full=True)}")


def wait_js(page, js: str, timeout: float = 10.0, poll: float = 0.25) -> bool:
    """条件等待：js 返回真值即成功，超时返回 False。所有固定 sleep 的替代品。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if page.evaluate(js):
                return True
        except Exception:
            pass
        page.wait_for_timeout(int(poll * 1000))
    return False


def spa_goto(page, route: str, timeout: float = 12.0):
    """SPA 内跳转：只改 hash，不整页 reload（reload 该路由会卡死在 loading）。"""
    page.evaluate("(h) => { location.hash = h; }", "#/" + route.lstrip("/").lstrip("#"))
    ok = wait_js(page, WAIT_BODY_JS, timeout)
    page.wait_for_timeout(500)  # 渲染 settle
    if not ok:
        print(f"[nav] {timeout}s 内页面仍是空的（可能卡 loading）")


# ------------------------------------------------------------------ utapi（读）
def get_token() -> str:
    """token 来源：CDP 实时读（永远新鲜）→ session.json（可能过期）。"""
    if cdp_alive():
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                _, _, page = attach(pw)
                st = page.evaluate(LOGIN_JS)
                if st.get("hasToken") and st.get("token"):
                    return st["token"]
        except Exception as e:
            print(f"[token] CDP 读取失败（{str(e)[:80]}），退 session.json")
    if SESSION_FILE.exists():
        raw = json.loads(SESSION_FILE.read_text(encoding="utf-8"))["ut_user_store"]
        tok = raw.get("token") if isinstance(raw, dict) else None
        if not tok:
            try:
                tok = json.loads(raw).get("token")
            except Exception:
                pass
        if tok:
            print("[token] 用 session.json 的 token（浏览器未开，可能过期）")
            return tok
    raise SystemExit("拿不到 token：CDP 未启动且无 session.json —— python utweb.py serve 登录后 token-save")


def _call_urllib(path: str, payload: dict | None, method: str, token: str) -> dict:
    req = urllib.request.Request(API + path,
                                 data=json.dumps(payload).encode("utf-8") if payload is not None else None,
                                 method=method)
    req.add_header("authorization", token)
    req.add_header("content-type", "application/json")
    req.add_header("accept", "application/json, text/plain, */*")
    req.add_header("custom-type", "008_004_001")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def _curl_exe() -> str | None:
    for cand in (r"C:\Windows\System32\curl.exe", shutil.which("curl")):
        if cand and os.path.exists(cand):
            return cand
    return None


def _call_curl(path: str, payload: dict | None, method: str, token: str) -> dict:
    """urllib 的 TLS 指纹被站点 WAF 拦（如列表接口 code:-1 权限提示）时，走 schannel curl。"""
    curl = _curl_exe()
    if not curl:
        raise RuntimeError("无 curl 可用")
    cmd = [curl, "-s", "-m", "20", "-X", method, API + path,
           "-H", "authorization: " + token,
           "-H", "content-type: application/json",
           "-H", "accept: application/json, text/plain, */*",
           "-H", "custom-type: 008_004_001",
           "-H", "referer: " + BASE]
    if payload is not None:
        cmd += ["--data-binary", "@-"]
        stdin = json.dumps(payload).encode("utf-8")
    else:
        stdin = None
    out = subprocess.run(cmd, input=stdin, capture_output=True, timeout=25).stdout
    return json.loads(out.decode("utf-8"))


def api_call(path: str, payload: dict | None = None, method: str | None = None) -> dict:
    method = method or ("POST" if payload is not None else "GET")
    token = get_token()
    resp = _call_urllib(path, payload, method, token)
    if resp.get("code") == -1:  # TLS 指纹被 WAF 拦时的典型伪「无权限」→ curl 重试
        try:
            alt = _call_curl(path, payload, method, token)
            if alt.get("code") == 200:
                return alt
        except Exception:
            pass
    return resp


def doc_list_row() -> dict:
    resp = api_call("/document/single/getDocumentLiteratureList",
                    {"subjectName": "", "studentYearClass": "", "pageNum": 1,
                     "pageSize": 20, "documentType": DOC_TYPE})
    rows = (resp.get("data") or {}).get("list") or []
    for row in rows:
        if row.get("subjectId") == SUBJECT_ID:
            return row
    return rows[0] if rows else {}


# ------------------------------------------------------------------ markdown
FIELD_ALIASES = {
    "起止时间": ["起止时间", "时间", "周期"],
    "1、背景说明": ["背景说明", "背景", "研究目的", "研究意义"],
    "2、主要内容": ["主要内容", "研究内容", "工作内容"],
    "3、工作方案": ["工作方案", "技术路线", "研究方法", "方案"],
    "4、进度安排": ["进度安排", "进度计划", "进度"],
    "5、主要参考资料": ["主要参考资料", "参考资料", "参考文献"],
}


def norm(s: str) -> str:
    s = re.sub(r"[（(][^）)]*[）)]", "", s or "")
    s = re.sub(r"^\s*\d+[、.．]\s*", "", s)
    s = re.sub(r"[\s\"'“”‘’《》<>\-—_·:：,，。.;；]", "", s)
    return s.lower()


def parse_md(path: pathlib.Path) -> dict[str, str]:
    """`## 标题` → 正文。标题就用真实字段名（「5、主要参考资料」等）。"""
    sections: dict[str, list[str]] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#{1,4}\s+(.*)$", line)
        if m:
            cur = m.group(1).strip()
            sections.setdefault(cur, [])
        elif cur is not None:
            sections[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def match_sections(md: dict[str, str], titles: list[str]) -> dict[str, str]:
    """md 章节 → 表单字段（双向包含匹配，别名兜底）。"""
    out: dict[str, str] = {}
    used: set[str] = set()
    for title in titles:
        ntitle = norm(title)
        hit = None
        for key in md:
            if key in used:
                continue
            nk = norm(key)
            if nk and (nk == ntitle or nk in ntitle or ntitle in nk):
                hit = key
                break
        if hit is None:
            for key in md:
                if key in used:
                    continue
                for alias in FIELD_ALIASES.get(title, []):
                    if norm(alias) and norm(alias) in norm(key):
                        hit = key
                        break
                if hit:
                    break
        if hit:
            out[title] = md[hit]
            used.add(hit)
    return out


def min_chars(text: str) -> int:
    m = re.search(r"不低于\s*(\d+)\s*字", text or "")
    return int(m.group(1)) if m else 0


def count_chars(s: str) -> int:
    return len(re.sub(r"\s", "", s or ""))


DATE_RE = re.compile(
    r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日\s*至\s*"
    r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日\s*[（(]\s*共\s*\d+\s*周\s*[）)]")

ATTACH_EXT = (".doc", ".docx", ".pdf", ".wps", ".rar", ".zip")


def md_to_html(text: str) -> str:
    """极简 md → HTML（段落 / 换行 / 加粗），UEditor 走 setContent。"""

    def esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    blocks = [b.strip() for b in re.split(r"\n\s*\n", text or "") if b.strip()]
    html = []
    for block in blocks:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        inner = "<br/>".join(esc(l) for l in lines)
        inner = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", inner)
        html.append(f"<p>{inner}</p>")
    return "".join(html)


# ------------------------------------------------------------------ login/serve
def wait_login_loop(timeout: float) -> int:
    """每 2s 探一次 sessionStorage token；登录成功立即返回。"""
    from playwright.sync_api import sync_playwright
    deadline = time.time() + timeout
    with sync_playwright() as pw:
        page = None
        while time.time() < deadline:
            try:
                if not cdp_alive():
                    print("[wait-login] CDP 已断（窗口被关了？）")
                    return 3
                if page is None:
                    _, _, page = attach(pw)
                st = page.evaluate(LOGIN_JS)
                if st.get("hasToken"):
                    print(f"[wait-login] 已登录 ✓（{st['school']}）")
                    return 0
            except SystemExit:
                raise
            except Exception as e:
                page = None
                print(f"[wait-login] attach 重试：{str(e)[:60]}")
            time.sleep(2)
    print(f"[wait-login] {int(timeout)}s 超时未登录")
    return 3


def cmd_serve(a):
    PROFILE.mkdir(parents=True, exist_ok=True)
    already = cdp_alive()
    if not already:
        restore = getattr(a, "restore", False) and SESSION_FILE.exists()
        start = "about:blank" if restore else route_url("login?r=%d" % int(time.time() * 1000))
        exe, why = browser_path()
        print(f"[serve] 浏览器：{os.path.basename(exe)}（{why}）")
        args = [exe,
                f"--remote-debugging-port={PORT}",
                f"--user-data-dir={PROFILE}",
                "--no-first-run", "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled",
                "--start-maximized", start]
        if a.headless:
            args = [x for x in args if x != "--start-maximized"] + ["--headless=new", "--window-size=1680,1000"]
        LOGS.mkdir(parents=True, exist_ok=True)
        log = open(LOGS / "chrome.log", "a", encoding="utf-8")
        subprocess.Popen(args, stdout=log, stderr=log, close_fds=True)
        for _ in range(60):
            time.sleep(0.25)
            if cdp_alive():
                break
        else:
            raise SystemExit("[serve] 启动超时：CDP 端口无响应")
        print(f"[serve] 浏览器已启动，CDP http://127.0.0.1:{PORT}")
        if restore:
            _inject_session()
            print("[serve] 已用 session.json 恢复登录态")
    else:
        print(f"[serve] 已有浏览器监听 {PORT}，跳过启动")

    if a.wait_login:
        # 已有登录态就直接过；否则探针等人登录
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            _, _, page = attach(pw)
            if page.evaluate(LOGIN_JS).get("hasToken"):
                print("[serve] 已有登录态，无需等待")
                return 0
        print(f"[serve] 等待登录（最多 {int(a.timeout)}s）：在窗口里扫码/输密码")
        return wait_login_loop(a.timeout)
    return 0


def _inject_session():
    from playwright.sync_api import sync_playwright
    raw = json.loads(SESSION_FILE.read_text(encoding="utf-8"))["ut_user_store"]
    val = raw if isinstance(raw, str) else json.dumps(raw, ensure_ascii=False)
    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{PORT}")
        page = [pg for pg in browser.contexts[0].pages if not pg.is_closed()][0]
        page.add_init_script(
            "try{sessionStorage.setItem('ut_user_store', %s);}catch(e){}" % json.dumps(val))
        page.goto(BASE + "#/" + HOME_ROUTE + "?dp=" + DP, wait_until="domcontentloaded")
        page.wait_for_timeout(3500)


def cmd_restart(a):
    pids = cdp_pids()
    for pid in pids:
        subprocess.run(["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {pid} -Force"])
        print(f"[restart] 结束 pid {pid}")
    if not pids:
        print("[restart] 端口上没有浏览器")
    time.sleep(1.5)
    return cmd_serve(a)


def cmd_token_save(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        st = page.evaluate(LOGIN_JS)
        if not st["hasToken"]:
            raise SystemExit("[token-save] sessionStorage 无 ut_user_store：先登录")
        SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
        SESSION_FILE.write_text(json.dumps(
            {"ut_user_store": st["token"], "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")},
            ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[token-save] 已写 {SESSION_FILE}")
        return 0


def cmd_wait_login(a):
    if not cdp_alive():
        raise SystemExit(f"[wait-login] CDP {PORT} 无响应：先 python utweb.py serve")
    return wait_login_loop(a.timeout)


# ------------------------------------------------------------------ status/read cmds
def cmd_status(a):
    if not cdp_alive():
        print("cdp       : DOWN")
        print("[hint] python utweb.py serve --restore  （有 session.json 时自动恢复登录）")
        return 3
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        st = page.evaluate(LOGIN_JS)
        n_form = len(page.query_selector_all(".el-form-item"))
        print(f"url       : {st['url']}")
        print(f"logged_in : {st['hasToken']}")
        print(f"form_items: {n_form}")
        if not st["hasToken"]:
            print("[hint] 未登录：python utweb.py wait-login 后在窗口里登录（探针自动确认）")
        return 0


def cmd_list(a):
    row = doc_list_row()
    if a.json:
        print(json.dumps(row, ensure_ascii=False, indent=1))
        return 0
    if not row:
        print("[list] 没有列表行")
        return 1
    print(f"题目      : {row.get('subjectName')}")
    print(f"subjectId : {row.get('subjectId')}  studentId: {row.get('studentId')}")
    print(f"isSubmit  : {row.get('isSubmit')}  hasSubmit: {row.get('hasSubmit')}  isNeedsSubmit: {row.get('isNeedsSubmit')}")
    print(f"指导教师  : {row.get('teacherName')}  学年: {row.get('studentYearClass')}")
    return 0


def cmd_audit(a):
    out = {}
    try:
        out["status_dict"] = api_call("/document/single/getAuditList").get("data")
    except Exception as e:
        out["status_dict_err"] = str(e)[:120]
    row = doc_list_row()
    out["doc_status"] = {k: row.get(k) for k in
                         ("subjectName", "isSubmit", "hasSubmit", "isNeedsSubmit", "hasModifyButton")}
    if a.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    sd = out.get("status_dict") or []
    for it in sd:
        print(f"  {it.get('value')}: {it.get('label')}")
    ds = out.get("doc_status") or {}
    print(f"文档状态  : isSubmit={ds.get('isSubmit')} hasSubmit={ds.get('hasSubmit')}"
          f" isNeedsSubmit={ds.get('isNeedsSubmit')} hasModifyButton={ds.get('hasModifyButton')}")
    print(f"题目      : {ds.get('subjectName')}")
    return 0


def cmd_draft_read(a):
    draft = api_call("/document/single/draft",
                     {"subjectId": SUBJECT_ID, "studentId": STUDENT_ID, "documentType": DOC_TYPE},
                     "POST")
    data = draft.get("data") or {}
    draft_id, table_id = data.get("draftId"), data.get("designTableId")
    if a.json:
        print(json.dumps(draft, ensure_ascii=False, indent=1)[:400])
    if not draft_id:
        print("[draft-read] 没有草稿")
        return 1
    cols_raw = api_call("/designtable/getColumnInfos", {"designTableId": table_id})
    infos = json.loads((cols_raw.get("data") or {}).get("column") or "{}").get("designTableColumnInfos", [])
    detail = (api_call("/designtable/getDesignDetail",
                       {"designTableId": table_id, "fileId": draft_id,
                        "menuPageCode": DOC_TYPE, "historyId": 0}).get("data")) or {}
    atts = (api_call("/file/getDocumentAttachmentDetail",
                     {"number": draft_id, "menuPageCode": DOC_TYPE}).get("data")) or []
    items = []
    for c in infos:
        key = "column_" + (c.get("uniqueCode") or "")
        val = str(detail.get(key) or "")
        items.append({"title": c.get("columnTitle"), "type": c.get("formTypeName"),
                      "chars": count_chars(val), "minLength": c.get("minLength"),
                      "note": c.get("columnNotes"), "value": val})
    if a.json:
        print(json.dumps({"draftId": draft_id, "designTableId": table_id,
                          "items": items, "attachments": atts}, ensure_ascii=False, indent=1))
        return 0
    print(f"草稿 draftId={draft_id}  designTableId={table_id}")
    for it in items:
        head = it["value"].replace("\n", " ")[:46]
        need = f" / ≥{it['minLength']}" if it["minLength"] else ""
        print(f"  [{it['type']:>8}] {it['title']}: {it['chars']} 字{need}  | {head}")
    if atts:
        print("附件:", [x.get("name") or x for x in atts])
    return 0


def cmd_nav(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        spa_goto(page, a.route)
        print(f"url: {page.url}")
        if a.dump:
            print(f"snapshot: {snapshot(page, a.name, full=a.png)}")
        return 0


def cmd_dump(a):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        path = snapshot(page, a.name, full=a.png)
        print(f"url: {page.url}")
        print(f"snapshot: {path}")
        print("--- text (head) ---")
        if path:
            print((DUMPS / f"{path.name}.txt").read_text(encoding="utf-8")[:a.chars])
        return 0


# ------------------------------------------------------------------ form ops
def in_form(page) -> bool:
    """判断是否在目标文档的表单页：其它文档的表单、列表页的搜索表单同样有 .el-form-item。"""
    return DOC_TYPE in page.url and bool(page.query_selector("iframe[id^=ueditor]"))


def open_form(page, wait: float = 10.0) -> bool:
    """列表页 → 点行内「提交/编辑」进入目标文档表单页。"""
    if in_form(page):
        return True
    spa_goto(page, LIST_ROUTE)
    if not wait_js(page, "() => document.querySelectorAll('.el-table__row').length > 0", 10.0):
        return False
    row = page.locator(".el-table__row").first
    for label in ("提交", "编辑", "查看详情", "查看"):
        btn = row.get_by_text(label, exact=True)
        if btn.count() and btn.first.is_visible():
            btn.first.click()
            break
    else:
        return False
    return wait_js(
        page,
        "() => location.href.includes('" + DOC_TYPE + "') && document.querySelectorAll('.el-form-item').length > 0 && !!document.querySelector('iframe[id^=ueditor]')",
        wait)


def ensure_serve() -> None:
    """深兜底第一步：CDP 死了自动 serve --restore；起来后仍未登录则给指引并退出。"""
    if cdp_alive():
        return
    print("[auto] CDP 无响应，自动 serve --restore …")
    class _A:
        restore = SESSION_FILE.exists()
        headless = False
        wait_login = False
        timeout = 300
    cmd_serve(_A())
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        if not page.evaluate(LOGIN_JS).get("hasToken"):
            print("[blocked] 会话已失效且恢复失败：需要人登录。")
            print("  后台跑: python utweb.py serve --wait-login  &  用 ask 请用户在窗口登录，探针会自动确认")
            raise SystemExit(3)


def cmd_form(a):
    ensure_serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        ok = open_form(page)
        print(f"url: {page.url}")
        if not ok:
            fail_snapshot(page, "form_fail")
            print("[form] 没打开表单：检查列表页按钮/登录态，见 dumps/form_fail.*")
            return 2
        for it in page.evaluate(FORM_MAP_JS):
            kind = "ueditor" if it["ueditor"] else ("upload" if it["upload"] else "textarea")
            note = " ".join(it["note"].split())[:44]
            print(f"  [{kind:>8}] {it['title']}" + (f"  ·{note}" if note else ""))
        return 0


def cmd_fill(a):
    md_path = pathlib.Path(a.md).resolve()
    if not md_path.exists():
        raise SystemExit(f"找不到 {md_path}")
    md = parse_md(md_path)
    print(f"[fill] md 章节: {list(md.keys())}")

    ensure_serve()
    try:
        _fill_body(a, md_path, md)
        return 0
    except Exception as e:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                _, _, page = attach(pw)
                fail_snapshot(page, "fill_error")
        except Exception:
            pass
        raise


def _fill_body(a, md_path: pathlib.Path, md: dict[str, str]):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        if not open_form(page):
            fail_snapshot(page, "fill_noform")
            raise SystemExit("[fill] 表单未打开，已存快照 dumps/fill_noform.*")

        items = page.evaluate(FORM_MAP_JS)
        fields = [it for it in items if not it["upload"] and not it["title"].startswith("附件")]
        mapped = match_sections(md, [it["title"] for it in fields])

        attach_files: list[pathlib.Path] = []
        for key, body in md.items():
            if norm(key).startswith("附件"):
                for line in body.splitlines():
                    line = line.strip().lstrip("-*").strip()
                    if not line:
                        continue
                    cand = md_path.parent / line
                    attach_files.append(cand if cand.exists() else pathlib.Path(line))

        problems: list[str] = []
        print("--- 校验 ---")
        for it in fields:
            title = it["title"]
            text = mapped.get(title, "")
            need = min_chars(title + " " + it["note"])
            got = count_chars(text)
            if not text:
                problems.append(f"{title}: md 里没找到对应章节")
                print(f"  [MISS ] {title}")
                continue
            if need and got < need:
                problems.append(f"{title}: 只有 {got} 字，要求 ≥{need}")
                print(f"  [SHORT] {title}: {got} < {need}")
                continue
            if "起止时间" in title and not DATE_RE.search(text):
                problems.append(f"{title}: 格式应为 xxxx年xx月xx日至xxxx年xx月xx日（共xx周）")
                print(f"  [FMT  ] {title}: {text[:40]}")
                continue
            print(f"  [ok   ] {title}: {got} 字" + (f" / ≥{need}" if need else ""))
        for f in attach_files:
            if not f.exists():
                problems.append(f"附件不存在: {f}")
            elif f.suffix.lower() not in ATTACH_EXT:
                problems.append(f"附件类型不支持({f.suffix}): {f.name}，允许 {ATTACH_EXT}")
        if len(attach_files) > 5:
            problems.append(f"附件 {len(attach_files)} 个 > 上限 5")

        if problems and not a.force:
            print("--- 中止：先修 md ---")
            for p in problems:
                print("  !", p)
            return

        print("--- 填写 ---")
        for it in fields:
            text = mapped.get(it["title"], "")
            if not text:
                continue
            if it["ueditor"]:
                res = page.evaluate(SET_UEDITOR_JS, [it["i"], md_to_html(text)])
            else:
                res = page.evaluate(SET_TEXTAREA_JS, [it["i"], text])
            print(f"  {it['title']}: {res}")

        if attach_files and not a.no_attach:
            UPN = "() => document.querySelectorAll('.el-upload-list__item-name').length"
            before = page.evaluate(UPN)
            page.locator("input.el-upload__input").set_input_files([str(f) for f in attach_files])
            deadline = time.time() + 15
            while time.time() < deadline:
                now = page.evaluate(UPN)
                if now > before:
                    print(f"  [upload] 列表项出现（{now} 个）")
                    break
                page.wait_for_timeout(300)
            else:
                print("  [upload] 15s 内上传列表没变化，可能失败（失败快照已存）")
                fail_snapshot(page, "upload_slow")

        page.wait_for_timeout(600)
        state = page.evaluate(READ_FORM_JS)
        print("--- 回读 ---")
        for it in state["items"]:
            if it["title"] in mapped:
                print(f"  {it['title']}: {count_chars(it['text'])} 字")
        if state["attachments"]:
            print(f"  附件页显示: {state['attachments']}")

        if a.save or a.submit:
            _click_and_confirm(page, "保存草稿" if a.save else "提交")
        else:
            print("[fill] 已填但未点任何按钮（dry-run）。确认无误后加 --save 或 --submit")


def _click_and_confirm(page, label: str):
    page.locator(f".el-button:has-text('{label}')").last.click()
    if not wait_js(page, WAIT_MSG_JS, 6.0):
        print(f"[{label}] 没等到弹窗/toast")
    page.evaluate(DISMISS_BOX_JS)
    if not wait_js(page, WAIT_MSG_JS, 6.0):
        page.wait_for_timeout(400)
    toast = page.evaluate(
        "() => { const ms=document.querySelectorAll('.el-message'); return ms.length ? ms[ms.length-1].innerText.trim() : '' }")
    print(f"[{label}] 提示: {toast or '(无 toast)'}")
    fail_snapshot(page, "after_" + label)   # 可逆边界动作，留轻档做证据
    print(f"快照(轻档): {DUMPS / ('after_' + label)}")


def cmd_submit(a):
    ensure_serve()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        _, _, page = attach(pw)
        if not page.query_selector_all(".el-form-item"):
            raise SystemExit("[submit] 当前不在表单页：先 fill")
        state = page.evaluate(READ_FORM_JS)
        print("--- 当前表单 ---")
        for it in state["items"]:
            if it["title"]:
                print(f"  {it['title']}: {count_chars(it['text'])} 字")
        if not a.yes:
            raise SystemExit("[submit] 不可逆操作：核对无误后加 --yes")
        _click_and_confirm(page, "提交")
        return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="utweb.py", description="哈工程毕设系统界面驱动")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("serve", help="启动常驻浏览器（CDP）")
    s.add_argument("--headless", action="store_true")
    s.add_argument("--restore", action="store_true", help="用 session.json 恢复登录态")
    s.add_argument("--wait-login", action="store_true", help="开窗后探针等人登录，登录即返回")
    s.add_argument("--timeout", type=float, default=300, help="wait-login 超时秒数")
    s.set_defaults(f=cmd_serve)

    s = sub.add_parser("wait-login", help="探针等待登录（CDP 已启动时用）")
    s.add_argument("--timeout", type=float, default=300)
    s.set_defaults(f=cmd_wait_login)

    s = sub.add_parser("restart", help="按端口 PID 重启浏览器")
    s.add_argument("--headless", action="store_true")
    s.add_argument("--restore", action="store_true")
    s.set_defaults(f=cmd_restart)

    s = sub.add_parser("token-save", help="保存当前登录态到 session.json")
    s.set_defaults(f=cmd_token_save)

    s = sub.add_parser("status", help="当前页 + 登录态")
    s.set_defaults(f=cmd_status)

    s = sub.add_parser("list", help="API 读文档列表")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_list)

    s = sub.add_parser("audit", help="API 读审核状态")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_audit)

    s = sub.add_parser("draft-read", help="API 读当前草稿内容")
    s.add_argument("--json", action="store_true")
    s.set_defaults(f=cmd_draft_read)

    s = sub.add_parser("nav", help="跳转 hash 路由")
    s.add_argument("route")
    s.add_argument("--dump", action="store_true")
    s.add_argument("--png", action="store_true", help="快照带 png/controls")
    s.add_argument("--name")
    s.set_defaults(f=cmd_nav)

    s = sub.add_parser("dump", help="落盘当前页快照（调试）")
    s.add_argument("--name")
    s.add_argument("--png", action="store_true")
    s.add_argument("--chars", type=int, default=1200)
    s.set_defaults(f=cmd_dump)

    s = sub.add_parser("form", help="打开开题报告表单")
    s.set_defaults(f=cmd_form)

    s = sub.add_parser("fill", help="按 md 填表")
    s.add_argument("md")
    s.add_argument("--save", action="store_true", help="填完点保存草稿")
    s.add_argument("--submit", action="store_true", help="填完点提交（不可逆）")
    s.add_argument("--force", action="store_true", help="校验不过也继续填")
    s.add_argument("--no-attach", action="store_true", help="跳过附件上传")
    s.add_argument("--name")
    s.set_defaults(f=cmd_fill)

    s = sub.add_parser("submit", help="提交当前表单（需 --yes）")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(f=cmd_submit)

    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
