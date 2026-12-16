# Copyright (c) iGroup China.
# All rights reserved.
"""
统一个人工作中心。

将日程与待办放在同一入口、同一视觉体系中展示。
数据仍分别存储在 schedule_events 与 items 表，不做破坏性合并。
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Optional

from PySide6.QtCore import QDate, QDateTime, QTime, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .. import items_store, schedule_service, schedule_store
from .schedule_event_dialog import ScheduleEventDialog


WORK_CENTER_QSS = """
QDialog#WorkCenter {
    background: #0B1220;
    color: #E5EDF7;
    font-family: "Microsoft YaHei UI", "Segoe UI";
    font-size: 13px;
}
QFrame#HeaderCard, QFrame#MetricCard, QFrame#SectionCard {
    background: #111C2E;
    border: 1px solid #22334A;
    border-radius: 16px;
}
QLabel { background: transparent; color: #E5EDF7; }
QLabel#Eyebrow { color: #7F93AB; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
QLabel#PageTitle { color: #F8FAFC; font-size: 25px; font-weight: 800; }
QLabel#PageSubtitle, QLabel#Muted { color: #91A2B8; font-size: 12px; }
QLabel#MetricValue { color: #F8FAFC; font-size: 23px; font-weight: 800; }
QLabel#MetricLabel { color: #91A2B8; font-size: 11px; font-weight: 600; }
QLabel#SectionTitle { color: #F8FAFC; font-size: 16px; font-weight: 750; }
QLabel#SectionCount { color: #91A2B8; font-size: 11px; }
QLabel#WeekDay { color: #91A2B8; font-size: 10px; }
QLabel#WeekDate { color: #F8FAFC; font-size: 16px; font-weight: 700; }
QPushButton {
    background: #1A2A40;
    color: #DCE7F5;
    border: 1px solid #2A3D56;
    border-radius: 9px;
    padding: 8px 13px;
    font-weight: 600;
}
QPushButton:hover { background: #243A55; border-color: #466487; }
QPushButton:pressed { background: #162438; }
QPushButton#PrimaryButton {
    background: #3B82F6;
    color: white;
    border: 1px solid #3B82F6;
    padding: 9px 17px;
}
QPushButton#PrimaryButton:hover { background: #5594FA; border-color: #5594FA; }
QPushButton#QuietButton {
    background: transparent;
    border: 1px solid transparent;
    color: #9FB0C5;
}
QPushButton#QuietButton:hover { background: #1A2A40; border-color: #2A3D56; color: #F8FAFC; }
QPushButton#FilterButton {
    background: transparent;
    border: 1px solid transparent;
    color: #91A2B8;
    padding: 7px 15px;
}
QPushButton#FilterButton:checked {
    background: #1E3A5F;
    color: #93C5FD;
    border: 1px solid #315B8A;
}
QPushButton#WeekButton {
    background: #111C2E;
    border: 1px solid #22334A;
    border-radius: 12px;
    min-height: 56px;
    padding: 6px 10px;
}
QPushButton#WeekButton:checked {
    background: #1E3A5F;
    border: 1px solid #4C8BD6;
    color: #FFFFFF;
}
QFrame#WorkItemCard {
    background: #111C2E;
    border: 1px solid #22334A;
    border-radius: 13px;
}
QFrame#WorkItemCard:hover { border-color: #3A5678; background: #142238; }
QLabel#TimePill {
    background: #1D3552;
    color: #9CC7FF;
    border-radius: 8px;
    padding: 6px 8px;
    font-size: 11px;
    font-weight: 750;
    min-width: 54px;
}
QLabel#TaskPill {
    background: #173B37;
    color: #78DCC0;
    border-radius: 8px;
    padding: 6px 8px;
    font-size: 11px;
    font-weight: 750;
    min-width: 54px;
}
QLabel#ItemTitle { color: #F1F5F9; font-size: 13px; font-weight: 700; }
QLabel#ItemMeta { color: #91A2B8; font-size: 11px; }
QPushButton#DoneButton {
    background: #173B37;
    color: #78DCC0;
    border: 1px solid #24584F;
    padding: 6px 11px;
}
QPushButton#DoneButton:hover { background: #205249; }
QPushButton#MoreButton {
    background: transparent;
    border: 1px solid transparent;
    color: #91A2B8;
    padding: 5px 9px;
    font-size: 16px;
}
QPushButton#MoreButton:hover { background: #243A55; border-color: #2A3D56; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #31445D; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #49617F; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QLineEdit, QTextEdit, QComboBox, QDateTimeEdit, QTimeEdit, QSpinBox {
    background: #0D1726;
    color: #E5EDF7;
    border: 1px solid #2A3D56;
    border-radius: 8px;
    padding: 8px;
    selection-background-color: #315B8A;
}
QComboBox QAbstractItemView, QMenu {
    background: #142238;
    color: #E5EDF7;
    border: 1px solid #2A3D56;
    selection-background-color: #24476E;
}
QMenu::item { padding: 7px 24px 7px 12px; }
QMenu::item:selected { background: #24476E; }
QDialogButtonBox QPushButton { min-width: 88px; }
"""


class WorkItemDialog(QDialog):
    """创建待办事项，保留旧 items 表的提醒语义。"""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("新建待办")
        self.setMinimumWidth(460)
        self.setStyleSheet(WORK_CENTER_QSS)

        self.ed_title = QLineEdit()
        self.ed_title.setPlaceholderText("例如：整理本周项目进度")
        self.ed_notes = QTextEdit()
        self.ed_notes.setPlaceholderText("补充说明（可选）")
        self.ed_notes.setFixedHeight(76)

        self.cb_reminder = QComboBox()
        self.cb_reminder.addItem("不设置提醒", "none")
        self.cb_reminder.addItem("指定时间提醒", "fixed")
        self.cb_reminder.addItem("截止前提醒", "before_due")
        self.cb_reminder.addItem("每个工作日提醒", "workday")

        self.dt_remind = QDateTimeEdit(QDateTime.currentDateTime().addSecs(3600))
        self.dt_remind.setCalendarPopup(True)
        self.dt_remind.setDisplayFormat("yyyy-MM-dd HH:mm")

        self.dt_due = QDateTimeEdit(QDateTime.currentDateTime().addSecs(86400))
        self.dt_due.setCalendarPopup(True)
        self.dt_due.setDisplayFormat("yyyy-MM-dd HH:mm")

        self.sp_before = QSpinBox()
        self.sp_before.setRange(0, 10080)
        self.sp_before.setValue(30)
        self.sp_before.setSuffix(" 分钟前")

        self.tm_workday = QTimeEdit(QTime(9, 0))
        self.tm_workday.setDisplayFormat("HH:mm")

        self.stack = QStackedWidget()
        no_reminder = QLabel("此待办不会主动提醒，可随时在工作中心查看。")
        no_reminder.setObjectName("Muted")
        no_reminder.setWordWrap(True)
        no_reminder.setMinimumHeight(42)
        self.stack.addWidget(no_reminder)

        fixed_page = QWidget()
        fixed_layout = QFormLayout(fixed_page)
        fixed_layout.addRow("提醒时间", self.dt_remind)
        self.stack.addWidget(fixed_page)

        due_page = QWidget()
        due_layout = QFormLayout(due_page)
        due_layout.addRow("截止时间", self.dt_due)
        due_layout.addRow("提前提醒", self.sp_before)
        self.stack.addWidget(due_page)

        workday_page = QWidget()
        workday_layout = QFormLayout(workday_page)
        workday_layout.addRow("提醒时间", self.tm_workday)
        self.stack.addWidget(workday_page)

        self.cb_reminder.currentIndexChanged.connect(self.stack.setCurrentIndex)

        form = QFormLayout()
        form.addRow("待办内容", self.ed_title)
        form.addRow("提醒方式", self.cb_reminder)
        form.addRow("", self.stack)
        form.addRow("备注", self.ed_notes)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        title = QLabel("把需要完成的事情记下来")
        title.setStyleSheet("font-size:18px;font-weight:750;color:#F8FAFC;")
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _validate(self) -> None:
        if not self.ed_title.text().strip():
            QMessageBox.warning(self, "缺少内容", "请填写待办内容。")
            self.ed_title.setFocus()
            return
        mode = self.cb_reminder.currentData()
        if mode == "before_due" and self.sp_before.value() < 0:
            QMessageBox.warning(self, "提醒设置无效", "提前分钟数不能小于 0。")
            return
        super().accept()

    def payload(self) -> dict[str, Any]:
        mode = str(self.cb_reminder.currentData() or "none")
        data: dict[str, Any] = {
            "title": self.ed_title.text().strip(),
            "kind": "todo",
            "due_at": None,
            "remind_at": None,
            "remind_mode": "fixed",
            "before_minutes": 30,
            "workday_time": None,
            "notes": self.ed_notes.toPlainText().strip(),
        }
        if mode == "fixed":
            data["remind_at"] = self.dt_remind.dateTime().toPython().strftime("%Y-%m-%d %H:%M:%S")
        elif mode == "before_due":
            data["remind_mode"] = "before_due"
            data["due_at"] = self.dt_due.dateTime().toPython().strftime("%Y-%m-%d %H:%M:%S")
            data["before_minutes"] = self.sp_before.value()
        elif mode == "workday":
            data["remind_mode"] = "workday"
            data["workday_time"] = self.tm_workday.time().toString("HH:mm")
        return data


class WorkCenterDialog(QDialog):
    """
    日程与待办的统一工作中心。

    左侧日期导航与统一筛选，主区域将时间日程和待办放在同一页面。
    日程与待办仍使用各自的数据表，避免破坏既有提醒和 AI 能力。
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("WorkCenter")
        self.setWindowTitle("工作中心 · AttendanceHelper")
        self.resize(1060, 760)
        self.setMinimumSize(880, 620)
        self.setStyleSheet(WORK_CENTER_QSS)

        self._selected_date = date.today()
        self._filter = "all"
        self._week_buttons: list[QPushButton] = []

        # Header
        eyebrow = QLabel("PERSONAL WORKSPACE")
        eyebrow.setObjectName("Eyebrow")
        page_title = QLabel("工作中心")
        page_title.setObjectName("PageTitle")
        subtitle = QLabel("日程与待办，一处管理。")
        subtitle.setObjectName("PageSubtitle")

        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        title_col.addWidget(eyebrow)
        title_col.addWidget(page_title)
        title_col.addWidget(subtitle)

        self.btn_create = QPushButton("＋ 新建")
        self.btn_create.setObjectName("PrimaryButton")
        create_menu = QMenu(self.btn_create)
        create_event_action = create_menu.addAction("新建日程")
        create_task_action = create_menu.addAction("新建待办")
        create_event_action.triggered.connect(self._create_event)
        create_task_action.triggered.connect(self._create_task)
        self.btn_create.setMenu(create_menu)

        header = QFrame()
        header.setObjectName("HeaderCard")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(22, 18, 22, 18)
        header_layout.addLayout(title_col, 1)
        header_layout.addWidget(self.btn_create, 0, Qt.AlignmentFlag.AlignVCenter)

        # Summary cards
        self.metric_events = self._make_metric("今日安排", "0", "已安排的日程", "#60A5FA")
        self.metric_tasks = self._make_metric("待完成", "0", "尚未完成的待办", "#4FD1A5")
        self.metric_next = self._make_metric("下一场", "--:--", "最近一条日程", "#A78BFA")
        metrics = QHBoxLayout()
        metrics.setSpacing(12)
        for card in (self.metric_events, self.metric_tasks, self.metric_next):
            metrics.addWidget(card, 1)

        # Date navigation and week strip
        self.btn_prev = QPushButton("‹")
        self.btn_prev.setObjectName("QuietButton")
        self.btn_prev.setFixedWidth(38)
        self.btn_today = QPushButton("今天")
        self.btn_today.setObjectName("QuietButton")
        self.btn_next = QPushButton("›")
        self.btn_next.setObjectName("QuietButton")
        self.btn_next.setFixedWidth(38)
        self.lbl_date = QLabel()
        self.lbl_date.setStyleSheet("font-size:17px;font-weight:750;color:#F8FAFC;")
        date_row = QHBoxLayout()
        date_row.addWidget(self.btn_prev)
        date_row.addWidget(self.btn_today)
        date_row.addWidget(self.btn_next)
        date_row.addSpacing(10)
        date_row.addWidget(self.lbl_date, 1)

        self.week_row = QHBoxLayout()
        self.week_row.setSpacing(8)

        self.filter_buttons: dict[str, QPushButton] = {}
        filter_row = QHBoxLayout()
        filter_row.setSpacing(4)
        for key, label in (("all", "全部"), ("events", "日程"), ("tasks", "待办")):
            button = QPushButton(label)
            button.setObjectName("FilterButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, value=key: self._set_filter(value))
            self.filter_buttons[key] = button
            filter_row.addWidget(button)
        filter_row.addStretch(1)
        self.filter_buttons["all"].setChecked(True)

        # Unified content area
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 0, 0, 12)
        self.content_layout.setSpacing(16)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.content)

        self.btn_close = QPushButton("关闭")
        self.btn_close.setObjectName("QuietButton")
        footer = QHBoxLayout()
        footer.addStretch(1)
        footer.addWidget(self.btn_close)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(14)
        layout.addWidget(header)
        layout.addLayout(metrics)
        layout.addLayout(date_row)
        layout.addLayout(self.week_row)
        layout.addLayout(filter_row)
        layout.addWidget(self.scroll, 1)
        layout.addLayout(footer)

        self.btn_prev.clicked.connect(lambda: self._shift_date(-1))
        self.btn_next.clicked.connect(lambda: self._shift_date(1))
        self.btn_today.clicked.connect(self._go_today)
        self.btn_close.clicked.connect(self.accept)

        self._render_week()
        self.reload()

    def _make_metric(self, title: str, value: str, hint: str, accent: str) -> QFrame:
        card = QFrame()
        card.setObjectName("MetricCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.setSpacing(4)
        top = QHBoxLayout()
        label = QLabel(title)
        label.setObjectName("MetricLabel")
        dot = QLabel("●")
        dot.setStyleSheet(f"color:{accent};font-size:10px;")
        top.addWidget(dot)
        top.addWidget(label)
        top.addStretch(1)
        value_label = QLabel(value)
        value_label.setObjectName("MetricValue")
        hint_label = QLabel(hint)
        hint_label.setObjectName("Muted")
        layout.addLayout(top)
        layout.addWidget(value_label)
        layout.addWidget(hint_label)
        card._value_label = value_label  # type: ignore[attr-defined]
        card._hint_label = hint_label  # type: ignore[attr-defined]
        return card

    def _week_start(self) -> date:
        return self._selected_date - timedelta(days=self._selected_date.weekday())

    def _render_week(self) -> None:
        while self.week_row.count():
            item = self.week_row.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._week_buttons.clear()
        start = self._week_start()
        weekday_names = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
        for offset, name in enumerate(weekday_names):
            current = start + timedelta(days=offset)
            button = QPushButton()
            button.setObjectName("WeekButton")
            button.setCheckable(True)
            button.setChecked(current == self._selected_date)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setText(f"{name}\n{current.day:02d}")
            button.clicked.connect(
                lambda checked=False, selected=current: self._select_date(selected)
            )
            self.week_row.addWidget(button, 1)
            self._week_buttons.append(button)
        self.lbl_date.setText(
            self._selected_date.strftime("%Y年%m月%d日")
            + "  ·  "
            + ("今天" if self._selected_date == date.today() else self._selected_date.strftime("%A"))
        )

    def _select_date(self, selected: date) -> None:
        self._selected_date = selected
        self._render_week()
        self.reload()

    def _shift_date(self, days: int) -> None:
        self._select_date(self._selected_date + timedelta(days=days))

    def _go_today(self) -> None:
        self._select_date(date.today())

    def _set_filter(self, value: str) -> None:
        self._filter = value
        for key, button in self.filter_buttons.items():
            button.setChecked(key == value)
        self.reload()

    def _clear_content(self) -> None:
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def reload(self) -> None:
        """刷新所选日期的日程和待办。"""
        start = datetime.combine(self._selected_date, time.min)
        end = start + timedelta(days=1)
        start_text = start.strftime("%Y-%m-%d %H:%M:%S")
        end_text = end.strftime("%Y-%m-%d %H:%M:%S")

        events = schedule_service.list_events(
            start_at=start_text,
            end_at=end_text,
            status="scheduled",
        )
        tasks = items_store.list_items(status="open", today_only=False)
        tasks.sort(key=self._task_sort_key)

        self.metric_events._value_label.setText(str(len(events)))  # type: ignore[attr-defined]
        self.metric_tasks._value_label.setText(str(len(tasks)))  # type: ignore[attr-defined]
        next_event = None
        now = datetime.now()
        for event in events:
            event_start = datetime.fromisoformat(event["start_at"])
            event_end = datetime.fromisoformat(event["end_at"])
            if event_end > now:
                next_event = event
                break
        if next_event:
            next_start = datetime.fromisoformat(next_event["start_at"])
            value = "进行中" if next_start <= now else next_start.strftime("%H:%M")
            self.metric_next._value_label.setText(value)  # type: ignore[attr-defined]
            self.metric_next._hint_label.setText(next_event["title"][:22])  # type: ignore[attr-defined]
        else:
            self.metric_next._value_label.setText("--:--")  # type: ignore[attr-defined]
            self.metric_next._hint_label.setText("暂无后续日程")  # type: ignore[attr-defined]

        self._clear_content()
        if self._filter in ("all", "events"):
            self._add_section(
                "日程安排",
                f"{len(events)} 条",
                events,
                self._event_card,
                empty_title="今天还没有日程",
                empty_hint="把会议、评审和工作安排放进时间线。",
                empty_action=self._create_event,
            )
        if self._filter in ("all", "tasks"):
            self._add_section(
                "待办清单",
                f"{len(tasks)} 条未完成",
                tasks,
                self._task_card,
                empty_title="待办清单已清空",
                empty_hint="目前没有需要处理的待办，保持这个状态。",
                empty_action=self._create_task,
            )

    @staticmethod
    def _task_sort_key(item: items_store.ItemRecord) -> tuple[int, str]:
        stamp = item.due_at or item.remind_at
        return (0, str(stamp)) if stamp else (1, str(item.created_at))

    def _add_section(
        self,
        title: str,
        count_text: str,
        records: list[Any],
        card_builder,
        *,
        empty_title: str,
        empty_hint: str,
        empty_action,
    ) -> None:
        section = QFrame()
        section.setObjectName("SectionCard")
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(17, 15, 17, 17)
        section_layout.setSpacing(10)

        heading = QHBoxLayout()
        label = QLabel(title)
        label.setObjectName("SectionTitle")
        count = QLabel(count_text)
        count.setObjectName("SectionCount")
        heading.addWidget(label)
        heading.addWidget(count)
        heading.addStretch(1)
        section_layout.addLayout(heading)

        if not records:
            empty = QFrame()
            empty.setStyleSheet(
                "QFrame{background:#0D1726;border:1px dashed #2A3D56;border-radius:11px;}"
            )
            empty_layout = QVBoxLayout(empty)
            empty_layout.setContentsMargins(16, 15, 16, 15)
            empty_layout.setSpacing(5)
            title_label = QLabel(empty_title)
            title_label.setStyleSheet("font-size:13px;font-weight:700;color:#DCE7F5;")
            hint_label = QLabel(empty_hint)
            hint_label.setObjectName("Muted")
            action = QPushButton("＋ 新建")
            action.setObjectName("QuietButton")
            action.clicked.connect(empty_action)
            empty_layout.addWidget(title_label)
            empty_layout.addWidget(hint_label)
            empty_layout.addWidget(action, 0, Qt.AlignmentFlag.AlignLeft)
            section_layout.addWidget(empty)
        else:
            for record in records:
                section_layout.addWidget(card_builder(record))
        self.content_layout.addWidget(section)

    def _event_card(self, event: dict[str, Any]) -> QFrame:
        card = QFrame()
        card.setObjectName("WorkItemCard")
        row = QHBoxLayout(card)
        row.setContentsMargins(13, 11, 12, 11)
        row.setSpacing(12)

        start = datetime.fromisoformat(event["start_at"])
        end = datetime.fromisoformat(event["end_at"])
        if event.get("all_day"):
            time_text = "全天"
        elif start.date() == end.date():
            time_text = start.strftime("%H:%M")
        else:
            time_text = start.strftime("%m-%d\n%H:%M")

        time_label = QLabel(time_text)
        time_label.setObjectName("TimePill")
        time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        time_label.setMinimumWidth(58)
        row.addWidget(time_label, 0, Qt.AlignmentFlag.AlignVCenter)

        details = QVBoxLayout()
        details.setSpacing(4)
        title = QLabel(event["title"])
        title.setObjectName("ItemTitle")
        meta_parts = [({"meeting": "会议", "work": "工作安排", "personal": "个人安排"}.get(event["event_type"], "日程"))]
        meta_parts.append(f"{start:%H:%M}–{end:%H:%M}" if not event.get("all_day") else "全天")
        if event.get("location"):
            meta_parts.append(str(event["location"]))
        if event.get("meeting_url"):
            meta_parts.append("线上会议")
        meta = QLabel("  ·  ".join(meta_parts))
        meta.setObjectName("ItemMeta")
        details.addWidget(title)
        details.addWidget(meta)
        row.addLayout(details, 1)

        done = QPushButton("完成")
        done.setObjectName("DoneButton")
        done.clicked.connect(lambda _checked=False, eid=int(event["id"]): self._complete_event(eid))
        row.addWidget(done)

        more = QPushButton("···")
        more.setObjectName("MoreButton")
        menu = QMenu(more)
        edit = menu.addAction("编辑日程")
        cancel = menu.addAction("取消日程")
        edit.triggered.connect(lambda _checked=False, eid=int(event["id"]): self._edit_event(eid))
        cancel.triggered.connect(lambda _checked=False, eid=int(event["id"]): self._cancel_event(eid))
        more.setMenu(menu)
        row.addWidget(more)
        return card

    def _task_card(self, item: items_store.ItemRecord) -> QFrame:
        card = QFrame()
        card.setObjectName("WorkItemCard")
        row = QHBoxLayout(card)
        row.setContentsMargins(13, 11, 12, 11)
        row.setSpacing(12)

        pill = QLabel("待办")
        pill.setObjectName("TaskPill")
        pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(pill, 0, Qt.AlignmentFlag.AlignVCenter)

        details = QVBoxLayout()
        details.setSpacing(4)
        title = QLabel(item.title or "未命名待办")
        title.setObjectName("ItemTitle")
        if item.due_at:
            meta_text = f"截止 {item.due_at[:16]}"
        elif item.remind_at:
            meta_text = f"提醒 {item.remind_at[:16]}"
        elif item.remind_mode == items_store.REMIND_WORKDAY and item.workday_time:
            meta_text = f"每个工作日 {item.workday_time}"
        else:
            meta_text = "未设置时间 · 可随时处理"
        if item.notes:
            meta_text += f"  ·  {item.notes.strip()[:48]}"
        meta = QLabel(meta_text)
        meta.setObjectName("ItemMeta")
        meta.setWordWrap(True)
        details.addWidget(title)
        details.addWidget(meta)
        row.addLayout(details, 1)

        done = QPushButton("完成")
        done.setObjectName("DoneButton")
        done.clicked.connect(lambda _checked=False, iid=item.id: self._complete_task(iid))
        row.addWidget(done)

        more = QPushButton("···")
        more.setObjectName("MoreButton")
        menu = QMenu(more)
        delete = menu.addAction("删除待办")
        delete.triggered.connect(lambda _checked=False, iid=item.id: self._delete_task(iid))
        more.setMenu(menu)
        row.addWidget(more)
        return card

    def _create_event(self) -> None:
        dialog = ScheduleEventDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            result = schedule_service.create_event(**dialog.payload(), source="manual")
        except Exception as exc:
            QMessageBox.warning(self, "创建失败", str(exc))
            return
        self._selected_date = datetime.fromisoformat(result["event"]["start_at"]).date()
        self._render_week()
        self.reload()
        self._show_conflicts(result.get("conflicts") or [])

    def _edit_event(self, event_id: int) -> None:
        event = schedule_store.get_event(event_id)
        if event is None:
            return
        dialog = ScheduleEventDialog(event.to_dict(), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            result = schedule_service.update_event(event_id, **dialog.payload())
        except Exception as exc:
            QMessageBox.warning(self, "保存失败", str(exc))
            return
        self.reload()
        self._show_conflicts((result or {}).get("conflicts") or [])

    def _complete_event(self, event_id: int) -> None:
        schedule_service.complete_event(event_id)
        self.reload()

    def _cancel_event(self, event_id: int) -> None:
        event = schedule_store.get_event(event_id)
        if event is None:
            return
        answer = QMessageBox.question(
            self,
            "取消日程",
            f"确定取消「{event.title}」吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        schedule_service.cancel_event(event_id)
        self.reload()

    def _create_task(self) -> None:
        dialog = WorkItemDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            items_store.create_item(**dialog.payload())
        except Exception as exc:
            QMessageBox.warning(self, "创建失败", str(exc))
            return
        self.reload()

    def _complete_task(self, item_id: int) -> None:
        items_store.complete_item(item_id=item_id)
        self.reload()

    def _delete_task(self, item_id: int) -> None:
        item = items_store.get_item(item_id)
        if item is None:
            return
        answer = QMessageBox.question(
            self,
            "删除待办",
            f"确定删除「{item.title}」吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        items_store.delete_item(item_id)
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
