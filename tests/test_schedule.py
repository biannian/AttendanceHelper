# Copyright (c) iGroup China.
# All rights reserved.
"""
个人日程中心数据、业务规则与提醒测试。

@author Kai
@date 2026/12/16
"""

from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from attendance_helper import db, items_store, schedule_service, schedule_store
from attendance_helper.schedule_remind import evaluate_schedule_reminders


class ScheduleStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        db_path = patch.object(db, "DB_PATH", Path(temporary.name) / "schedule-test.db")
        db_path.start()
        self.addCleanup(db_path.stop)
        initialized = patch.object(db, "_INITIALIZED", False)
        initialized.start()
        self.addCleanup(initialized.stop)

    def test_create_and_read_event_with_multiple_reminders(self) -> None:
        result = schedule_service.create_event(
            "产品规划会议",
            start_at="2026-12-17T15:00",
            end_at="2026-12-17T16:00",
            event_type="meeting",
            reminders=[15, 5, 15],
            source="ai",
        )
        event = result["event"]
        self.assertFalse(result["has_conflict"])
        self.assertEqual(event["title"], "产品规划会议")
        self.assertEqual(event["event_type"], "meeting")
        self.assertEqual(event["source"], "ai")
        self.assertEqual(event["reminder_minutes_before"], [15, 5])
        self.assertEqual(
            schedule_store.get_event(event["id"]).start_at,
            "2026-12-17 15:00:00",
        )

    def test_missing_end_time_defaults_to_one_hour(self) -> None:
        result = schedule_service.create_event(
            "代码评审",
            start_at="2026-12-17 10:30",
            event_type="work",
        )
        self.assertEqual(result["event"]["end_at"], "2026-12-17 11:30:00")
        self.assertEqual(result["event"]["reminder_minutes_before"], [])

    def test_time_validation_rejects_invalid_ranges_and_empty_titles(self) -> None:
        with self.assertRaises(ValueError):
            schedule_service.create_event(
                "时间错误",
                start_at="2026-12-17 11:00",
                end_at="2026-12-17 10:00",
            )
        with self.assertRaises(ValueError):
            schedule_service.create_event(
                " ",
                start_at="2026-12-17 10:00",
                end_at="2026-12-17 11:00",
            )

    def test_range_query_uses_overlap_not_only_start_time(self) -> None:
        schedule_service.create_event(
            "跨入查询区间的会议",
            start_at="2026-12-17 09:30",
            end_at="2026-12-17 10:30",
        )
        events = schedule_service.list_events(
            start_at="2026-12-17 10:00",
            end_at="2026-12-17 11:00",
        )
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["title"], "跨入查询区间的会议")

    def test_conflicts_are_reported_but_adjacent_events_do_not_conflict(self) -> None:
        schedule_service.create_event(
            "已有会议",
            start_at="2026-12-17 09:00",
            end_at="2026-12-17 10:00",
        )
        conflict = schedule_service.create_event(
            "重叠会议",
            start_at="2026-12-17 09:30",
            end_at="2026-12-17 10:30",
        )
        adjacent = schedule_service.create_event(
            "相邻会议",
            start_at="2026-12-17 10:30",
            end_at="2026-12-17 11:30",
        )
        self.assertTrue(conflict["has_conflict"])
        self.assertEqual(conflict["conflicts"][0]["title"], "已有会议")
        self.assertFalse(adjacent["has_conflict"])

    def test_update_start_time_preserves_duration(self) -> None:
        created = schedule_service.create_event(
            "待调整会议",
            start_at="2026-12-17 13:00",
            end_at="2026-12-17 14:30",
        )["event"]
        updated = schedule_service.update_event(
            created["id"], start_at="2026-12-17 15:00"
        )
        self.assertIsNotNone(updated)
        self.assertEqual(updated["event"]["start_at"], "2026-12-17 15:00:00")
        self.assertEqual(updated["event"]["end_at"], "2026-12-17 16:30:00")

    def test_cancelled_event_is_not_listed_or_reminded(self) -> None:
        created = schedule_service.create_event(
            "取消的会议",
            start_at="2026-12-17 15:00",
            end_at="2026-12-17 16:00",
            event_type="meeting",
            reminders=[15],
        )["event"]
        schedule_service.cancel_event(created["id"])
        self.assertEqual(schedule_service.list_events(), [])
        notifications: list[tuple[str, str]] = []
        fired = evaluate_schedule_reminders(
            lambda title, body: notifications.append((title, body)),
            now=datetime(2026, 12, 17, 14, 45),
        )
        self.assertEqual(fired, [])
        self.assertEqual(notifications, [])

    def test_each_reminder_node_fires_once(self) -> None:
        created = schedule_service.create_event(
            "多提醒会议",
            start_at="2026-12-17 15:00",
            end_at="2026-12-17 16:00",
            event_type="meeting",
            reminders=[15, 5],
        )["event"]
        notifications: list[tuple[str, str]] = []

        first = evaluate_schedule_reminders(
            lambda title, body: notifications.append((title, body)),
            now=datetime(2026, 12, 17, 14, 45),
        )
        repeated = evaluate_schedule_reminders(
            lambda title, body: notifications.append((title, body)),
            now=datetime(2026, 12, 17, 14, 46),
        )
        second = evaluate_schedule_reminders(
            lambda title, body: notifications.append((title, body)),
            now=datetime(2026, 12, 17, 14, 55),
        )
        self.assertEqual(first, [created["id"]])
        self.assertEqual(repeated, [])
        self.assertEqual(second, [created["id"]])
        self.assertEqual(len(notifications), 2)
        self.assertTrue(all(title == "会议提醒" for title, _ in notifications))

    def test_ai_schedule_tools_create_query_update_and_cancel(self) -> None:
        from attendance_helper.schedule_tools import dispatch_tool

        created = dispatch_tool(
            "create_schedule_event",
            {
                "title": "AI 创建的会议",
                "event_type": "meeting",
                "start_at": "2026-12-18 14:00",
            },
        )
        self.assertTrue(created["ok"])
        self.assertEqual(created["event"]["source"], "ai")
        self.assertEqual(created["event"]["end_at"], "2026-12-18 15:00:00")
        self.assertEqual(created["event"]["reminder_minutes_before"], [15])

        event_id = created["event"]["id"]
        listed = dispatch_tool(
            "list_schedule_events", {"date": "2026-12-18"}
        )
        self.assertEqual(listed["count"], 1)

        updated = dispatch_tool(
            "update_schedule_event",
            {
                "event_id": event_id,
                "start_at": "2026-12-18 16:00",
                "reminder_minutes_before": None,
            },
        )
        self.assertTrue(updated["ok"])
        self.assertEqual(updated["event"]["end_at"], "2026-12-18 17:00:00")
        self.assertEqual(updated["event"]["reminder_minutes_before"], [15])

        cancelled = dispatch_tool(
            "cancel_schedule_event", {"event_id": event_id}
        )
        self.assertTrue(cancelled["ok"])
        self.assertEqual(cancelled["event"]["status"], "cancelled")

    def test_ai_schedule_intent_routing(self) -> None:
        from attendance_helper.ai_agent import _required_tool_for_request

        self.assertEqual(
            _required_tool_for_request("明天下午三点帮我安排一个线上会议"),
            "create_schedule_event",
        )
        self.assertEqual(
            _required_tool_for_request("我明天有什么安排"),
            "list_schedule_events",
        )
        self.assertEqual(
            _required_tool_for_request("下一场会议是什么"),
            "get_next_schedule_event",
        )
        self.assertEqual(
            _required_tool_for_request("完成会议编号 12"),
            "complete_schedule_event",
        )
        self.assertIsNone(_required_tool_for_request("怎么安排会议"))

    def test_schema_v2_upgrades_without_losing_existing_items(self) -> None:
        item = items_store.create_item("升级前的待办")
        with db.db_conn() as conn:
            conn.execute(
                "UPDATE meta SET value = '2' WHERE key = 'schema_version'"
            )

        db._INITIALIZED = False
        db.init_db()

        self.assertEqual(items_store.get_item(item.id).title, "升级前的待办")
        with db.db_conn() as conn:
            version = conn.execute(
                "SELECT value FROM meta WHERE key = 'schema_version'"
            ).fetchone()["value"]
        self.assertEqual(version, "3")
        self.assertEqual(schedule_service.list_events(), [])

    def test_legacy_items_remain_separate_and_untouched(self) -> None:
        item = items_store.create_item("旧待办")
        schedule_service.create_event(
            "新日程",
            start_at="2026-12-17 10:00",
            end_at="2026-12-17 11:00",
        )
        self.assertEqual(items_store.count_open(), 1)
        self.assertEqual(items_store.get_item(item.id).title, "旧待办")
        self.assertEqual(len(schedule_service.list_events()), 1)
        with db.db_conn() as conn:
            version = conn.execute(
                "SELECT value FROM meta WHERE key = 'schema_version'"
            ).fetchone()["value"]
        self.assertEqual(version, "3")


if __name__ == "__main__":
    unittest.main()
