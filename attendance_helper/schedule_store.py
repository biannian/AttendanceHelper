# Copyright (c) iGroup China.
# All rights reserved.
"""
个人日程中心 SQLite 存取。

日程与 items（待办事项）分表保存，支持会议、工作安排和个人安排。
时间统一保存为本机本地时间，格式 YYYY-MM-DD HH:MM:SS。

@author Kai
@date 2026/12/16
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from .db import db_conn, init_db

EVENT_TYPES = {"meeting", "work", "personal"}
EVENT_STATUSES = {"scheduled", "completed", "cancelled"}
EVENT_SOURCES = {"manual", "ai"}


def normalize_datetime(value: str | datetime) -> str:
    """将 ISO 日期/时间统一为本地无时区秒精度字符串。"""
    if isinstance(value, datetime):
        parsed = value
    else:
        raw = str(value or "").strip()
        if not raw:
            raise ValueError("日程时间不能为空")
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(raw)
        except ValueError as exc:
            raise ValueError(f"无效的日期时间：{value}") from exc
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone().replace(tzinfo=None)
    return parsed.replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


def _now_iso() -> str:
    return datetime.now().replace(microsecond=0).strftime("%Y-%m-%d %H:%M:%S")


def _normalize_reminders(values: Optional[list[int]]) -> list[int]:
    if values is None:
        return []
    normalized: list[int] = []
    for value in values:
        minutes = int(value)
        if minutes < 0 or minutes > 10080:
            raise ValueError("提醒提前分钟数必须在 0 到 10080 之间")
        if minutes not in normalized:
            normalized.append(minutes)
    return sorted(normalized, reverse=True)


@dataclass(frozen=True)
class ScheduleReminder:
    id: int
    event_id: int
    minutes_before: int
    enabled: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "event_id": self.event_id,
            "minutes_before": self.minutes_before,
            "enabled": self.enabled,
        }


@dataclass(frozen=True)
class ScheduleEvent:
    id: int
    title: str
    event_type: str
    start_at: str
    end_at: str
    all_day: bool
    location: str
    meeting_url: str
    description: str
    status: str
    source: str
    created_at: str
    updated_at: str
    reminders: tuple[ScheduleReminder, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "event_type": self.event_type,
            "start_at": self.start_at,
            "end_at": self.end_at,
            "all_day": self.all_day,
            "location": self.location,
            "meeting_url": self.meeting_url,
            "description": self.description,
            "status": self.status,
            "source": self.source,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "reminders": [item.to_dict() for item in self.reminders],
            "reminder_minutes_before": [
                item.minutes_before for item in self.reminders if item.enabled
            ],
        }


def _row_to_reminder(row: Any) -> ScheduleReminder:
    return ScheduleReminder(
        id=int(row["id"]),
        event_id=int(row["event_id"]),
        minutes_before=int(row["minutes_before"]),
        enabled=bool(row["enabled"]),
    )


def _row_to_event(
    row: Any,
    reminders: tuple[ScheduleReminder, ...] = (),
) -> ScheduleEvent:
    return ScheduleEvent(
        id=int(row["id"]),
        title=str(row["title"]),
        event_type=str(row["event_type"]),
        start_at=str(row["start_at"]),
        end_at=str(row["end_at"]),
        all_day=bool(row["all_day"]),
        location=str(row["location"] or ""),
        meeting_url=str(row["meeting_url"] or ""),
        description=str(row["description"] or ""),
        status=str(row["status"]),
        source=str(row["source"]),
        created_at=str(row["created_at"]),
        updated_at=str(row["updated_at"]),
        reminders=reminders,
    )


def _load_reminders(conn: Any, event_ids: list[int]) -> dict[int, tuple[ScheduleReminder, ...]]:
    if not event_ids:
        return {}
    placeholders = ",".join("?" for _ in event_ids)
    rows = conn.execute(
        f"""
        SELECT * FROM schedule_reminders
        WHERE event_id IN ({placeholders})
        ORDER BY minutes_before DESC, id ASC
        """,
        event_ids,
    ).fetchall()
    grouped: dict[int, list[ScheduleReminder]] = {}
    for row in rows:
        reminder = _row_to_reminder(row)
        grouped.setdefault(reminder.event_id, []).append(reminder)
    return {key: tuple(value) for key, value in grouped.items()}


def _validate_event_values(
    title: str,
    event_type: str,
    start_at: str,
    end_at: str,
    source: str,
) -> tuple[str, str, str, str, str]:
    clean_title = str(title or "").strip()
    if not clean_title:
        raise ValueError("日程标题不能为空")
    kind = str(event_type or "work").strip().lower()
    if kind not in EVENT_TYPES:
        raise ValueError(f"不支持的日程类型：{kind}")
    start = normalize_datetime(start_at)
    end = normalize_datetime(end_at)
    if end <= start:
        raise ValueError("结束时间必须晚于开始时间")
    origin = str(source or "manual").strip().lower()
    if origin not in EVENT_SOURCES:
        raise ValueError(f"不支持的日程来源：{origin}")
    return clean_title, kind, start, end, origin


def create_event(
    title: str,
    *,
    start_at: str,
    end_at: str,
    event_type: str = "work",
    all_day: bool = False,
    location: str = "",
    meeting_url: str = "",
    description: str = "",
    source: str = "manual",
    reminders: Optional[list[int]] = None,
) -> ScheduleEvent:
    """创建日程及其提醒配置。"""
    init_db()
    clean_title, kind, start, end, origin = _validate_event_values(
        title, event_type, start_at, end_at, source
    )
    reminder_values = _normalize_reminders(reminders)
    now = _now_iso()
    with db_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO schedule_events(
                title, event_type, start_at, end_at, all_day,
                location, meeting_url, description, status, source,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'scheduled', ?, ?, ?)
            """,
            (
                clean_title,
                kind,
                start,
                end,
                1 if all_day else 0,
                str(location or "").strip(),
                str(meeting_url or "").strip(),
                str(description or "").strip(),
                origin,
                now,
                now,
            ),
        )
        event_id = int(cursor.lastrowid)
        for minutes in reminder_values:
            conn.execute(
                """
                INSERT INTO schedule_reminders(event_id, minutes_before, enabled)
                VALUES (?, ?, 1)
                """,
                (event_id, minutes),
            )
        row = conn.execute(
            "SELECT * FROM schedule_events WHERE id = ?", (event_id,)
        ).fetchone()
        reminder_rows = conn.execute(
            "SELECT * FROM schedule_reminders WHERE event_id = ? ORDER BY minutes_before DESC",
            (event_id,),
        ).fetchall()
    return _row_to_event(row, tuple(_row_to_reminder(r) for r in reminder_rows))


def get_event(event_id: int) -> Optional[ScheduleEvent]:
    """按 ID 查询日程。"""
    init_db()
    with db_conn() as conn:
        row = conn.execute(
            "SELECT * FROM schedule_events WHERE id = ?", (int(event_id),)
        ).fetchone()
        if row is None:
            return None
        reminder_rows = conn.execute(
            "SELECT * FROM schedule_reminders WHERE event_id = ? ORDER BY minutes_before DESC",
            (int(event_id),),
        ).fetchall()
    return _row_to_event(row, tuple(_row_to_reminder(r) for r in reminder_rows))


def list_events(
    *,
    start_at: Optional[str] = None,
    end_at: Optional[str] = None,
    status: str = "scheduled",
    event_type: Optional[str] = None,
) -> list[ScheduleEvent]:
    """
    按时间区间查询日程，使用区间重叠条件而非仅按开始日期筛选。
    status=all 时返回全部状态。
    """
    init_db()
    clauses: list[str] = []
    params: list[Any] = []
    if start_at:
        clauses.append("end_at > ?")
        params.append(normalize_datetime(start_at))
    if end_at:
        clauses.append("start_at < ?")
        params.append(normalize_datetime(end_at))
    if status != "all":
        if status not in EVENT_STATUSES:
            raise ValueError(f"不支持的日程状态：{status}")
        clauses.append("status = ?")
        params.append(status)
    if event_type:
        if event_type not in EVENT_TYPES:
            raise ValueError(f"不支持的日程类型：{event_type}")
        clauses.append("event_type = ?")
        params.append(event_type)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    with db_conn() as conn:
        rows = conn.execute(
            f"SELECT * FROM schedule_events{where} ORDER BY all_day DESC, start_at ASC, id ASC",
            params,
        ).fetchall()
        ids = [int(row["id"]) for row in rows]
        reminder_map = _load_reminders(conn, ids)
    return [
        _row_to_event(row, reminder_map.get(int(row["id"]), ()))
        for row in rows
    ]


def list_upcoming(
    *,
    now: Optional[str] = None,
    limit: int = 10,
) -> list[ScheduleEvent]:
    """查询当前时刻之后尚未开始的已安排日程。"""
    current = normalize_datetime(now or datetime.now())
    init_db()
    with db_conn() as conn:
        rows = conn.execute(
            """
            SELECT * FROM schedule_events
            WHERE status = 'scheduled' AND start_at >= ?
            ORDER BY start_at ASC, id ASC LIMIT ?
            """,
            (current, max(1, min(100, int(limit)))),
        ).fetchall()
        ids = [int(row["id"]) for row in rows]
        reminder_map = _load_reminders(conn, ids)
    return [
        _row_to_event(row, reminder_map.get(int(row["id"]), ()))
        for row in rows
    ]


def update_event(event_id: int, **changes: Any) -> Optional[ScheduleEvent]:
    """
    更新日程。只更新显式传入的字段；reminders=[] 表示清空提醒。
    """
    allowed = {
        "title", "event_type", "start_at", "end_at", "all_day",
        "location", "meeting_url", "description",
    }
    unknown = set(changes) - allowed - {"reminders"}
    if unknown:
        raise ValueError(f"不允许更新的字段：{', '.join(sorted(unknown))}")
    current = get_event(event_id)
    if current is None:
        return None
    values: dict[str, Any] = {
        "title": current.title,
        "event_type": current.event_type,
        "start_at": current.start_at,
        "end_at": current.end_at,
        "all_day": current.all_day,
        "location": current.location,
        "meeting_url": current.meeting_url,
        "description": current.description,
    }
    values.update({key: value for key, value in changes.items() if key != "reminders"})
    clean_title, kind, start, end, _ = _validate_event_values(
        values["title"], values["event_type"], values["start_at"],
        values["end_at"], current.source,
    )
    reminder_values = (
        _normalize_reminders(changes["reminders"])
        if "reminders" in changes else None
    )
    now = _now_iso()
    with db_conn() as conn:
        conn.execute(
            """
            UPDATE schedule_events
            SET title = ?, event_type = ?, start_at = ?, end_at = ?,
                all_day = ?, location = ?, meeting_url = ?, description = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                clean_title, kind, start, end, 1 if values["all_day"] else 0,
                str(values["location"] or "").strip(),
                str(values["meeting_url"] or "").strip(),
                str(values["description"] or "").strip(),
                now, int(event_id),
            ),
        )
        if reminder_values is not None:
            conn.execute(
                "DELETE FROM schedule_reminders WHERE event_id = ?", (int(event_id),)
            )
            for minutes in reminder_values:
                conn.execute(
                    """
                    INSERT INTO schedule_reminders(event_id, minutes_before, enabled)
                    VALUES (?, ?, 1)
                    """,
                    (int(event_id), minutes),
                )
    return get_event(event_id)


def set_event_status(event_id: int, status: str) -> Optional[ScheduleEvent]:
    """将日程标记为 scheduled / completed / cancelled。"""
    if status not in EVENT_STATUSES:
        raise ValueError(f"不支持的日程状态：{status}")
    init_db()
    with db_conn() as conn:
        cursor = conn.execute(
            "UPDATE schedule_events SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now_iso(), int(event_id)),
        )
        if int(cursor.rowcount or 0) == 0:
            return None
    return get_event(event_id)


def list_reminder_targets() -> list[tuple[ScheduleEvent, ScheduleReminder]]:
    """读取所有有效日程及启用的提醒节点，供调度器扫描。"""
    init_db()
    with db_conn() as conn:
        rows = conn.execute(
            """
            SELECT e.*, r.id AS reminder_id, r.event_id AS reminder_event_id,
                   r.minutes_before, r.enabled
            FROM schedule_events e
            JOIN schedule_reminders r ON r.event_id = e.id
            WHERE e.status = 'scheduled' AND r.enabled = 1
            ORDER BY e.start_at ASC, r.minutes_before DESC
            """
        ).fetchall()
    result: list[tuple[ScheduleEvent, ScheduleReminder]] = []
    for row in rows:
        event = _row_to_event(row)
        reminder = ScheduleReminder(
            id=int(row["reminder_id"]),
            event_id=int(row["reminder_event_id"]),
            minutes_before=int(row["minutes_before"]),
            enabled=bool(row["enabled"]),
        )
        result.append((event, reminder))
    return result


def mark_reminder_fired(
    reminder_id: int,
    occurrence_start_at: str,
    *,
    fired_at: Optional[str] = None,
) -> bool:
    """原子写入提醒日志；相同提醒和日程发生时间只允许成功一次。"""
    init_db()
    with db_conn() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO schedule_reminder_log(
                reminder_id, occurrence_start_at, fired_at
            ) VALUES (?, ?, ?)
            """,
            (
                int(reminder_id),
                normalize_datetime(occurrence_start_at),
                normalize_datetime(fired_at or datetime.now()),
            ),
        )
        return int(cursor.rowcount or 0) > 0
