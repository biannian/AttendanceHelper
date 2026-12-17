# Copyright (c) iGroup.
# All rights reserved.
"""在本机记录助手工具和看板配置操作。

@author Kai
@date 2026/12/17 13:52
@description 保留可恢复的看板快照，其他工具只记录执行结果。
"""

from datetime import datetime
import json
from pathlib import Path
from threading import Lock
from typing import Any

# 只收集看板播放设置，明确排除考勤凭据、AI 密钥和看板令牌。
DISPLAY_FIELDS = (
    "desk_hub_ambient_sources",
    "desk_hub_ambient_command",
    "desk_hub_ambient_enabled",
    "desk_hub_ambient_idle_minutes",
    "desk_hub_ambient_rotate_minutes",
)

# 串行追加日志，避免并发工具写入时打断一行 JSON。
_AUDIT_LOCK = Lock()


def display_snapshot(config: dict[str, Any]) -> dict[str, Any]:
    """选取可恢复的看板配置。

    @param config 任一时点的配置
    @return 看板播放相关字段
    @author Kai
    @date 2026/12/17 13:52
    """
    return {field: config[field] for field in DISPLAY_FIELDS if field in config}


def append_audit(log_dir: Path, entry: dict[str, Any]) -> None:
    """将一次操作追加到本地审计日志。

    @param log_dir 当前程序的日志目录
    @param entry 已筛选的操作描述
    @author Kai
    @date 2026/12/17 13:52
    """
    line = json.dumps({"at": datetime.now().astimezone().isoformat(), **entry}, ensure_ascii=False)
    with _AUDIT_LOCK:
        log_dir.mkdir(parents=True, exist_ok=True)
        with (log_dir / "operation-audit.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")
