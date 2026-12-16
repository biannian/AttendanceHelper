# Copyright (c) iGroup China.
# All rights reserved.
"""
个人日程提醒调度。

按每个 reminder 节点独立去重；只提醒尚未开始的日程，
并允许程序在同一天重启后补发已经到点的提醒。

@author Kai
@date 2026/12/16
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable, Optional

from . import schedule_store


def evaluate_schedule_reminders(
    notify: Callable[[str, str], None],
    *,
    now: Optional[datetime] = None,
) -> list[int]:
    """
    扫描已到提醒时间的日程提醒节点。

    同一提醒节点对同一日程开始时间只触发一次。
    过期日程不补发；同一天内程序重启漏掉的提醒可以补发。
    """
    current = now or datetime.now()
    fired_event_ids: list[int] = []

    for event, reminder in schedule_store.list_reminder_targets():
        try:
            start = datetime.strptime(event.start_at, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue

        due = start - timedelta(minutes=reminder.minutes_before)
        if due > current:
            continue
        if due.date() != current.date():
            continue

        # 提前提醒只对尚未开始的日程有效；0 分钟提醒允许在开始后 60 秒内补发。
        if start < current:
            if reminder.minutes_before != 0 or current - start > timedelta(minutes=1):
                continue

        if not schedule_store.mark_reminder_fired(
            reminder.id,
            event.start_at,
            fired_at=current.strftime("%Y-%m-%d %H:%M:%S"),
        ):
            continue

        lines = [event.title, start.strftime("%Y-%m-%d %H:%M")]
        if event.location:
            lines.append(f"地点：{event.location}")
        if event.meeting_url:
            lines.append(f"会议链接：{event.meeting_url}")
        if event.description:
            lines.append(event.description)
        title = "会议提醒" if event.event_type == "meeting" else "日程提醒"
        notify(title, "\n".join(lines))
        fired_event_ids.append(event.id)

    return fired_event_ids
