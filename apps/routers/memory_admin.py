"""memory-admin 的只读路由（M1 · 浏览闭环）。

只读红线：只调用 memory_store 的 ``list`` / ``recall`` / ``stats`` 三个动词，
**绝不**调用 remember / update / forget / restore / reindex。

接口面（真相源 ``docs/m1-feature-spec.md``）：

======================================================  ====================================
GET /api/projects                                   项目列表 + 记忆条数
GET /api/projects/{slug}/memories                   记忆列表（query/source/channel 组合筛选）
GET /api/projects/{slug}/memories/{id}              单条详情全文（frontmatter 字段 + 正文）
GET /api/projects/{slug}/stats                      条数统计（P1 顶部概要）
======================================================  ====================================

错误映射（AC-04）：

- project slug 非法 → 400 + 「请先选择项目」引导
- 项目不存在       → 404
- 记录不存在       → 404
- 其余 MemoryStoreError → 500 + 脱敏摘要（不外泄路径/凭据）
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from config import NON_PROJECT_DIRS, ensure_storage_on_path

ensure_storage_on_path()

from fastapi import APIRouter, HTTPException, Query  # noqa: E402
from memory_store import list as ms_list  # noqa: E402
from memory_store import recall as ms_recall  # noqa: E402
from memory_store import stats as ms_stats  # noqa: E402
from memory_store import paths as ms_paths  # noqa: E402
from memory_store.errors import (  # noqa: E402
    MemoryStoreError,
    ProjectRequiredError,
    RecordNotFoundError,
)

router = APIRouter(tags=["memory-admin"])

VALID_SOURCES = ("standard", "native")
VALID_CHANNELS = ("manual", "session-end", "import", "ai-draft")

# 错误摘要脱敏：遮蔽常见凭据形态，避免异常信息外泄
_SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"(?i)\b(api[_-]?key|token|secret|password|authorization)\b\s*[=:]\s*\S+"),
)


def _sanitize(text: str) -> str:
    """遮蔽错误摘要中的凭据形态。"""
    out = text
    for pattern in _SECRET_PATTERNS:
        out = pattern.sub("[REDACTED]", out)
    return out


def _label_of(slug: str) -> str:
    """slug → 可读显示名（下划线转空格 + 单词首字母大写）。

    memory_project → Memory Project；da_company → Da Company。
    slug 本身始终作为稳定 key 返回，不依赖此映射。
    """
    return " ".join(word.capitalize() for word in slug.replace("-", "_").split("_") if word)


def _project_exists(slug: str) -> bool:
    """项目目录是否存在且形状合法（含 memories/ 规范区目录）。"""
    try:
        root = ms_paths.project_dir(slug)
    except ProjectRequiredError:
        raise
    return root.is_dir() and (root / "memories").is_dir()


def _require_project(slug: str) -> None:
    """项目不存在 → 404；slug 非法 → 400 + 引导。"""
    try:
        ms_paths.validate_project(slug)
    except ProjectRequiredError as exc:
        raise HTTPException(
            status_code=400,
            detail={"code": "PROJECT_REQUIRED", "message": "请先选择项目"},
        ) from exc
    if not _project_exists(slug):
        raise HTTPException(
            status_code=404,
            detail={"code": "PROJECT_NOT_FOUND", "message": f"项目不存在：{slug}"},
        )


def _record_to_item(record: Any) -> dict[str, Any]:
    """MemoryRecord → 列表项（不含正文，列表只带元信息）。"""
    return {
        "id": record.id,
        "project": record.project,
        "title": record.title,
        "source": record.source,
        "channel": record.channel,
        "type": record.type,
        "tags": list(record.tags),
        "archived": record.archived,
        "created_at": record.created_at,
        "updated_at": record.updated_at,
    }


def _stats_payload(slug: str) -> dict[str, Any]:
    try:
        s = ms_stats(project=slug)
    except MemoryStoreError as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "STATS_FAILED", "message": _sanitize(str(exc))},
        ) from exc
    return {
        "project": s.project,
        "active": s.active,
        "archived": s.archived,
        "trashed": s.trashed,
        "native": s.native,
        "last_write_at": s.last_write_at,
        "index_state": s.index_state,
    }


# ---------------------------------------------------------------------------
# GET /api/projects
# ---------------------------------------------------------------------------


@router.get("/projects")
def list_projects() -> dict[str, Any]:
    """项目列表：扫描数据根下的项目目录 + 记忆条数。

    枚举规则：目录含 ``memories/`` 规范区即视为项目；``vector``（Chroma persist 根）排除。
    """
    root = ms_paths.data_root()
    items: list[dict[str, Any]] = []
    try:
        dirs = sorted(p for p in root.iterdir() if p.is_dir())
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "DATA_ROOT_MISSING", "message": f"数据根不存在：{root}"},
        ) from exc

    for path in dirs:
        slug = path.name
        if slug in NON_PROJECT_DIRS:
            continue
        if not (path / "memories").is_dir():
            continue
        try:
            s = ms_stats(project=slug)
            payload = {
                "slug": slug,
                "label": _label_of(slug),
                "active": s.active,
                "archived": s.archived,
                "trashed": s.trashed,
                "native": s.native,
                "index_state": s.index_state,
                "last_write_at": s.last_write_at,
            }
        except MemoryStoreError:
            # 单个项目读不出来不应拖垮整个列表——如实标不可用
            payload = {
                "slug": slug,
                "label": _label_of(slug),
                "active": 0,
                "archived": 0,
                "trashed": 0,
                "native": 0,
                "index_state": "unavailable",
                "last_write_at": None,
            }
        items.append(payload)

    return {"items": items, "total": len(items), "data_root": str(root)}


# ---------------------------------------------------------------------------
# GET /api/projects/{slug}/memories
# ---------------------------------------------------------------------------


@router.get("/projects/{slug}/memories")
def list_memories(
    slug: str,
    query: str = Query(default="", description="关键词；非空时走 recall 检索"),
    source: str | None = Query(default=None, description="standard | native"),
    channel: str | None = Query(default=None, description="manual | session-end | import | ai-draft"),
) -> dict[str, Any]:
    """记忆列表：更新时间倒序；query / source / channel 可组合筛选。

    - query 非空 → ``recall(query, project=slug, limit=50)``（BM25 路径，不做语义搜索）
    - source 筛选 → 列表模式交给 ``list(source=...)``；检索模式在结果上过滤
    - channel 筛选 → ``list`` 不支持该参数，一律在内存内过滤
    """
    _require_project(slug)

    if source is not None and source not in VALID_SOURCES:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_SOURCE", "message": f"source 只能是 {VALID_SOURCES}"},
        )
    if channel is not None and channel not in VALID_CHANNELS:
        raise HTTPException(
            status_code=400,
            detail={"code": "BAD_CHANNEL", "message": f"channel 只能是 {VALID_CHANNELS}"},
        )

    mode = "search" if query.strip() else "list"
    search_index_state: str | None = None
    scores: dict[str, float] = {}
    vias: dict[str, list[str]] = {}

    try:
        if mode == "search":
            hits = ms_recall(query, project=slug, limit=50)
            records = [h.record for h in hits]
            for hit in hits:
                scores[hit.record.id] = hit.score
                vias[hit.record.id] = list(hit.via)
            if hits:
                search_index_state = hits[0].index_state
            else:
                # 无命中时检索状态无从取得，回落到 stats 的索引状态
                search_index_state = _stats_payload(slug)["index_state"]
        else:
            records = ms_list(project=slug, source=source)
    except MemoryStoreError as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "LIST_FAILED", "message": _sanitize(str(exc))},
        ) from exc

    if source is not None:
        records = [r for r in records if r.source == source]
    if channel is not None:
        records = [r for r in records if r.channel == channel]

    records.sort(key=lambda r: r.updated_at or "", reverse=True)

    items: list[dict[str, Any]] = []
    for record in records:
        item = _record_to_item(record)
        if mode == "search":
            item["score"] = scores.get(record.id)
            item["via"] = vias.get(record.id, [])
        items.append(item)

    return {
        "project": slug,
        "mode": mode,
        "items": items,
        "total": len(items),
        "index_state": _stats_payload(slug)["index_state"],
        "search_index_state": search_index_state,
    }


# ---------------------------------------------------------------------------
# GET /api/projects/{slug}/memories/{id}
# ---------------------------------------------------------------------------


@router.get("/projects/{slug}/memories/{record_id}")
def get_memory(slug: str, record_id: str) -> dict[str, Any]:
    """单条详情全文（frontmatter 字段 + 正文）。

    M1 不新增存储侧接口——在 ``list`` 结果内按 id 定位。
    """
    _require_project(slug)
    try:
        records = ms_list(project=slug)
    except MemoryStoreError as exc:
        raise HTTPException(
            status_code=500,
            detail={"code": "LIST_FAILED", "message": _sanitize(str(exc))},
        ) from exc

    for record in records:
        if record.id == record_id:
            return {
                "id": record.id,
                "project": record.project,
                "title": record.title,
                "source": record.source,
                "channel": record.channel,
                "type": record.type,
                "body": record.body,
                "tags": list(record.tags),
                "archived": record.archived,
                "created_at": record.created_at,
                "updated_at": record.updated_at,
                "file_path": record.file_path,
            }

    raise HTTPException(
        status_code=404,
        detail={"code": "RECORD_NOT_FOUND", "message": f"记录不存在：{record_id}"},
    )


# ---------------------------------------------------------------------------
# GET /api/projects/{slug}/stats
# ---------------------------------------------------------------------------


@router.get("/projects/{slug}/stats")
def get_stats(slug: str) -> dict[str, Any]:
    """条数统计（P1 顶部概要）。"""
    _require_project(slug)
    return _stats_payload(slug)
