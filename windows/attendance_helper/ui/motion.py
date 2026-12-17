# Copyright (c) iGroup China.
# All rights reserved.
"""
全局动效系统。

只负责视觉过渡，不参与业务状态。所有动画都有固定时长与缓动曲线，
避免页面各自创建无法管理的 QTimer / QVariantAnimation。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QPoint,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QTimer,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QGraphicsOpacityEffect,
    QWidget,
)


class Motion:
    """统一的轻量动效时长（毫秒）。"""

    DIALOG_IN = 190
    TOAST_IN = 230
    TOAST_OUT = 150
    CONTENT_IN = 150
    WOODFISH = 180
    MERIT_FLOAT = 650


_EASE_OUT = QEasingCurve.Type.OutCubic
_EASE_IN = QEasingCurve.Type.InCubic
_EASE_POP = QEasingCurve.Type.OutBack
_APP_FILTER: Optional["DialogMotionFilter"] = None


class DialogMotionFilter(QObject):
    """为所有普通对话框提供一致的淡入与轻微上浮效果。"""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if (
            event.type() == QEvent.Type.Show
            and isinstance(watched, QDialog)
            and watched.isWindow()
            and not bool(watched.property("motionDisabled"))
        ):
            is_toast = watched.objectName() == "ReminderToast"
            duration = Motion.TOAST_IN if is_toast else Motion.DIALOG_IN
            offset = QPoint(0, 12 if is_toast else 8)
            QTimer.singleShot(
                0,
                lambda widget=watched, ms=duration, shift=offset: animate_window_in(
                    widget,
                    duration=ms,
                    offset=shift,
                ),
            )
        return False


def install_motion_system(app: QApplication) -> DialogMotionFilter:
    """安装一次全局对话框动效过滤器。"""
    global _APP_FILTER
    existing = getattr(app, "_attendance_motion_filter", None)
    if isinstance(existing, DialogMotionFilter):
        _APP_FILTER = existing
        return existing
    motion_filter = DialogMotionFilter(app)
    app.installEventFilter(motion_filter)
    app._attendance_motion_filter = motion_filter  # type: ignore[attr-defined]
    _APP_FILTER = motion_filter
    return motion_filter


def animate_window_in(
    widget: QWidget,
    *,
    duration: int = Motion.DIALOG_IN,
    offset: QPoint = QPoint(0, 8),
) -> None:
    """窗口淡入并从轻微偏移位置回到目标位置。"""
    try:
        if duration <= 0 or bool(widget.property("motionDisabled")):
            return
        if not widget.isWindow() or not widget.isVisible():
            return
    except RuntimeError:
        return

    current = getattr(widget, "_attendance_motion_group", None)
    if current is not None:
        try:
            current.stop()
        except RuntimeError:
            pass

    target = widget.pos()
    start = target + offset
    try:
        widget.setWindowOpacity(0.0)
        widget.move(start)
    except (RuntimeError, AttributeError):
        return

    group = QParallelAnimationGroup(widget)
    opacity = QPropertyAnimation(widget, b"windowOpacity", group)
    opacity.setDuration(duration)
    opacity.setStartValue(0.0)
    opacity.setEndValue(1.0)
    opacity.setEasingCurve(_EASE_OUT)

    position = QPropertyAnimation(widget, b"pos", group)
    position.setDuration(duration)
    position.setStartValue(start)
    position.setEndValue(target)
    position.setEasingCurve(_EASE_POP)

    def finish() -> None:
        try:
            widget.setWindowOpacity(1.0)
            widget.move(target)
        except RuntimeError:
            return
        widget._attendance_motion_group = None  # type: ignore[attr-defined]

    group.finished.connect(finish)
    widget._attendance_motion_group = group  # type: ignore[attr-defined]
    group.start()


def animate_window_out(
    widget: QWidget,
    finished: Optional[Callable[[], None]] = None,
    *,
    duration: int = Motion.TOAST_OUT,
) -> None:
    """窗口轻淡出；完成后调用传入的关闭或隐藏回调。"""
    try:
        visible = widget.isVisible()
    except RuntimeError:
        return
    if duration <= 0 or not visible:
        if finished:
            finished()
        return

    current = getattr(widget, "_attendance_motion_group", None)
    if current is not None:
        try:
            current.stop()
        except RuntimeError:
            pass

    animation = QPropertyAnimation(widget, b"windowOpacity", widget)
    animation.setDuration(duration)
    animation.setStartValue(max(0.0, float(widget.windowOpacity())))
    animation.setEndValue(0.0)
    animation.setEasingCurve(_EASE_IN)

    def finish() -> None:
        try:
            widget.setWindowOpacity(1.0)
        except RuntimeError:
            pass
        widget._attendance_motion_group = None  # type: ignore[attr-defined]
        if finished:
            finished()

    animation.finished.connect(finish)
    widget._attendance_motion_group = animation  # type: ignore[attr-defined]
    animation.start()


def fade_in_widget(widget: QWidget, *, duration: int = Motion.CONTENT_IN) -> None:
    """轻量内容淡入，用于新消息和新生成的卡片。"""
    if duration <= 0 or bool(widget.property("motionDisabled")):
        return
    if widget.graphicsEffect() is not None:
        return
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    animation = QPropertyAnimation(effect, b"opacity", widget)
    animation.setDuration(duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setEasingCurve(_EASE_OUT)
    def finish() -> None:
        try:
            widget.setGraphicsEffect(None)
        except RuntimeError:
            return

    animation.finished.connect(finish)
    widget._attendance_content_animation = animation  # type: ignore[attr-defined]
    animation.start()
