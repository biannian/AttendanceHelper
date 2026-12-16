# Copyright (c) iGroup China.
# All rights reserved.
"""个人日程中心主窗口：月历导航 + 日/周/月列表。"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Optional

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QColor, QFont, QTextCharFormat
from PySide6.QtWidgets import (
    QCalendarWidget,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from .. import schedule_service, schedule_store
from .schedule_event_dialog import ScheduleEventDialog

TYPE_LABELS = {
    "meeting": "会议",
    "work": "工作",
    "personal": "个人",
}
TYPE_COLORS = {
    "meeting": QColor("#2563EB"),
    "work": QColor("#059669"),
    "personal": QColor("#8B5CF6"),
}
STATUS_LABELS = {
    "scheduled": "已安排",
    "completed": "已完成",
    "cancelled": "已取消",
}


class ScheduleDialog(QDialog):
    """独立日程中心窗口。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("AttendanceHelper · 日程中心")
        self.resize(980, 650)
        self.setMinimumSize(820, 520)

        self.btn_prev = QPushButton("‹")
        self.btn_prev.setFixedWidth(36)
        self.btn_today = QPushButton("今天")
        self.btn_next = QPushButton("›")
        self.btn_next.setFixedWidth(36)
        self.lbl_range = QLabel()
        self.lbl_range.setStyleSheet("font-size:16px;font-weight:700;")
        self.cb_view = QComboBox()
        self.cb_view.addItem("日视图", "day")
        self.cb_view.addItem("周视图", "week")
        self.cb_view.addItem("月视图", "month")
        self.btn_new = QPushButton("＋ 新建日程")

        toolbar = QHBoxLayout()
        toolbar.addWidget(self.btn_prev)
        toolbar.addWidget(self.btn_today)
        toolbar.addWidget(self.btn_next)
        toolbar.addSpacing(12)
        toolbar.addWidget(self.lbl_range, 1)
        toolbar.addWidget(self.cb_view)
        toolbar.addWidget(self.btn_new)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.calendar.setVerticalHeaderFormat(
            QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader
        )
        self.calendar.setMinimumWidth(280)

        self.event_list = QListWidget()
        self.event_list.setSpacing(4)
        self.event_list.setStyleSheet(
            "QListWidget{border:0;background:transparent;}"
            "QListWidget::item{padding:10px 12px;border:1px solid #E5E7EB;"
            "border-radius:10px;margin:3px 0;background:#FFFFFF;}"
            "QListWidget::item:selected{background:#EFF6FF;color:#111827;"
            "border:1px solid #93C5FD;}"
        )
        self.lbl_empty = QLabel("这段时间还没有日程。点击「新建日程」添加第一条安排。")
        self.lbl_empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_empty.setStyleSheet("color:#8A94A3;padding:24px;")

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(8, 0, 0, 0)
        right_layout.addWidget(self.event_list, 1)
        right_layout.addWidget(self.lbl_empty)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.calendar)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([300, 650])

        self.btn_refresh = QPushButton("刷新")
        self.btn_edit = QPushButton("编辑")
        self.btn_complete = QPushButton("标记完成")
        self.btn_cancel = QPushButton("取消日程")
        self.btn_close = QPushButton("关闭")
        actions = QHBoxLayout()
        actions.addWidget(self.btn_refresh)
        actions.addWidget(self.btn_edit)
        actions.addWidget(self.btn_complete)
        actions.addWidget(self.btn_cancel)
        actions.addStretch(1)
        actions.addWidget(self.btn_close)

        layout = QVBoxLayout(self)
        layout.addLayout(toolbar)
        layout.addWidget(splitter, 1)
        layout.addLayout(actions)

        self.btn_prev.clicked.connect(lambda: self._move_period(-1))
        self.btn_next.clicked.connect(lambda: self._move_period(1))
        self.btn_today.clicked.connect(self._go_today)
        self.btn_new.clicked.connect(self._create_event)
        self.btn_refresh.clicked.connect(self.reload)
        self.btn_edit.clicked.connect(self._edit_selected)
        self.btn_complete.clicked.connect(self._complete_selected)
        self.btn_cancel.clicked.connect(self._cancel_selected)
        self.btn_close.clicked.connect(self.accept)
        self.cb_view.currentIndexChanged.connect(self.reload)
        self.calendar.selectionChanged.connect(self.reload)
        self.event_list.itemDoubleClicked.connect(lambda _item: self._edit_selected())

        self.reload()

    def _selected_date(self) -> date:
        return self.calendar.selectedDate().toPython()

    def _range(self) -> tuple[datetime, datetime]:
        selected = self._selected_date()
        mode = str(self.cb_view.currentData() or "day")
        if mode == "week":
            start_day = selected - timedelta(days=selected.weekday())
            end_day = start_day + timedelta(days=7)
        elif mode == "month":
            start_day = selected.replace(day=1)
            if start_day.month == 12:
                end_day = date(start_day.year + 1, 1, 1)
            else:
                end_day = date(start_day.year, start_day.month + 1, 1)
        else:
            start_day = selected
            end_day = selected + timedelta(days=1)
        return (
            datetime.combine(start_day, datetime.min.time()),
            datetime.combine(end_day, datetime.min.time()),
        )

    def _range_label(self, start: datetime, end: datetime) -> str:
        mode = str(self.cb_view.currentData() or "day")
        if mode == "day":
            return start.strftime("%Y年%m月%d日")
        if mode == "week":
            return f"{start:%Y年%m月%d日} – {(end - timedelta(days=1)):%m月%d日}"
        return start.strftime("%Y年%m月")

    def reload(self, *_args: Any) -> None:
        start, end = self._range()
        self.lbl_range.setText(self._range_label(start, end))
        events = schedule_service.list_events(
            start_at=start.strftime("%Y-%m-%d %H:%M:%S"),
            end_at=end.strftime("%Y-%m-%d %H:%M:%S"),
            status="all",
        )
        self.event_list.clear()
        for event in events:
            self._append_event(event)
        self._refresh_calendar_markers()
        has_events = bool(events)
        self.event_list.setVisible(has_events)
        self.lbl_empty.setVisible(not has_events)

    def _refresh_calendar_markers(self) -> None:
        """在月历上用加粗和彩色日期标记有安排的日期。"""
        selected = self._selected_date()
        month_start = selected.replace(day=1)
        if month_start.month == 12:
            month_end = date(month_start.year + 1, 1, 1)
        else:
            month_end = date(month_start.year, month_start.month + 1, 1)
        events = schedule_service.list_events(
            start_at=datetime.combine(month_start, datetime.min.time()).strftime("%Y-%m-%d %H:%M:%S"),
            end_at=datetime.combine(month_end, datetime.min.time()).strftime("%Y-%m-%d %H:%M:%S"),
            status="scheduled",
        )
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        for event in events:
            start = datetime.fromisoformat(event["start_at"])
            end = datetime.fromisoformat(event["end_at"])
            cursor = start.date()
            last_day = (end - timedelta(seconds=1)).date()
            color = TYPE_COLORS.get(event["event_type"], QColor("#374151"))
            while cursor <= last_day:
                fmt = QTextCharFormat()
                fmt.setFontWeight(QFont.Weight.Bold)
                fmt.setForeground(color)
                self.calendar.setDateTextFormat(
                    QDate(cursor.year, cursor.month, cursor.day), fmt
                )
                cursor += timedelta(days=1)

    def _append_event(self, event: dict[str, Any]) -> None:
        start = datetime.fromisoformat(event["start_at"])
        end = datetime.fromisoformat(event["end_at"])
        if event.get("all_day"):
            time_text = "全天"
        elif start.date() == end.date():
            time_text = f"{start:%H:%M} – {end:%H:%M}"
        else:
            time_text = f"{start:%m-%d %H:%M} – {end:%m-%d %H:%M}"

        kind = TYPE_LABELS.get(event["event_type"], "日程")
        status = STATUS_LABELS.get(event["status"], event["status"])
        detail = [f"{time_text}  ·  {kind}  ·  {status}", event["title"]]
        if event.get("location"):
            detail.append(f"地点：{event['location']}")
        if event.get("meeting_url"):
            detail.append(f"会议链接：{event['meeting_url']}")
        reminders = event.get("reminder_minutes_before") or []
        if reminders:
            reminder_text = "、".join(
                "开始时" if value == 0 else f"提前{value}分钟"
                for value in reminders
            )
            detail.append(f"提醒：{reminder_text}")
        if event.get("description"):
            detail.append(str(event["description"]))

        item = QListWidgetItem("\n".join(detail))
        item.setData(Qt.ItemDataRole.UserRole, int(event["id"]))
        item.setForeground(
            QColor("#9CA3AF")
            if event["status"] != "scheduled"
            else TYPE_COLORS.get(event["event_type"], QColor("#374151"))
        )
        self.event_list.addItem(item)

    def _move_period(self, delta: int) -> None:
        selected = self._selected_date()
        mode = str(self.cb_view.currentData() or "day")
        if mode == "week":
            selected += timedelta(days=7 * delta)
        elif mode == "month":
            month_index = selected.year * 12 + selected.month - 1 + delta
            year, month_zero = divmod(month_index, 12)
            selected = date(year, month_zero + 1, 1)
        else:
            selected += timedelta(days=delta)
        self.calendar.setSelectedDate(QDate(selected.year, selected.month, selected.day))

    def _go_today(self) -> None:
        self.calendar.setSelectedDate(QDate.currentDate())
        self.reload()

    def _selected_event(self) -> Optional[dict[str, Any]]:
        item = self.event_list.currentItem()
        if item is None:
            return None
        event_id = item.data(Qt.ItemDataRole.UserRole)
        event = schedule_store.get_event(int(event_id))
        return event.to_dict() if event else None

    def _create_event(self) -> None:
        dialog = ScheduleEventDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            result = schedule_service.create_event(**dialog.payload(), source="manual")
        except Exception as exc:
            QMessageBox.warning(self, "创建失败", str(exc))
            return
        self.reload()
        self._show_conflicts(result.get("conflicts") or [])

    def _edit_selected(self) -> None:
        event = self._selected_event()
        if event is None:
            QMessageBox.information(self, "请选择日程", "先选择一条日程。")
            return
        if event["status"] != "scheduled":
            QMessageBox.information(self, "无法编辑", "已完成或已取消的日程不能编辑。")
            return
        dialog = ScheduleEventDialog(event, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            result = schedule_service.update_event(event["id"], **dialog.payload())
        except Exception as exc:
            QMessageBox.warning(self, "保存失败", str(exc))
            return
        self.reload()
        self._show_conflicts((result or {}).get("conflicts") or [])

    def _complete_selected(self) -> None:
        event = self._selected_event()
        if event is None:
            QMessageBox.information(self, "请选择日程", "先选择一条日程。")
            return
        if event["status"] != "scheduled":
            return
        schedule_service.complete_event(event["id"])
        self.reload()

    def _cancel_selected(self) -> None:
        event = self._selected_event()
        if event is None:
            QMessageBox.information(self, "请选择日程", "先选择一条日程。")
            return
        if event["status"] != "scheduled":
            return
        answer = QMessageBox.question(
            self,
            "取消日程",
            f"确定取消「{event['title']}」吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        schedule_service.cancel_event(event["id"])
        self.reload()

    def _show_conflicts(self, conflicts: list[dict[str, Any]]) -> None:
        if not conflicts:
            return
        lines = [
            f"• {item['title']}（{item['start_at'][11:16]}–{item['end_at'][11:16]}）"
            for item in conflicts
        ]
        QMessageBox.warning(
            self,
            "存在时间冲突",
            "日程已保存，但与以下安排时间重叠：\n\n" + "\n".join(lines),
        )
