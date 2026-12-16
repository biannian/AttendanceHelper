# Copyright (c) iGroup China.
# All rights reserved.
"""日程新建与编辑对话框。"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Optional

from PySide6.QtCore import QDate, QTime, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QTimeEdit,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .theme import WORK_CENTER_QSS


class ScheduleEventDialog(QDialog):
    """手动创建或编辑一条个人日程。"""

    def __init__(
        self,
        event: Optional[dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("ScheduleEventDialog")
        self.setStyleSheet(WORK_CENTER_QSS)
        self._event = event or {}
        self.setWindowTitle("编辑日程" if event else "新建日程")
        self.setMinimumWidth(500)

        self.ed_title = QLineEdit()
        self.ed_title.setPlaceholderText("例如：产品规划会议")
        self.cb_type = QComboBox()
        self.cb_type.addItem("会议", "meeting")
        self.cb_type.addItem("工作安排", "work")
        self.cb_type.addItem("个人安排", "personal")

        today = QDate.currentDate()
        self.dt_start_date = QDateEdit(today)
        self.dt_start_date.setCalendarPopup(True)
        self.dt_start_date.setDisplayFormat("yyyy-MM-dd")
        self.dt_end_date = QDateEdit(today)
        self.dt_end_date.setCalendarPopup(True)
        self.dt_end_date.setDisplayFormat("yyyy-MM-dd")
        self.dt_start_date.dateChanged.connect(self._sync_end_date)

        self.tm_start = QTimeEdit(QTime(9, 0))
        self.tm_start.setDisplayFormat("HH:mm")
        self.tm_end = QTimeEdit(QTime(10, 0))
        self.tm_end.setDisplayFormat("HH:mm")
        self.ck_all_day = QCheckBox("全天日程")
        self.ck_all_day.toggled.connect(self._toggle_all_day)

        self.ed_location = QLineEdit()
        self.ed_location.setPlaceholderText("会议室 / 地址（可选）")
        self.ed_meeting_url = QLineEdit()
        self.ed_meeting_url.setPlaceholderText("https://（可选）")
        self.ed_description = QTextEdit()
        self.ed_description.setPlaceholderText("补充说明（可选）")
        self.ed_description.setFixedHeight(88)

        self.ck_remind_15 = QCheckBox("提前 15 分钟")
        self.ck_remind_5 = QCheckBox("提前 5 分钟")
        self.ck_remind_0 = QCheckBox("开始时")
        self.ck_remind_15.setChecked(True)
        self.ck_remind_5.setChecked(True)
        reminder_row = QHBoxLayout()
        reminder_row.addWidget(self.ck_remind_15)
        reminder_row.addWidget(self.ck_remind_5)
        reminder_row.addWidget(self.ck_remind_0)
        reminder_row.addStretch(1)

        form = QFormLayout()
        form.setContentsMargins(18, 16, 18, 12)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(11)
        form.addRow("标题", self.ed_title)
        form.addRow("类型", self.cb_type)
        form.addRow("开始日期", self.dt_start_date)
        form.addRow("开始时间", self.tm_start)
        form.addRow("结束日期", self.dt_end_date)
        form.addRow("结束时间", self.tm_end)
        form.addRow("", self.ck_all_day)
        form.addRow("地点", self.ed_location)
        form.addRow("会议链接", self.ed_meeting_url)
        form.addRow("提醒", reminder_row)
        form.addRow("备注", self.ed_description)

        hint = QLabel("时间按本机时区保存；与已有日程重叠时会提示，但仍允许保存。")
        hint.setObjectName("HintLabel")
        hint.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addWidget(buttons)

        if event:
            self._load_event(event)

    def _sync_end_date(self, start_date: QDate) -> None:
        """开始日期晚于结束日期时，同步结束日期，减少手动填写。"""
        if self.dt_end_date.date() < start_date:
            self.dt_end_date.setDate(start_date)

    def _toggle_all_day(self, checked: bool) -> None:
        self.tm_start.setEnabled(not checked)
        self.tm_end.setEnabled(not checked)

    def _load_event(self, event: dict[str, Any]) -> None:
        self.ed_title.setText(str(event.get("title") or ""))
        kind = str(event.get("event_type") or "work")
        index = self.cb_type.findData(kind)
        if index >= 0:
            self.cb_type.setCurrentIndex(index)

        start = datetime.fromisoformat(str(event["start_at"]).replace(" ", "T"))
        end = datetime.fromisoformat(str(event["end_at"]).replace(" ", "T"))
        self.dt_start_date.setDate(QDate(start.year, start.month, start.day))
        self.dt_end_date.setDate(QDate(end.year, end.month, end.day))
        self.tm_start.setTime(QTime(start.hour, start.minute))
        self.tm_end.setTime(QTime(end.hour, end.minute))
        self.ck_all_day.setChecked(bool(event.get("all_day")))
        self.ed_location.setText(str(event.get("location") or ""))
        self.ed_meeting_url.setText(str(event.get("meeting_url") or ""))
        self.ed_description.setPlainText(str(event.get("description") or ""))

        reminder_values = set(event.get("reminder_minutes_before") or [])
        self.ck_remind_15.setChecked(15 in reminder_values)
        self.ck_remind_5.setChecked(5 in reminder_values)
        self.ck_remind_0.setChecked(0 in reminder_values)

    def payload(self) -> dict[str, Any]:
        start_date = self.dt_start_date.date().toPython()
        end_date = self.dt_end_date.date().toPython()
        if self.ck_all_day.isChecked():
            if end_date <= start_date:
                end_date = start_date + timedelta(days=1)
            start_at = datetime.combine(start_date, datetime.min.time())
            end_at = datetime.combine(end_date, datetime.min.time())
        else:
            start_time = self.tm_start.time().toPython()
            end_time = self.tm_end.time().toPython()
            start_at = datetime.combine(start_date, start_time)
            end_at = datetime.combine(end_date, end_time)

        reminders: list[int] = []
        if self.ck_remind_15.isChecked():
            reminders.append(15)
        if self.ck_remind_5.isChecked():
            reminders.append(5)
        if self.ck_remind_0.isChecked():
            reminders.append(0)

        return {
            "title": self.ed_title.text().strip(),
            "event_type": str(self.cb_type.currentData() or "work"),
            "start_at": start_at.strftime("%Y-%m-%d %H:%M:%S"),
            "end_at": end_at.strftime("%Y-%m-%d %H:%M:%S"),
            "all_day": self.ck_all_day.isChecked(),
            "location": self.ed_location.text().strip(),
            "meeting_url": self.ed_meeting_url.text().strip(),
            "description": self.ed_description.toPlainText().strip(),
            "reminders": reminders,
        }

    def _validate_and_accept(self) -> None:
        data = self.payload()
        if not data["title"]:
            QMessageBox.warning(self, "缺少标题", "请填写日程标题。")
            self.ed_title.setFocus()
            return
        start = datetime.fromisoformat(data["start_at"])
        end = datetime.fromisoformat(data["end_at"])
        if end <= start:
            QMessageBox.warning(self, "时间无效", "结束时间必须晚于开始时间。")
            return
        if data["meeting_url"] and not data["meeting_url"].startswith(("http://", "https://")):
            QMessageBox.warning(self, "会议链接无效", "会议链接需要以 http:// 或 https:// 开头。")
            self.ed_meeting_url.setFocus()
            return
        super().accept()
