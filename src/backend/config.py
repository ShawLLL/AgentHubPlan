"""运行配置：存储侧路径注入与项目枚举规则。

M1 的配置面只有一处（实施计划步骤 1）：

- ``MEMORY_STORAGE_PATH`` —— ``memory_store`` 所在目录，注入 ``sys.path`` 后方可 import。
  默认指向本机 storage-system。**只注入路径，不复制、不改写 storage-system 内任何文件。**

``MEMORY_DATA_ROOT``（记忆数据根，默认 ``E:\\claudeMemory``）由 ``memory_store.paths.data_root()``
自行读取，本模块不重复注入——避免两处真值。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

DEFAULT_STORAGE_PATH = r"E:\claudeProjects\my-project\Memory Project\storage-system"

# 非项目目录：Chroma 向量库的 persist 根（内含 chroma.sqlite3 与 collection 目录），
# 不是记忆项目。项目枚举必须排除，否则总览会多出一条 0 记忆的假项目。
NON_PROJECT_DIRS = frozenset({"vector"})


def storage_path() -> Path:
    """memory_store 所在目录（环境变量优先，便于指向另一份副本或测试夹）。"""
    return Path(os.environ.get("MEMORY_STORAGE_PATH", DEFAULT_STORAGE_PATH))


def ensure_storage_on_path() -> Path:
    """把 storage-system 注入 ``sys.path``，使 ``import memory_store`` 可用。

    只做路径注入，不触碰 storage-system 内的任何文件。
    """
    root = storage_path()
    if not root.is_dir():
        raise RuntimeError(
            f"存储侧目录不存在：{root}。"
            "请设置环境变量 MEMORY_STORAGE_PATH 指向 memory_store 的上级目录。"
        )
    text = str(root)
    if text not in sys.path:
        sys.path.insert(0, text)
    return root
