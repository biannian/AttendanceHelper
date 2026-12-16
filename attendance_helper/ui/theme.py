# Copyright (c) iGroup China.
# All rights reserved.
"""AttendanceHelper 现代深色工作区主题。"""

WORK_CENTER_QSS = """
QDialog#WorkCenter, QDialog#WorkItemDialog, QDialog#ScheduleEventDialog {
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
