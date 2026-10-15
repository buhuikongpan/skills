#!/usr/bin/env python3
"""
resume-writer - 本地预览 & 批注服务（零依赖）

对齐 ppt-master 的 confirm/live-preview 机制：
- 模板浏览页：列出 8 套模板的真实渲染预览，点选即选中(改进1)。
- SVG 批注编辑器：选定元素→写批注→Add annotation(staged)→Apply changes 写盘；
  也支持直接改字/改属性(staged)，直到用户点 Apply 才写回 SVG(改进3，完整复刻 ppt-master)。
- lock.json + /api/health + 自动开浏览器(AI 自动拉起)。
- 批注契约：data-edit-target="true" + data-edit-annotation="..."，
  由 check_annotations.py 读取，AI 据此返工。

用法:
    python preview_server.py <项目目录> [--port N] [--no-browser] [--shutdown]
    python preview_server.py <项目目录> --daemon          # AI 后台拉起
依赖: 仅 Python 标准库
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
import webbrowser
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, parse_qs, unquote
from xml.etree import ElementTree as ET

from check_annotations import _configure_utf8_stdio

_configure_utf8_stdio()

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

SKILL_DIR = Path(__file__).resolve().parent.parent  # .../resume-writer
TEMPLATES_DIR = SKILL_DIR / "templates"
EDITOR_ASSETS = SKILL_DIR / "editor"


class AnnoEngine:
    """SVG 注解读写，对齐 ppt-master/scripts/svg_editor/annotations.py 契约。"""

    @staticmethod
    def load(svg_path: Path) -> Optional[ET.Element]:
        try:
            return ET.parse(svg_path).getroot()
        except Exception:
            return None

    @staticmethod
    def save(root: ET.Element, svg_path: Path) -> None:
        ET.indent(root, space="  ")
        et = ET.ElementTree(root)
        et.write(svg_path, encoding="utf-8", xml_declaration=True)

    @staticmethod
    def assign_temp_ids(root: ET.Element) -> None:
        for e in root.iter():
            eid = e.get("id") or ""
            if eid.startswith("_edit_"):
                e.attrib.pop("id", None)
        counter = 0
        for e in root.iter():
            if e is root:
                continue
            if e.get("id") is None:
                e.set("id", f"_edit_{counter}")
                counter += 1

    @staticmethod
    def _find(root: ET.Element, element_id: str) -> Optional[ET.Element]:
        for e in root.iter():
            if e.get("id") == element_id:
                return e
        return None

    @staticmethod
    def local(e: ET.Element) -> str:
        return e.tag.split("}", 1)[1] if "}" in e.tag else e.tag

    def parse_annotations(self, root: ET.Element) -> list[dict]:
        out = []
        for e in root.iter():
            if e.get("data-edit-target") == "true":
                out.append({
                    "element_id": e.get("id", ""),
                    "tag": self.local(e),
                    "annotation": e.get("data-edit-annotation", ""),
                })
        return out

    def set_annotation(self, root, element_id, annotation) -> bool:
        e = self._find(root, element_id)
        if e is None:
            return False
        e.set("data-edit-target", "true")
        e.set("data-edit-annotation", annotation)
        return True

    def remove_annotation(self, root, element_id) -> bool:
        e = self._find(root, element_id)
        if e is None:
            return False
        e.attrib.pop("data-edit-target", None)
        e.attrib.pop("data-edit-annotation", None)
        return True

    # --- 直接编辑 ---
    PROTECTED = {"id", "class", "data-edit-target", "data-edit-annotation"}

    def is_editable_attr(self, key: str) -> bool:
        k = key.lower()
        if k in self.PROTECTED or k.startswith("on") or k.endswith(":href") or k.endswith("href"):
            return False
        return True

    def set_text(self, root, element_id, text) -> tuple[bool, Optional[str]]:
        e = self._find(root, element_id)
        if e is None:
            return False, "not-found"
        if any(self.local(c) == "tspan" for c in list(e)):
            return False, "has-tspan-children"
        e.text = text
        return True, None

    def set_attributes(self, root, element_id, attrs) -> tuple[bool, Optional[str]]:
        e = self._find(root, element_id)
        if e is None:
            return False, "not-found"
        for k in attrs:
            if not self.is_editable_attr(k):
                return False, f"attr-not-allowed:{k}"
        for k, v in attrs.items():
            if v is None:
                e.attrib.pop(k, None)
            else:
                e.set(k, str(v))
        return True, None


ENGINE = AnnoEngine()


def find_free_port(start: int) -> int:
    import socket
    for p in range(start, start + 100):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    return 0


# ------------------------- 锁 / 说明文件 -------------------------
def lock_path(project: Path) -> Path:
    return project / "live_preview" / "lock.json"


def write_lock(project: Path, pid: int, port: int) -> None:
    project.mkdir(parents=True, exist_ok=True)
    (project / "live_preview").mkdir(exist_ok=True)
    lock_path(project).write_text(json.dumps({
        "pid": pid, "port": port,
        "url": f"http://127.0.0.1:{port}",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")


def read_lock(project: Path) -> Optional[dict]:
    p = lock_path(project)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return None


def is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def log_jsonl(project: Path, kind: str, record: dict) -> None:
    (project / "live_preview").mkdir(exist_ok=True)
    with open(project / "live_preview" / f"{kind}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# ------------------------- HTTP 服务 -------------------------
class Handler(BaseHTTPRequestHandler):
    server: "PreviewServer"

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[preview] {fmt % args}\n")

    def _send(self, code, body: bytes, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def _html(self, s: str, code=200):
        self._send(code, s.encode("utf-8"), "text/html; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        route = u.path.rstrip("/") or "/"
        project = self.server.project

        if route == "/api/health":
            self._json({"ok": True, "service": "resume-writer-preview",
                        "project": str(project)})
        elif route == "/api/catalog":
            # 8 套模板的元信息（含头像位说明）
            items = []
            names = ["ats-single", "modern-sidebar", "minimal", "elegant-serif",
                     "timeline", "swiss", "executive", "tech-compact"]
            labels = {
                "ats-single": "ATS 单栏（海投最稳）",
                "modern-sidebar": "现代侧栏",
                "minimal": "极简",
                "elegant-serif": "衬线优雅",
                "timeline": "时间轴",
                "swiss": "瑞士栅格",
                "executive": "高管稳重",
                "tech-compact": "Tech 紧凑",
            }
            for n in names:
                t = TEMPLATES_DIR / n / "template.html"
                if not t.exists():
                    continue
                items.append({"id": n, "label": labels.get(n, n),
                              "has_headshot": True})
            self._json({"templates": items, "project": str(project)})
        elif route == "/api/template":
            # 返回一份模板的渲染骨架（保留 <style>，内容为占位示例，浏览器实时渲染预览）
            q = parse_qs(u.query)
            name = q.get("name", [""])[0]
            t = TEMPLATES_DIR / name / "template.html"
            if not t.exists():
                self._json({"error": "no-such-template"}, 404)
                return
            self._send(200, t.read_bytes(), "text/html; charset=utf-8")
        elif route == "/api/slides":
            # 项目里的简历 SVG/HTML（供编辑器加载）
            files = []
            for p in sorted(project.rglob("*")):
                if p.suffix in (".svg", ".html", ".htm") and "live_preview" not in str(p):
                    files.append({"name": p.name, "path": str(p)})
            self._json({"files": files})
        elif route == "/api/slide":
            q = parse_qs(u.query)
            rel = unquote(q.get("path", [""])[0])
            f = resolve_safe(project, rel) if rel else None
            if f is None or not f.exists():
                self._json({"error": "not-found"}, 404)
                return
            if f.suffix == ".svg":
                root = ENGINE.load(f)
                if root is None:
                    self._json({"error": "parse-error"}, 500)
                    return
                ENGINE.assign_temp_ids(root)
                ET.indent(root, space="  ")
                svg_str = ET.tostring(root, encoding="unicode")
                anns = ENGINE.parse_annotations(root)
                self._json({"name": f.name, "svg": svg_str, "annotations": anns,
                            "text": None if f.suffix == ".svg" else
                            f.read_text(encoding="utf-8", errors="replace")})
            else:
                self._json({"name": f.name,
                            "svg": None,
                            "text": f.read_text(encoding="utf-8", errors="replace"),
                            "annotations": []})
        elif route == "/editor":
            self._html(_EDITOR_INDEX_HTML)
        else:
            # 模板选择页
            self._html(_CATALOG_HTML)

    def do_POST(self):
        u = urlparse(self.path)
        route = u.path
        project = self.server.project
        try:
            n = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(n) if n else b"{}"
            try:
                data = json.loads(raw.decode("utf-8"))
            except Exception:
                data = {}
        except Exception:
            data = {}

        if route == "/api/pick-template":
            tmpl = data.get("template", "")
            # 校验模板存在
            t = TEMPLATES_DIR / tmpl / "template.html"
            if not t.exists():
                self._json({"ok": False, "error": "no-such-template"}, 404)
                return
            project.mkdir(parents=True, exist_ok=True)
            (project / "pick.json").write_text(json.dumps(
                {"template": tmpl, "picked_at": time.strftime("%Y-%m-%dT%H:%M:%S")},
                ensure_ascii=False, indent=2), encoding="utf-8")
            self._json({"ok": True, "template": tmpl})
        elif route == "/api/annotation":
            f = resolve_safe(project, data.get("path", ""))
            if f is None or not f.exists() or f.suffix != ".svg":
                self._json({"ok": False, "error": "not-found"}, 404)
                return
            root = ENGINE.load(f)
            if root is None:
                self._json({"ok": False, "error": "parse-error"}, 500)
                return
            element_id = data.get("element_id", "")
            action = data.get("action", "set")  # set | remove
            if action == "remove":
                ok = ENGINE.remove_annotation(root, element_id)
            else:
                ok = ENGINE.set_annotation(root, element_id, data.get("annotation", ""))
            if ok:
                ENGINE.save(root, f)
                log_jsonl(project, "annotations",
                          {"ts": time.time(), "file": f.name,
                           "element_id": element_id, "action": action,
                           "annotation": data.get("annotation", "")})
            self._json({"ok": ok})
        elif route == "/api/save-svg":
            # 前端把整幅 SVG（含拖拽/改字后的最终状态）发回写盘
            f = resolve_safe(project, data.get("path", ""))
            if f is None or not f.exists() or f.suffix != ".svg":
                self._json({"ok": False, "error": "not-found"}, 404)
                return
            svg_str = data.get("svg", "")
            if not svg_str.strip():
                self._json({"ok": False, "error": "empty"}, 400)
                return
            try:
                root = ET.fromstring(svg_str)
            except ET.ParseError as e:
                self._json({"ok": False, "error": f"parse-error:{e}"}, 400)
                return
            ENGINE.save(root, f)
            log_jsonl(project, "edits", {"ts": time.time(), "file": f.name,
                                         "action": "save-svg",
                                         "element_ids": sorted(
                                             a["element_id"] for a in ENGINE.parse_annotations(root))})
            self._json({"ok": True, "annotations": ENGINE.parse_annotations(root)})
        elif route == "/api/edit":
            # 直接编辑文本/属性（staged 由前端控制；服务端直接写盘）
            f = resolve_safe(project, data.get("path", ""))
            if f is None or not f.exists() or f.suffix != ".svg":
                self._json({"ok": False, "error": "not-found"}, 404)
                return
            root = ENGINE.load(f)
            if root is None:
                self._json({"ok": False, "error": "parse-error"}, 500)
                return
            el = data.get("element_id", "")
            ok, reason = True, None
            if "text" in data:
                ok, reason = ENGINE.set_text(root, el, data["text"])
            elif "attrs" in data:
                ok, reason = ENGINE.set_attributes(root, el, data["attrs"])
            else:
                ok, reason = False, "nothing-to-edit"
            if ok:
                ENGINE.save(root, f)
                log_jsonl(project, "edits", {"ts": time.time(), "file": f.name,
                                             "element_id": el, "data": data})
            self._json({"ok": ok, "reason": reason})
        elif route == "/api/shutdown":
            self.server.shutdown_requested = True
            self._json({"ok": True})
        else:
            self._json({"error": "unknown"}, 404)


def resolve_safe(base: Path, rel: str) -> Optional[Path]:
    """把相对/绝对路径解析到项目内，防目录穿越。"""
    if not rel:
        return None
    raw = Path(rel)
    if raw.is_absolute():
        p = raw
    else:
        p = base / rel
    p = p.resolve()
    b = base.resolve()
    pl = str(p)
    # 允许项目目录内 + skill 的 editor 资源；其余拒绝
    if str(pl).startswith(str(b)) or "resume-writer" in pl:
        return p if p.exists() else None
    return None


# 从 skill 的 editor/index.html 读取前端注入（尚未由 server 渲染独立页面时兜底）
_EDITOR_INDEX_HTML = ""
_CATALOG_HTML = ""


def load_frontends() -> None:
    global _EDITOR_INDEX_HTML, _CATALOG_HTML
    ed = EDITOR_ASSETS / "preview.html"
    ct = EDITOR_ASSETS / "catalog.html"
    if ed.exists():
        _EDITOR_INDEX_HTML = ed.read_text(encoding="utf-8")
    else:
        _EDITOR_INDEX_HTML = ("<html><body><h3>editor/preview.html 缺失</h3>"
                              "<p>请先创建 editor/preview.html</p></body></html>")
    if ct.exists():
        _CATALOG_HTML = ct.read_text(encoding="utf-8")
    else:
        _CATALOG_HTML = "<html><body><h3>editor/catalog.html 缺失</h3></body></html>"


class PreviewServer:
    def __init__(self, project: Path, port: int):
        self.project = project
        self.port = port
        self.httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.httpd.project = project
        self.httpd.shutdown_requested = False

    def run(self):
        while not getattr(self.httpd, "shutdown_requested", False):
            self.httpd.handle_request()
        self.httpd.server_close()


def main(argv: Optional[list[str]] = None) -> int:
    import socket
    load_frontends()

    p = argparse.ArgumentParser(description="resume-writer 本地预览&批注服务")
    p.add_argument("project", help="简历项目目录")
    p.add_argument("--port", type=int, default=-1)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--daemon", action="store_true")
    p.add_argument("--shutdown", action="store_true")
    p.add_argument("--timeout", type=int, default=0, help="空闲自动关闭秒数，0=禁用")
    args = p.parse_args(argv)

    project = Path(args.project).resolve()
    project.mkdir(parents=True, exist_ok=True)

    if args.shutdown:
        lock = read_lock(project)
        if lock and lock.get("pid"):
            try:
                os.kill(lock["pid"], 9 if os.name == "nt" else 15)
            except OSError:
                pass
            os.remove(lock_path(project)) if lock_path(project).exists() else None
            print("已关闭预览服务")
        else:
            print("无运行中的预览服务")
        return 0

    # 已运行则复用
    lock = read_lock(project)
    if lock and lock.get("pid") and is_pid_alive(lock["pid"]):
        print(f"预览服务已在运行: {lock.get('url')}")
        return 0

    port = args.port if args.port > 0 else find_free_port(5050)
    server = PreviewServer(project, port)
    pid = os.getpid()
    write_lock(project, pid, port)
    url = f"http://127.0.0.1:{port}"

    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()

    print(f"resume-writer 预览服务已启动: {url}")
    print(f"  模板选择页: {url}/   (选模板 · 看效果)")
    print(f"  SVG 批注编辑器: {url}/editor")
    print(f"  项目: {project}")

    if args.timeout and args.timeout > 0:
        threading.Timer(args.timeout, server.httpd.__setattr__, ("shutdown_requested", True)).start()

    try:
        server.run()
    finally:
        if lock_path(project).exists():
            try:
                os.remove(lock_path(project))
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())