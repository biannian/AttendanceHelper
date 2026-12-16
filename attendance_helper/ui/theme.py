# Copyright (c) iGroup China.
# All rights reserved.
"""
AttendanceHelper 全局设计系统。

所有桌面窗口共享同一套色彩、字体、控件、表格与状态规范。
业务页面只保留必要的语义样式，不再各自定义一套基础控件皮肤。
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QDialog, QWidget


COLORS = {
    "canvas": "#0B1220",
    "surface": "#111C2E",
    "surface_alt": "#142238",
    "surface_input": "#0D1726",
    "surface_hover": "#1A2A40",
    "surface_active": "#203550",
    "border": "#26384F",
    "border_strong": "#38516F",
    "text": "#E8EEF7",
    "text_strong": "#F8FAFC",
    "muted": "#91A2B8",
    "subtle": "#71839A",
    "accent": "#5798F5",
    "accent_hover": "#70A9FA",
    "accent_soft": "#1E3A5F",
    "success": "#55C9A6",
    "success_soft": "#173B37",
    "warning": "#F2B866",
    "warning_soft": "#3D3020",
    "danger": "#F07883",
    "danger_soft": "#42262F",
    "info": "#83B9FA",
    "schedule": "#A78BFA",
}

FONT_FAMILY = '"Microsoft YaHei UI", "Segoe UI", sans-serif'

APP_QSS = r"""
QDialog, QWidget#AppSurface {
    background: #0B1220;
    color: #E8EEF7;
    font-family: "Microsoft YaHei UI", "Segoe UI";
    font-size: 13px;
}
QDialog { background: #0B1220; }
QDialog#ReminderToast { background: transparent; }
QWidget { color: #E8EEF7; }
QLabel { background: transparent; color: #E8EEF7; }
QLabel#PageEyebrow, QLabel#Eyebrow {
    color: #8295AE;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 1px;
}
QLabel#PageTitle {
    color: #F8FAFC;
    font-size: 23px;
    font-weight: 750;
}
QLabel#PageSubtitle, QLabel#Muted, QLabel#HintLabel {
    color: #91A2B8;
    font-size: 12px;
}
QLabel#DateTitle { color: #F8FAFC; font-size: 17px; font-weight: 750; }
QLabel#DialogTitle { color: #F8FAFC; font-size: 18px; font-weight: 750; }
QLabel#EmptyStateTitle { color: #DCE7F5; font-size: 14px; font-weight: 700; }
QLabel#EmptyStateDescription { color: #91A2B8; font-size: 13px; }
QLabel#EmptyState { color: #91A2B8; padding: 24px; }
QLabel#SalaryLabel { color: #55C9A6; font-size: 11px; background: transparent; }
QFrame#EmptyStateCard {
    background: #0D1726;
    border: 1px dashed #30445F;
    border-radius: 11px;
}
QLabel#SectionTitle {
    color: #F8FAFC;
    font-size: 15px;
    font-weight: 700;
}
QLabel#ActivityMetric {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 12px;
    padding: 13px;
    font-size: 16px;
    font-weight: 700;
}
QLabel#ActivityMetricWork { color: #55C9A6; }
QLabel#ActivityMetricSlack { color: #F2B866; }
QLabel#ActivityMetricRest { color: #83B9FA; }
QLabel#ActivityMetricUnknown { color: #91A2B8; }
QLabel#GrowthHint { color: #55C9A6; font-size: 12px; }
QLabel#UsageHint { color: #91A2B8; font-size: 12px; }
QLabel#MetricDot { font-size: 10px; }
QLabel#MetricDot[tone="info"] { color: #83B9FA; }
QLabel#MetricDot[tone="success"] { color: #55C9A6; }
QLabel#MetricDot[tone="schedule"] { color: #A78BFA; }
QLabel#ProgressStatus { color: #91A2B8; font-size: 12px; }
QLabel#ProgressStatus[state="warning"] { color: #F2B866; }
QLabel#MetricValue {
    color: #F8FAFC;
    font-size: 22px;
    font-weight: 750;
}
QLabel#StatsMetricValue { color: #F8FAFC; font-size: 15px; font-weight: 650; }
QFrame#MetricSeparator { background: #26384F; max-width: 1px; }
QLabel#MetricLabel {
    color: #91A2B8;
    font-size: 11px;
    font-weight: 600;
}
QFrame#PageHeader, QFrame#HeaderCard, QFrame#MetricCard,
QFrame#SectionCard, QFrame#PanelCard, QFrame#CardSurface,
QGroupBox#CardGroup {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 14px;
}
QGroupBox#CardGroup {
    margin-top: 14px;
    padding: 14px 12px 12px 12px;
    font-weight: 650;
}
QGroupBox#CardGroup::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #AFC1D8;
}
QPushButton {
    background: #1A2A40;
    color: #DCE7F5;
    border: 1px solid #30445F;
    border-radius: 9px;
    padding: 7px 13px;
    min-height: 20px;
    font-weight: 600;
}
QPushButton:hover {
    background: #243A55;
    border-color: #49698D;
}
QPushButton:pressed {
    background: #142238;
    border-color: #5798F5;
}
QPushButton:disabled {
    background: #172235;
    color: #65768C;
    border-color: #24344A;
}
QPushButton#PrimaryButton, QPushButton#ChatSend, QPushButton#ToastPrimary {
    background: #3B82F6;
    color: #FFFFFF;
    border: 1px solid #3B82F6;
    padding: 8px 16px;
    font-weight: 700;
}
QPushButton#PrimaryButton:hover, QPushButton#ChatSend:hover,
QPushButton#ToastPrimary:hover {
    background: #5798F5;
    border-color: #70A9FA;
}
QPushButton#PrimaryButton:pressed, QPushButton#ChatSend:pressed {
    background: #285FAF;
}
QPushButton#QuietButton, QPushButton#ChatGhost, QPushButton#MoreButton {
    background: transparent;
    color: #A7B7CA;
    border: 1px solid transparent;
}
QPushButton#QuietButton:hover, QPushButton#ChatGhost:hover,
QPushButton#MoreButton:hover {
    background: #1A2A40;
    color: #F8FAFC;
    border-color: #30445F;
}
QPushButton#FilterButton {
    background: transparent;
    color: #91A2B8;
    border: 1px solid transparent;
    padding: 6px 13px;
}
QPushButton#FilterButton:checked {
    background: #1E3A5F;
    color: #B9D7FF;
    border: 1px solid #315B8A;
}
QPushButton#WeekButton {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 12px;
    min-height: 54px;
    padding: 6px 10px;
}
QPushButton#WeekButton:hover { background: #172A42; border-color: #38516F; }
QPushButton#WeekButton:checked {
    background: #1E3A5F;
    border: 1px solid #5798F5;
    color: #FFFFFF;
}
QPushButton#DoneButton {
    background: #173B37;
    color: #78DCC0;
    border: 1px solid #24584F;
    padding: 6px 11px;
}
QPushButton#DoneButton:hover { background: #205249; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDateEdit,
QDateTimeEdit, QTimeEdit, QSpinBox, QDoubleSpinBox {
    background: #0D1726;
    color: #E8EEF7;
    border: 1px solid #30445F;
    border-radius: 8px;
    padding: 7px 9px;
    selection-background-color: #315B8A;
    selection-color: #FFFFFF;
}
QLineEdit:hover, QTextEdit:hover, QPlainTextEdit:hover,
QComboBox:hover, QDateEdit:hover, QDateTimeEdit:hover,
QTimeEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {
    border-color: #49698D;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QComboBox:focus, QDateEdit:focus, QDateTimeEdit:focus,
QTimeEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
    border: 1px solid #5798F5;
}
QLineEdit:disabled, QTextEdit:disabled, QPlainTextEdit:disabled,
QComboBox:disabled, QDateEdit:disabled, QDateTimeEdit:disabled,
QTimeEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {
    color: #65768C;
    background: #111C2E;
}
QComboBox::drop-down, QDateEdit::drop-down, QDateTimeEdit::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background: #142238;
    color: #E8EEF7;
    border: 1px solid #38516F;
    selection-background-color: #24476E;
    selection-color: #FFFFFF;
    outline: none;
    padding: 4px;
}
QCheckBox, QRadioButton {
    color: #DCE7F5;
    spacing: 8px;
}
QCheckBox::indicator, QRadioButton::indicator {
    width: 16px;
    height: 16px;
}
QCheckBox::indicator {
    border: 1px solid #536B88;
    border-radius: 4px;
    background: #0D1726;
}
QCheckBox::indicator:hover { border-color: #5798F5; }
QCheckBox::indicator:checked {
    background: #3B82F6;
    border-color: #5798F5;
}
QRadioButton::indicator {
    border: 1px solid #536B88;
    border-radius: 9px;
    background: #0D1726;
}
QRadioButton::indicator:checked {
    background: #5798F5;
    border: 4px solid #5798F5;
}
QTabWidget::pane {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 10px;
    top: -1px;
}
QTabBar::tab {
    background: transparent;
    color: #91A2B8;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 9px 15px;
    margin: 3px;
    min-height: 20px;
}
QTabBar::tab:hover { background: #172A42; color: #E8EEF7; }
QTabBar::tab:selected {
    background: #1E3A5F;
    color: #C8DFFF;
    border-color: #315B8A;
}
QListWidget, QTreeWidget, QTableWidget, QTableView {
    background: #0D1726;
    color: #E8EEF7;
    alternate-background-color: #111C2E;
    border: 1px solid #26384F;
    border-radius: 10px;
    outline: none;
    gridline-color: #26384F;
    selection-background-color: #24476E;
    selection-color: #FFFFFF;
}
QListWidget::item, QTreeWidget::item {
    padding: 8px 10px;
    border-radius: 7px;
}
QListWidget::item:hover, QTreeWidget::item:hover { background: #172A42; }
QHeaderView::section {
    background: #17263A;
    color: #B7C7D9;
    border: none;
    border-right: 1px solid #26384F;
    border-bottom: 1px solid #26384F;
    padding: 8px;
    font-weight: 650;
}
QTableWidget::item:selected, QTableView::item:selected {
    background: #24476E;
    color: #FFFFFF;
}
QCalendarWidget QWidget {
    background: #111C2E;
    color: #E8EEF7;
    alternate-background-color: #142238;
}
QCalendarWidget QToolButton {
    color: #E8EEF7;
    background: #1A2A40;
    border: none;
    border-radius: 7px;
    padding: 6px;
}
QCalendarWidget QMenu {
    background: #142238;
    color: #E8EEF7;
}
QCalendarWidget QSpinBox {
    background: #0D1726;
    color: #E8EEF7;
}
QProgressBar {
    background: #17263A;
    color: #E8EEF7;
    border: 1px solid #26384F;
    border-radius: 6px;
    text-align: center;
    min-height: 10px;
}
QProgressBar::chunk { background: #5798F5; border-radius: 5px; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical, QScrollBar:horizontal {
    background: transparent;
    width: 8px;
    height: 8px;
    margin: 2px;
}
QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
    background: #314861;
    border-radius: 4px;
    min-height: 28px;
    min-width: 28px;
}
QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
    background: #49698D;
}
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QMenu {
    background: #142238;
    color: #E8EEF7;
    border: 1px solid #30445F;
    border-radius: 9px;
    padding: 5px;
}
QMenu::item {
    background: transparent;
    color: #DCE7F5;
    padding: 8px 26px 8px 12px;
    border-radius: 6px;
}
QMenu::item:selected { background: #24476E; color: #FFFFFF; }
QMenu::separator { height: 1px; background: #26384F; margin: 5px 8px; }
QToolTip {
    background: #17263A;
    color: #F8FAFC;
    border: 1px solid #49698D;
    border-radius: 6px;
    padding: 5px 8px;
}
QDialogButtonBox QPushButton { min-width: 84px; }
QFrame#WorkItemCard {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 13px;
}
QFrame#WorkItemCard:hover { border-color: #38516F; background: #142238; }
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
QFrame#ToastCard {
    background: #111C2E;
    border: 1px solid #30445F;
    border-radius: 18px;
}
QLabel#ToastIcon {
    background: #1D3552;
    color: #93C5FD;
    border: 1px solid #315B8A;
    border-radius: 18px;
    min-width: 36px; max-width: 36px;
    min-height: 36px; max-height: 36px;
    font-size: 18px; font-weight: 700;
}
QLabel#ToastBadge {
    background: #1E3A5F;
    color: #A9CEFF;
    border: 1px solid #315B8A;
    border-radius: 11px;
    padding: 3px 9px;
    font-size: 11px; font-weight: 700;
}
QLabel#ToastTitle { color: #F8FAFC; font-size: 15px; font-weight: 750; }
QLabel#ToastBody { color: #C6D3E3; font-size: 13px; }
QPushButton#ToastPrimary { min-width: 84px; }
QWidget#CompanionCard {
    background: #111C2E;
    border: 1px solid #26384F;
    border-radius: 12px;
}
QLabel#CompanionHeading { color: #91A2B8; font-size: 11px; }
QLabel#CompanionBody { color: #E8EEF7; font-size: 12px; }
QLabel#CompanionNote { color: #71839A; font-size: 10px; }
QPushButton#CompanionAction {
    background: #173B37;
    color: #78DCC0;
    border: 1px solid #24584F;
    border-radius: 7px;
    padding: 3px 10px;
    min-height: 18px;
    font-size: 12px;
}
QPushButton#CompanionAction:hover { background: #205249; }
"""

# 工作中心保留独有的卡片语义选择器，其余控件全部继承全局主题。
WORK_CENTER_QSS = APP_QSS


def apply_app_theme(app: QApplication) -> None:
    """安装跨平台 Fusion 控件基线与全局暗色主题。"""
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 9))
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(COLORS["canvas"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(COLORS["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(COLORS["surface_input"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(COLORS["surface"]))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#17263A"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(COLORS["text_strong"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(COLORS["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(COLORS["surface_hover"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(COLORS["text"]))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(COLORS["danger"]))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(COLORS["accent_soft"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#93C5FD"))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
        QPalette.ColorRole.HighlightedText,
    ):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#65768C"))
    app.setPalette(palette)
    app.setStyleSheet(APP_QSS)


def apply_dialog_theme(dialog: QDialog, *, object_name: str | None = None) -> None:
    """为单独运行或测试创建的窗口安装同一主题。"""
    if object_name and not dialog.objectName():
        dialog.setObjectName(object_name)
    dialog.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    dialog.setStyleSheet(APP_QSS)
