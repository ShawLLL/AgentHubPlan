"""AgentHub 工作台宿主入口（M1 · 浏览闭环）。

绑 127.0.0.1:8765（避开存储侧 MCP 与 4317 旧端口）。
启动：``python backend/main.py``
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from routers import memory_admin  # noqa: E402

app = FastAPI(
    title="AgentHub Workbench",
    version="0.1.0",
    description="AI 工具栈管理工作台 · M1 memory 浏览闭环（只读）",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
)

# 前端 Vite dev server（5173）。只放行 GET —— M1 是只读里程碑。
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

app.include_router(memory_admin.router, prefix="/api")


@app.get("/api/health", tags=["host"])
def health() -> dict[str, object]:
    """存活探针。"""
    return {"ok": True, "app": "agent-workbench", "milestone": "M1", "read_only": True}


def main() -> None:
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="info")


if __name__ == "__main__":
    main()
