# Copyright (c) iGroup China.
# All rights reserved.
"""
个人日程中心业务服务。

负责输入校验、默认时长、时间冲突检测和状态流转。
数据访问统一委托给 schedule_store。

@author Kai
@date 2026/12/16
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional

from . import schedule_store


def _as_datetime(value: str | datetime) -> datetime:
    return datetime.strptime(
        schedule_store.normalize_datetime(value), "%Y-%m-%d %H:%M:%S"
    )


def _event_conflicts(
    start_at: str,
    end_at: str,
    *,
    exclude_event_id: Optional[int] = None,
) -> list[dict[str, Any]]:
    conflicts = schedule_store.list_events(
        start_at=start_at,
        end_at=end_at,
        status="scheduled",
    )
    return [
        event.to_dict()
        for event in conflicts
        if exclude_event_id is None or event.id != int(exclude_event_id)
    ]


def create_event(
    title: str,
    *,
    start_at: str,
    end_at: Optional[str] = None,
    event_type: str = "work",
    all_day: bool = False,
    location: str = "",
    meeting_url: str = "",
    description: str = "",
    source: str = "manual",
    reminders: Optional[list[int]] = None,
) -> dict[str, Any]:
    """
    创建日程。普通日程默认 60 分钟；全天日程默认覆盖一个自然日。
    冲突仅作为 warning 返回，不阻止保存。
    """
    clean_title = str(title or "").strip()
    if not clean_title:
        raise ValueError("请填写日程标题")
    if event_type not in schedule_store.EVENT_TYPES:
        raise ValueError("日程类型必须是 meeting / work / personal")

    start = _as_datetime(start_at)
    if end_at:
        end = _as_datetime(end_at)
    elif all_day:
        end = datetime.combine(start.date() + timedelta(days=1), datetime.min.time())
    else:
        end = start + timedelta(minutes=60)
    if end <= start:
        raise ValueError("结束时间必须晚于开始时间")

    reminder_values = reminders
    if reminder_values is None:
        reminder_values = [15] if event_type == "meeting" else []

    conflicts = _event_conflicts(start.isoformat(sep=" "), end.isoformat(sep=" "))
    event = schedule_store.create_event(
        clean_title,
        start_at=start.isoformat(sep=" "),
        end_at=end.isoformat(sep=" "),
        event_type=event_type,
        all_day=all_day,
        location=location,
        meeting_url=meeting_url,
        description=description,
        source=source,
        reminders=reminder_values,
    )
    return {
        "event": event.to_dict(),
        "conflicts": conflicts,
        "has_conflict": bool(conflicts),
    }


def update_event(event_id: int, **changes: Any) -> Optional[dict[str, Any]]:
    """更新指定 ID 的日程，并返回更新后的冲突信息。"""
    current = schedule_store.get_event(int(event_id))
    if current is None:
        return None

    payload = dict(changes)
    old_start = _as_datetime(current.start_at)
    old_end = _as_datetime(current.end_at)
    if "start_at" in payload and "end_at" not in payload:
        new_start = _as_datetime(payload["start_at"])
        payload["end_at"] = (new_start + (old_end - old_start)).isoformat(sep=" ")
    if "start_at" in payload:
        payload["start_at"] = _as_datetime(payload["start_at"]).isoformat(sep=" ")
    if "end_at" in payload:
        payload["end_at"] = _as_datetime(payload["end_at"]).isoformat(sep=" ")

    updated = schedule_store.update_event(int(event_id), **payload)
    if updated is None:
        return None
    conflicts = _event_conflicts(
        updated.start_at,
        updated.end_at,
        exclude_event_id=updated.id,
    )
    return {
        "event": updated.to_dict(),
        "conflicts": conflicts,
        "has_conflict": bool(conflicts),
    }


def cancel_event(event_id: int) -> Optional[dict[str, Any]]:
    event = schedule_store.set_event_status(int(event_id), "cancelled")
    return event.to_dict() if event else None


def complete_event(event_id: int) -> Optional[dict[str, Any]]:
    event = schedule_store.set_event_status(int(event_id), "completed")
    return event.to_dict() if event else None


def list_events(
    *,
    start_at: Optional[str] = None,
    end_at: Optional[str] = None,
    status: str = "scheduled",
    event_type: Optional[str] = None,
) -> list[dict[str, Any]]:
    return [
        event.to_dict()
        for event in schedule_store.list_events(
            start_at=start_at,
            end_at=end_at,
            status=status,
            event_type=event_type,
        )
    ]


def get_next_event(*, now: Optional[str] = None) -> Optional[dict[str, Any]]:
    events = schedule_store.list_upcoming(now=now, limit=1)
    return events[0].to_dict() if events else None
