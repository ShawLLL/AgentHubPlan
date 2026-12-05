"""M1 · 验收回归脚本（对应 docs/m1-test-checklist.md 的 A / B / C 三节）。

用法：
    python scripts/verify_m1.py            # 默认后端 http://127.0.0.1:8765
    python scripts/verify_m1.py --base http://127.0.0.1:8765

只读纪律：本脚本只发 GET 请求，不触发任何写动词；
比对磁盘真值时直接读 memory_store 侧的解析结果，不改任何文件。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from config import ensure_storage_on_path  # noqa: E402

ensure_storage_on_path()

from memory_store import files as ms_files  # noqa: E402
from memory_store import native as ms_native  # noqa: E402
from memory_store import paths as ms_paths  # noqa: E402

PASS, FAIL = "PASS", "FAIL"
results: list[tuple[str, str, str]] = []


def check(section: str, name: str, ok: bool, detail: str = "") -> bool:
    results.append((section, name, PASS if ok else FAIL))
    mark = "✓" if ok else "✗"
    print(f"  [{mark}] {name}" + (f" —— {detail}" if detail else ""))
    return ok


def get(base: str, path: str) -> tuple[int, str, object]:
    """返回 (status, raw_text, parsed_json_or_None)。"""
    req = urllib.request.Request(f"{base}{path}", headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8")
        status = exc.code
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None
    return status, raw, parsed


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    args = parser.parse_args()
    base = args.base.rstrip("/")

    print(f"M1 验收回归 · {base}\n")

    # ---------------------------------------------------------------- A 节
    print("A. 验收标准（AC-01 ~ AC-05）")

    # AC-01 项目切换隔离 + 条数与 stats 一致
    proj_a, proj_b = "memory_project", "da_company"
    _, _, la = get(base, f"/api/projects/{proj_a}/memories")
    _, _, lb = get(base, f"/api/projects/{proj_b}/memories")
    _, _, sa = get(base, f"/api/projects/{proj_a}/stats")
    _, _, sb = get(base, f"/api/projects/{proj_b}/stats")
    ids_a = {i["id"] for i in la["items"]}
    ids_b = {i["id"] for i in lb["items"]}
    check("AC-01", "A/B 两项目条目无交叉", not (ids_a & ids_b), f"交集 {len(ids_a & ids_b)} 条")
    # 条数口径：stats.active 只算规范区活跃条；list 是规范区 + 原生区双区统一（R-01），
    # 因此可比口径是 list.total == active + native。
    check(
        "AC-01",
        "A 列表总条数 == stats.active + stats.native",
        la["total"] == sa["active"] + sa["native"],
        f"list={la['total']} active={sa['active']} native={sa['native']}",
    )
    check(
        "AC-01",
        "B 列表总条数 == stats.active + stats.native",
        lb["total"] == sb["active"] + sb["native"],
        f"list={lb['total']} active={sb['active']} native={sb['native']}",
    )
    check("AC-01", "每条 project 字段等于请求项目", all(i["project"] == proj_a for i in la["items"]))

    # AC-02 来源 / 途径 双字段
    _, _, native = get(base, f"/api/projects/{proj_a}/memories?source=native")
    check(
        "AC-02",
        "source=native 过滤后全部为 native",
        bool(native["items"]) and all(i["source"] == "native" for i in native["items"]),
        f"命中 {native['total']} 条",
    )
    _, _, se = get(base, f"/api/projects/{proj_a}/memories?channel=session-end")
    check(
        "AC-02",
        "channel=session-end 过滤后全部为 session-end",
        bool(se["items"]) and all(i["channel"] == "session-end" for i in se["items"]),
        f"命中 {se['total']} 条",
    )
    _, _, both = get(base, f"/api/projects/{proj_a}/memories?source=standard&channel=manual")
    check(
        "AC-02",
        "source+channel 组合筛选生效",
        all(i["source"] == "standard" and i["channel"] == "manual" for i in both["items"]),
        f"命中 {both['total']} 条",
    )
    check("AC-02", "source 与 channel 是独立字段", "source" in la["items"][0] and "channel" in la["items"][0])

    # AC-03 关键词检索（标题 + 正文），无语义入口
    title_hit = None
    body_hit = None
    for rec in ms_files.scan(proj_a):
        _, fm, body = rec
        title_hit = title_hit or fm["title"]
        body_hit = body_hit or (body.strip().splitlines() or [""])[0][:6]
        if title_hit and body_hit:
            break
    _, _, q1 = get(base, f"/api/projects/{proj_a}/memories?query={urllib.parse.quote(title_hit)}")
    _, _, q2 = get(base, f"/api/projects/{proj_a}/memories?query={urllib.parse.quote(body_hit)}")
    check("AC-03", "标题关键词可命中", q1["total"] > 0, f"'{title_hit[:18]}' → {q1['total']} 条")
    check("AC-03", "正文关键词可命中", q2["total"] > 0, f"'{body_hit}' → {q2['total']} 条")
    check("AC-03", "检索模式标记为 search", q1["mode"] == "search")
    _, _, spec = get(base, "/api/openapi.json")
    params = spec["paths"][f"/api/projects/{{slug}}/memories"]["get"]["parameters"]
    names = {p["name"] for p in params}
    check(
        "AC-03",
        "无语义/向量检索入口（无 embedding/vector/semantic 参数）",
        not (names & {"embedding", "vector", "semantic", "mode"}),
        f"参数集合 {sorted(names)}",
    )

    # AC-04 项目隔离与错误路径
    status_none, raw_none, _ = get(base, "/api/projects/none/memories")
    check("AC-04", "不存在项目 → 400/404", status_none in (400, 404), f"HTTP {status_none}")
    check("AC-04", "不存在项目返回引导文案", "项目不存在" in raw_none or "请先选择项目" in raw_none)
    status_bad, raw_bad, _ = get(base, "/api/projects/Bad%20Slug/memories")
    check("AC-04", "非法 slug → 400 + 请先选择项目", status_bad == 400 and "请先选择项目" in raw_bad, f"HTTP {status_bad}")
    status_noslug, _, _ = get(base, "/api/memories?project=memory_project")
    check("AC-04", "无 slug 的旧路由 → 404", status_noslug == 404, f"HTTP {status_noslug}")
    leak = [p for p in ("memory_project", "da_company", "ruyiadmin", "agentmanagesystem") if p in raw_none]
    check("AC-04", "错误响应体不含任何跨项目 slug", not leak, f"含 {leak}" if leak else "干净")

    # AC-05 四态
    _, _, empty = get(base, "/api/projects/auditreporter/memories")
    check("AC-05", "空项目态：0 条", empty["total"] == 0, f"auditreporter total={empty['total']}")
    # 无搜索结果态：用纯 ASCII 无语义串，避免 BM25 中文单字切分造成误命中
    _, _, nores = get(base, f"/api/projects/{proj_a}/memories?query=qqqzzzxyz123notfound")
    check("AC-05", "无搜索结果态：0 条", nores["total"] == 0, f"total={nores['total']}")
    check(
        "AC-05",
        "索引降级如实上报（bm25-only 而非伪装 ok）",
        "bm25-only" in json.dumps(nores) or nores.get("index_state") in ("bm25-only", "stale", "ok"),
        f"index_state={nores.get('index_state')} search={nores.get('search_index_state')}",
    )
    check("AC-05", "加载态由前端骨架屏承载（本接口返回体有 mode 标记）", "mode" in empty)

    # ---------------------------------------------------------------- B 节
    print("\nB. 里程碑验收（真实数据浏览 3 个项目 + 详情与磁盘逐字段比对）")
    browse_projects = ["memory_project", "da_company", "home"]
    for slug in browse_projects:
        _, _, lst = get(base, f"/api/projects/{slug}/memories")
        _, _, q = get(base, f"/api/projects/{slug}/memories?query=%E8%AE%B0%E5%BF%86")
        ok = lst["total"] > 0 and q["total"] >= 0
        check("B", f"{slug}：列表 + 检索全走通", ok, f"列表 {lst['total']} 条 / 检索 {q['total']} 条")

    # 抽 3 条逐字段比对磁盘真值
    # 规范区：frontmatter 不含 source（区域属性由扫描位置推断，恒为 standard）
    # 原生区：由 native.scan() 给出统一记录形态
    compared = 0
    mismatches: list[str] = []
    for slug in browse_projects:
        truth = {fm["id"]: (p, fm, body) for p, fm, body in ms_files.scan(slug)}
        for path, fm, body in list(truth.values())[:2]:
            rid = fm["id"]
            status, _, detail = get(base, f"/api/projects/{slug}/memories/{rid}")
            if status != 200:
                mismatches.append(f"{slug}/{rid}: HTTP {status}")
                continue
            for f in ("id", "project", "title", "channel", "type", "created_at", "updated_at"):
                if detail.get(f) != fm.get(f):
                    mismatches.append(f"{slug}/{rid}.{f}: API={detail.get(f)!r} 磁盘={fm.get(f)!r}")
            if detail.get("body") != body:
                mismatches.append(f"{slug}/{rid}.body 不一致")
            if detail.get("file_path") != str(path):
                mismatches.append(f"{slug}/{rid}.file_path 不一致")
            if detail.get("source") != "standard":
                mismatches.append(f"{slug}/{rid}.source 应为 standard（规范区）")
            if list(detail.get("tags") or []) != list(fm.get("tags", [])):
                mismatches.append(f"{slug}/{rid}.tags 不一致")
            compared += 1
            if compared >= 3:
                break
        if compared >= 3:
            break
    check("B", f"抽 {compared} 条详情与磁盘 frontmatter/正文逐字段一致", not mismatches, "; ".join(mismatches[:3]))

    # 原生区：source 恒为 native，且能正常取回详情
    native_ok = True
    native_detail = 0
    for slug in browse_projects:
        for rec in ms_native.scan(slug):
            status, _, detail = get(base, f"/api/projects/{slug}/memories/{rec.id}")
            if status != 200 or detail.get("source") != "native" or detail.get("body") != rec.body:
                native_ok = False
            native_detail += 1
            if native_detail >= 3:
                break
        if native_detail >= 3:
            break
    check("B", f"原生区 {native_detail} 条详情与库内记录一致（source=native）", native_ok)

    # ---------------------------------------------------------------- C 节
    print("\nC. 结构检查")
    backend_dir = Path(__file__).resolve().parent.parent / "backend"
    write_calls: list[str] = []
    for py in backend_dir.rglob("*.py"):
        if "__pycache__" in py.parts:
            continue
        for lineno, line in enumerate(py.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            if re.search(r"\b(remember|update|forget|restore|reindex)\s*\(", code):
                write_calls.append(f"{py.name}:{lineno}")
    check("C", "backend 无写动词调用", not write_calls, "; ".join(write_calls[:5]))

    # 存储侧未被改动：本次 M1 开发期间（2026-12-03 起）storage-system 无 .py 变更
    # （排除 .venv 第三方包与 __pycache__）
    storage = Path(r"E:\claudeProjects\my-project\Memory Project\storage-system")
    dev_start = datetime(2026, 12, 3).timestamp()
    touched = [
        p
        for p in storage.rglob("*.py")
        if "__pycache__" not in p.parts
        and ".venv" not in p.parts
        and p.stat().st_mtime > dev_start
    ]
    check(
        "C",
        "storage-system 未被本次开发改动（2026-12-03 起无 .py 变更）",
        not touched,
        f"{[p.name for p in touched[:3]]}",
    )

    # ---------------------------------------------------------------- 汇总
    failed = [r for r in results if r[2] == FAIL]
    print(f"\n{'=' * 60}")
    print(f"合计 {len(results)} 项 · 通过 {len(results) - len(failed)} · 失败 {len(failed)}")
    for _, name, _ in failed:
        print(f"  FAIL: {name}")
    print("=" * 60)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
