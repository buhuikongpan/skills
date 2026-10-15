#!/usr/bin/env python3
"""
resume-writer - 密度 / 篇幅检测

生成后运行：判断内容是否过密（材料太多导致简历拥挤），需要的话提示是否取舍。

输入：facts.yaml（或直接传各段 bullet 数）
用法：
    python density_check.py <facts.yaml>
    python density_check.py --bullets 工作=4 工作=5 项目=6 技能=20 --pages double

输出建议：
    - 每段超限 bullet 数
    - 技能/内容密度是否过高
    - 是否建议询问用户取舍
依赖: 仅标准库 + PyYAML（无则退化用纯文本粗粒度）
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


# 通用建议阈值（中文简历）
# 工作/项目每段 bullet 建议上限
BULLET_CAP = 5
# 技能总数建议上限
SKILL_CAP = 22
# 工作段数与项目段数合计，超过提示篇幅
SECTION_CAP = 6


def analyze(facts: dict, pages: str = "single") -> list[str]:
    issues = []
    total_work = 0
    total_project = 0
    total_skill_terms = 0

    work = facts.get("work") or []
    project = facts.get("project") or []
    skills = facts.get("skills") or {}

    for role in work:
        b = role.get("bullets") or []
        total_work += len(b)

    for p in project:
        b = p.get("bullets") or []
        total_project += len(b)

    for cat, terms in skills.items():
        if isinstance(terms, list):
            total_skill_terms += len(terms)
        elif isinstance(terms, str):
            total_skill_terms += len([x for x in re.split(r"[、,，]", terms) if x.strip()])

    # 1. 单段 bullet 过多
    dense_roles = []
    for role in work:
        if len(role.get("bullets") or []) > BULLET_CAP:
            dense_roles.append(f"{role.get('company') or role.get('title') or '?'}({len(role.get('bullets'))}条)")
    for p in project:
        if len(p.get("bullets") or []) > BULLET_CAP:
            dense_roles.append(f"{p.get('name') or '?'}({len(p.get('bullets'))}条)")
    if dense_roles:
        issues.append(f"单段 bullet 过多：{'、'.join(dense_roles)}，建议每段精简到 {BULLET_CAP} 条以内（可问用户取舍）。")

    # 2. 总经历段数
    total_sections = len(work) + len(project)
    if total_sections > SECTION_CAP:
        issues.append(f"经历段数较多（工作{len(work)}+项目{len(project)}={total_sections}），容易挤满；建议取舍或合并。")

    # 3. 技能过多
    if total_skill_terms > SKILL_CAP:
        issues.append(f"技能总数偏多（{total_skill_terms}项，建议 ≤{SKILL_CAP}），可保留与目标岗位强相关、去掉冗余。")

    # 4. 总 bullet 数 × 权重 预估篇幅（粗略）
    weighted = total_work * 1.0 + total_project * 0.9
    cap = 12 if pages == "single" else 24
    if weighted > cap:
        issues.append(f"内容总量偏大（约 {weighted:.0f} 条等效 bullet，{pages}页建议 ≤{cap}），可能过密，建议删减弱相关项。")

    return issues


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("path", nargs="?", help="facts.yaml 路径")
    p.add_argument("--pages", default="single", choices=["single", "double"])
    p.add_argument("--bullets", action="append", default=[],
                   help="格式 段名=数量，可多次")
    args = p.parse_args(argv)

    facts: dict = {}
    if args.path:
        fp = Path(args.path)
        if fp.exists():
            if HAS_YAML:
                try:
                    facts = yaml.safe_load(fp.read_text(encoding="utf-8")) or {}
                except Exception as e:
                    print(f"[warn] yaml 解析失败({e})，用空事实继续")
            else:
                print("[warn] 未安装 PyYAML，改用 --bullets 传参")
        else:
            print(f"[warn] 文件不存在: {args.path}")

    # 允许 --bullets 覆盖/补充
    if args.bullets:
        facts.setdefault("work", [])
        facts.setdefault("project", [])
        for item in args.bullets:
            name, _, num = item.partition("=")
            try:
                n = int(num)
            except ValueError:
                continue
            if name in ("work", "工作", "w"):
                facts["work"].append({"company": "w", "bullets": [""] * n})
            elif name in ("project", "项目", "p"):
                facts["project"].append({"name": "项目", "bullets": [""] * n})

    issues = analyze(facts, args.pages)
    if issues:
        print("\n".join(f"- {i}" for i in issues))
        print("\n→ 内容可能过密，建议询问用户是否对简历做取舍/精简（我方给出候选删减项）。")
        return 1  # 有密度问题 → 非零退出，提示询问取舍
    print("密度正常，无需取舍。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())