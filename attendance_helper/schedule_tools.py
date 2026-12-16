# Copyright (c) iGroup China.
# All rights reserved.
"""
日程中心 AI 工具定义与执行。

该模块独立维护 schedule 工具，ai_tools.py 负责统一聚合和分发。

@author Kai
@date 2026/12/16
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Optional

from . import schedule_service


def tool_schemas() -> list[dict[str, Any]]:
    """返回日程中心可用的 OpenAI function tools schema。"""
    return [
        {
            "type": "function",
            "function": {
                "name": "create_schedule_event",
                "description": (
                    "创建个人会议、工作安排或个人日程。必须提供明确开始时间；"
                    "未提供结束时间时默认持续 60 分钟。会议默认提前 15 分钟提醒。"
                    "创建后返回时间冲突提示，但冲突不会阻止保存。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "日程标题"},
                        "event_type": {
                            "type": "string",
                            "enum": ["meeting", "work", "personal"],
                            "description": "会议、工作安排或个人安排",
                        },
                        "start_at": {
                            "type": "string",
                            "description": "本机本地时间，ISO 8601，例如 2026-12-17 15:00",
                        },
                        "end_at": {
                            "type": "string",
                            "description": "结束时间；可省略，默认开始后 60 分钟",
                        },
                        "all_day": {"type": "boolean"},
                        "location": {"type": "string"},
                        "meeting_url": {"type": "string"},
                        "description": {"type": "string"},
                        "reminder_minutes_before": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": 10080},
                            "description": "提醒提前分钟数，例如 [15, 5]；0 表示开始时",
                        },
                    },
                    "required": ["title", "start_at"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_schedule_events",
                "description": (
                    "查询个人日程。可按 date 查询某一天，或用 start_at/end_at 查询时间区间。"
                    "未提供日期时查询今天。默认只返回已安排日程。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "date": {"type": "string", "description": "日期 YYYY-MM-DD"},
                        "start_at": {"type": "string"},
                        "end_at": {"type": "string"},
                        "status": {
                            "type": "string",
                            "enum": ["scheduled", "completed", "cancelled", "all"],
                        },
                        "event_type": {
                            "type": "string",
                            "enum": ["meeting", "work", "personal"],
                        },
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_next_schedule_event",
                "description": "查询当前时间之后最近的一条未开始日程。",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "update_schedule_event",
                "description": (
                    "修改指定 ID 的个人日程。必须使用历史工具结果或用户明确提供的 event_id；"
                    "不能仅凭相似标题猜测目标。修改开始时间但未提供结束时间时保留原持续时长。"
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "event_id": {"type": "integer"},
                        "title": {"type": "string"},
                        "event_type": {
                            "type": "string",
                            "enum": ["meeting", "work", "personal"],
                        },
                        "start_at": {"type": "string"},
                        "end_at": {"type": "string"},
                        "all_day": {"type": "boolean"},
                        "location": {"type": "string"},
                        "meeting_url": {"type": "string"},
                        "description": {"type": "string"},
                        "reminder_minutes_before": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": 10080},
                        },
                    },
                    "required": ["event_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "cancel_schedule_event",
                "description": "取消指定 event_id 的日程；取消后不再触发提醒。",
                "parameters": {
                    "type": "object",
                    "properties": {"event_id": {"type": "integer"}},
                    "required": ["event_id"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "complete_schedule_event",
                "description": "将指定 event_id 的日程标记为已完成。",
                "parameters": {
                    "type": "object",
                    "properties": {"event_id": {"type": "integer"}},
                    "required": ["event_id"],
                },
            },
        },
    ]


def _date_range(value: str) -> tuple[str, str]:
    try:
        day = date.fromisoformat(str(value)[:10])
    except ValueError as exc:
        raise ValueError("date 必须是 YYYY-MM-DD") from exc
    start = datetime.combine(day, datetime.min.time())
    end = start + timedelta(days=1)
    return (
        start.strftime("%Y-%m-%d %H:%M:%S"),
        end.strftime("%Y-%m-%d %H:%M:%S"),
    )


def dispatch_tool(name: str, args: dict[str, Any]) -> Optional[dict[str, Any]]:
    """
    执行日程工具。非日程工具返回 None，交由 ai_tools 继续分发。
    """
    try:
        if name == "create_schedule_event":
            start_at = args.get("start_at")
            if not start_at:
                return {"ok": False, "error": "缺少开始时间，尚未创建日程"}
            result = schedule_service.create_event(
                str(args.get("title") or ""),
                start_at=str(start_at),
                end_at=str(args["end_at"]) if args.get("end_at") else None,
                event_type=str(args.get("event_type") or "work"),
                all_day=bool(args.get("all_day", False)),
                location=str(args.get("location") or ""),
                meeting_url=str(args.get("meeting_url") or ""),
                description=str(args.get("description") or ""),
                source="ai",
                reminders=args.get("reminder_minutes_before"),
            )
            return {
                "ok": True,
                "event": result["event"],
                "conflicts": result["conflicts"],
                "has_conflict": result["has_conflict"],
                "message": (
                    "日程已创建，但存在时间冲突"
                    if result["has_conflict"] else "日程已创建"
                ),
            }

        if name == "list_schedule_events":
            if args.get("date"):
                start_at, end_at = _date_range(str(args["date"]))
            elif args.get("start_at") and args.get("end_at"):
                start_at, end_at = str(args["start_at"]), str(args["end_at"])
            elif args.get("start_at") or args.get("end_at"):
                return {"ok": False, "error": "查询时间区间必须同时提供 start_at 和 end_at"}
            else:
                start_at, end_at = _date_range(date.today().isoformat())
            events = schedule_service.list_events(
                start_at=start_at,
                end_at=end_at,
                status=str(args.get("status") or "scheduled"),
                event_type=str(args["event_type"]) if args.get("event_type") else None,
            )
            return {"ok": True, "count": len(events), "events": events}

        if name == "get_next_schedule_event":
            event = schedule_service.get_next_event()
            return {"ok": True, "event": event, "found": event is not None}

        if name == "update_schedule_event":
            event_id = args.get("event_id")
            if event_id is None:
                return {"ok": False, "error": "缺少 event_id，未修改任何日程"}
            changes: dict[str, Any] = {}
            for key in (
                "title", "event_type", "start_at", "end_at", "all_day",
                "location", "meeting_url", "description",
            ):
                if key in args and args[key] is not None:
                    changes[key] = args[key]
            if args.get("reminder_minutes_before") is not None:
                changes["reminders"] = args["reminder_minutes_before"]
            result = schedule_service.update_event(int(event_id), **changes)
            if result is None:
                return {"ok": False, "error": f"未找到日程 ID={event_id}"}
            return {
                "ok": True,
                "event": result["event"],
                "conflicts": result["conflicts"],
                "has_conflict": result["has_conflict"],
            }

        if name in ("cancel_schedule_event", "complete_schedule_event"):
            event_id = args.get("event_id")
            if event_id is None:
                return {"ok": False, "error": "缺少 event_id，未执行操作"}
            action = (
                schedule_service.cancel_event
                if name == "cancel_schedule_event"
                else schedule_service.complete_event
            )
            event = action(int(event_id))
            if event is None:
                return {"ok": False, "error": f"未找到日程 ID={event_id}"}
            return {"ok": True, "event": event}

    except (TypeError, ValueError) as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"日程操作失败：{exc}"}
    return None
