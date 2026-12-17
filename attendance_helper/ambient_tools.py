# Copyright (c) iGroup China.
# All rights reserved.
"""
大屏直播画面资源的 AI 工具。

对话里的模型先自己搜公开链接，再通过这些工具把画面写入看板配置。

@author Kai
@date 2026/12/17 10:14
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from .config import load_config_dict, save_config_dict

_ROOM_TYPES = ("bilibili", "douyin", "huya", "douyu")
_SOURCE_TYPES = ("youtube", "bilibili", "douyin", "huya", "douyu", "image", "page")


def tool_schemas() -> list[dict[str, Any]]:
    """返回大屏画面资源可用的 OpenAI function tools schema。"""
    source_fields = {
        "title": {"type": "string", "description": "画面名称，例如泸沽湖星空"},
        "type": {
            "type": "string",
            "enum": list(_SOURCE_TYPES),
            "description": "平台或资源类型",
        },
        "target": {
            "type": "string",
            "description": "YouTube 视频编号或链接、直播房间号，或 https 图片/网页地址",
        },
        "category": {"type": "string", "description": "可选分类，例如星空、街景"},
    }
    return [
        {
            "type": "function",
            "function": {
                "name": "list_ambient_sources",
                "description": (
                    "查看大屏当前保存的直播和画面资源。"
                    "修改、删除前先调用，用返回的 index 指定目标。"
                ),
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "add_ambient_source",
                "description": (
                    "往大屏画面列表追加一条资源并立即保存。"
                    "只能写入搜索结果或用户给出的真实链接，不要编造房间号或视频编号。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": source_fields,
                    "required": ["title", "type", "target"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "update_ambient_source",
                "description": (
                    "按 index 修改大屏里的一条画面并立即保存。"
                    "index 必须来自 list_ambient_sources，不能凭名称猜测。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "index": {"type": "integer", "minimum": 1},
                        **source_fields,
                    },
                    "required": ["index"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "remove_ambient_source",
                "description": "按 index 删除大屏里的一条画面并立即保存。",
                "parameters": {
                    "type": "object",
                    "properties": {"index": {"type": "integer", "minimum": 1}},
                    "required": ["index"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "replace_ambient_sources",
                "description": (
                    "用一组新的画面整体替换大屏资源并立即保存。"
                    "适合用户要求换成刚搜索到的几路直播。列表里的每一条都必须有真实目标。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "sources": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": source_fields,
                                "required": ["title", "type", "target"],
                            },
                        }
                    },
                    "required": ["sources"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "set_ambient_playback",
                "description": "修改大屏何时开始播放、每个画面播放多久，以及是否启用空闲播放。",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "enabled": {"type": "boolean", "description": "没有任务时是否播放"},
                        "idle_minutes": {
                            "type": "integer",
                            "minimum": 0,
                            "maximum": 180,
                            "description": "空闲多少分钟后开始，0 表示马上播放",
                        },
                        "rotate_minutes": {
                            "type": "integer",
                            "minimum": 1,
                            "maximum": 60,
                            "description": "每个画面播放多少分钟后切换",
                        },
                    },
                },
            },
        },
    ]


def dispatch_tool(name: str, args: dict[str, Any]) -> dict[str, Any] | None:
    """
    执行大屏画面工具。

    @param name 工具名
    @param args 工具参数
    @return 结果字典；不是本模块的工具时返回 None
    """
    names = {
        "list_ambient_sources",
        "add_ambient_source",
        "update_ambient_source",
        "remove_ambient_source",
        "replace_ambient_sources",
        "set_ambient_playback",
    }
    if name not in names:
        return None
    try:
        if name == "list_ambient_sources":
            sources, using_defaults = _working_sources()
            return {
                "ok": True,
                "using_defaults": using_defaults,
                "count": len(sources),
                "sources": [_public_source(index, source) for index, source in enumerate(sources, start=1)],
            }
        if name == "set_ambient_playback":
            return _save_playback(args)
        sources, _using_defaults = _working_sources()
        if name == "add_ambient_source":
            source, error = _source_from_args(args)
            if error:
                return {"ok": False, "error": error}
            if error := _verify_new_youtube_video(source):
                return {"ok": False, "error": error}
            sources.append(source)
        elif name == "update_ambient_source":
            index = _index(args, len(sources))
            if isinstance(index, str):
                return {"ok": False, "error": index}
            previous = sources[index - 1]
            current = _public_source(index, previous)
            merged = {
                "title": args.get("title", current["title"]),
                "type": args.get("type", current["type"]),
                "target": args.get("target", current["target"]),
                "category": args.get("category", current["category"]),
            }
            if merged["type"] != current["type"] and "target" not in args:
                return {"ok": False, "error": "修改平台时需要提供新的播放地址或 ID。"}
            # 只改标题或分类时原样保留地址及其他字段，不将 URL 降成 ID。
            if isinstance(previous, dict) and merged["type"] == current["type"] and merged["target"] == current["target"]:
                if "target" in args:
                    _, error = _source_from_args(merged)
                    if error:
                        return {"ok": False, "error": error}
                sources[index - 1] = {**previous, "title": merged["title"], "category": merged["category"]}
            else:
                source, error = _source_from_args(merged)
                if error:
                    return {"ok": False, "error": error}
                if error := _verify_new_youtube_video(source):
                    return {"ok": False, "error": error}
                retained = dict(previous) if isinstance(previous, dict) else {}
                for field in ("url", "video_id", "channel_id", "room_id"):
                    retained.pop(field, None)
                sources[index - 1] = {**retained, **source}
        elif name == "remove_ambient_source":
            index = _index(args, len(sources))
            if isinstance(index, str):
                return {"ok": False, "error": index}
            sources.pop(index - 1)
        elif name == "replace_ambient_sources":
            incoming = args.get("sources")
            if not isinstance(incoming, list) or not incoming:
                return {"ok": False, "error": "sources 需要至少一条画面"}
            # 模型有时会把同一个网址简写成 ID，保留原来已保存的网址。
            existing_urls = {
                (item.get("video_id"), item.get("channel_id")): item["url"]
                for item in sources
                if isinstance(item, dict) and item.get("type") == "youtube" and item.get("url")
            }
            replaced = []
            for item in incoming:
                if not isinstance(item, dict):
                    return {"ok": False, "error": "sources 里有无法识别的条目"}
                source, error = _source_from_args(item)
                if error:
                    return {"ok": False, "error": error}
                if source["type"] == "youtube" and "url" not in source:
                    key = source.get("video_id"), source.get("channel_id")
                    if key in existing_urls:
                        source["url"] = existing_urls[key]
                if error := _verify_new_youtube_video(source):
                    return {"ok": False, "error": error}
                replaced.append(source)
            sources = replaced
        save_config_dict({"desk_hub_ambient_sources": sources}, actor="ai", operation=name)
        return {
            "ok": True,
            "message": "大屏画面已保存。设置窗口如果正开着，重新打开后才能看到这份新列表。",
            "count": len(sources),
            "sources": [_public_source(index, source) for index, source in enumerate(sources, start=1)],
        }
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"大屏画面操作失败：{exc}"}


def _catalog():
    """加载看板画面目录。源码运行时补上项目根目录。"""
    project = Path(__file__).resolve().parents[2]
    if str(project) not in sys.path:
        sys.path.insert(0, str(project))
    from desk_hub.ambient_sources import DEFAULT_AMBIENT_SOURCES, sanitize_source

    return DEFAULT_AMBIENT_SOURCES, sanitize_source


def _working_sources() -> tuple[list[Any], bool]:
    """读取原始顺序，保留现有坏条目，允许按同一索引修复。

    @return 当前列表和是否为默认配置
    @author Kai
    @date 2026/12/17 13:52
    """
    defaults, _ = _catalog()
    saved = load_config_dict().get("desk_hub_ambient_sources")
    custom = isinstance(saved, list) and bool(saved)
    return list(saved if custom else defaults), not custom


def _source_from_args(args: dict[str, Any]) -> tuple[dict | None, str]:
    """把模型给出的标题、类型和目标收成一条可保存的画面。"""
    _defaults, sanitize_source = _catalog()
    kind = str(args.get("type") or "").strip().lower()
    target = str(args.get("target") or "").strip()
    title = str(args.get("title") or "").strip()
    if kind not in _SOURCE_TYPES:
        return None, "类型只能是 youtube、bilibili、douyin、huya、douyu、image 或 page"
    if not target:
        return None, "缺少链接、视频编号或房间号"
    if not title:
        title = "YouTube" if kind == "youtube" else "画面"
    item = {
        "title": title,
        "type": kind,
        "category": str(args.get("category") or ""),
        "note": str(args.get("note") or ""),
    }
    if kind == "youtube":
        item["url" if target.startswith("https://") else "video_id"] = target
    elif kind in _ROOM_TYPES:
        item["url"] = target
        item["room_id"] = target
    else:
        item["url"] = target
    source = sanitize_source(item)
    if not source:
        if kind == "youtube":
            return None, "YouTube 视频必须是 11 位合法 ID 或官方视频链接，频道需提供完整频道 ID 或链接。"
        return None, f"无法识别这条资源：{title} / {kind} / {target}"
    return source, ""


def _verify_new_youtube_video(source: dict) -> str:
    """向 YouTube 验证新增视频允许公开嵌入，验证失败时保留原配置。

    @param source 已通过本地格式校验的资源
    @return 为空时允许保存，否则返回错误说明
    @author Kai
    @date 2026/12/17 13:52
    """
    if source.get("type") != "youtube" or not source.get("video_id"):
        return ""
    link = "https://www.youtube.com/watch?v=" + source["video_id"]
    endpoint = "https://www.youtube.com/oembed?" + urlencode({"url": link, "format": "json"})
    try:
        with urlopen(endpoint, timeout=6) as response:
            result = json.load(response)
        if result.get("type") == "video" and result.get("provider_name") == "YouTube":
            return ""
    except (URLError, OSError, ValueError, AttributeError):
        pass
    return "YouTube 未确认此视频可以公开嵌入，原画面列表未保存修改。"


def _public_source(index: int, source: Any) -> dict[str, Any]:
    """把内部画面转成模型可读的序号、名称、类型和目标。"""
    source = source if isinstance(source, dict) else {}
    kind = str(source.get("type") or "")
    if kind == "youtube":
        target = str(source.get("url") or source.get("video_id") or source.get("channel_id") or "")
    elif kind in _ROOM_TYPES:
        target = str(source.get("room_id") or "")
    else:
        target = str(source.get("url") or "")
    return {
        "index": index,
        "title": str(source.get("title") or ""),
        "type": kind,
        "target": target,
        "category": str(source.get("category") or ""),
    }


def _index(args: dict[str, Any], count: int) -> int | str:
    """校验 1 开始的画面序号。"""
    try:
        index = int(args.get("index"))
    except (TypeError, ValueError):
        return "缺少有效的 index，请先查看当前画面列表"
    if index < 1 or index > count:
        return f"index={index} 不在当前列表里，当前共 {count} 条"
    return index


def _save_playback(args: dict[str, Any]) -> dict[str, Any]:
    """保存空闲播放开关和时间。"""
    payload: dict[str, Any] = {}
    if "enabled" in args and args.get("enabled") is not None:
        payload["desk_hub_ambient_enabled"] = bool(args.get("enabled"))
    if args.get("idle_minutes") is not None:
        payload["desk_hub_ambient_idle_minutes"] = max(0, min(180, int(args["idle_minutes"])))
    if args.get("rotate_minutes") is not None:
        payload["desk_hub_ambient_rotate_minutes"] = max(1, min(60, int(args["rotate_minutes"])))
    if not payload:
        return {"ok": False, "error": "没有要修改的播放设置"}
    save_config_dict(payload, actor="ai", operation="set_ambient_playback")
    return {"ok": True, "message": "大屏播放设置已保存", "saved": payload}
