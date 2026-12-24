# Copyright (c) iGroup China.
# All rights reserved.
"""全局 UI 主题与动效基础回归。"""

from __future__ import annotations

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication, QDialog, QGraphicsOpacityEffect, QWidget

from attendance_helper.ui.chat.style import CHAT_QSS, MARKDOWN_QSS
from attendance_helper.ui.motion import fade_in_widget, install_motion_system
from attendance_helper.ui.theme import APP_QSS, COLORS, apply_app_theme, apply_dialog_theme


class UiThemeMotionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_app_theme_uses_shared_dark_palette(self) -> None:
        apply_app_theme(self.app)
        self.assertEqual(
            self.app.palette().color(QPalette.ColorRole.Window).name().lower(),
            COLORS["canvas"].lower(),
        )
        self.assertIn("QDialog", self.app.styleSheet())
        self.assertIn("QMenu", self.app.styleSheet())

    def test_dialog_theme_is_available_without_tray_startup(self) -> None:
        dialog = QDialog()
        self.addCleanup(dialog.deleteLater)
        apply_dialog_theme(dialog, object_name="ThemeTestDialog")
        self.assertEqual(dialog.objectName(), "ThemeTestDialog")
        self.assertIn("QDialog", dialog.styleSheet())

    def test_motion_filter_installation_is_idempotent(self) -> None:
        first = install_motion_system(self.app)
        second = install_motion_system(self.app)
        self.assertIs(first, second)

    def test_content_fade_uses_opacity_effect(self) -> None:
        widget = QWidget()
        self.addCleanup(widget.deleteLater)
        fade_in_widget(widget)
        self.assertIsInstance(widget.graphicsEffect(), QGraphicsOpacityEffect)
        animation = getattr(widget, "_attendance_content_animation", None)
        self.assertIsNotNone(animation)
        if animation is not None:
            animation.stop()

    def test_chat_and_markdown_follow_dark_theme(self) -> None:
        self.assertIn("#0B1220", CHAT_QSS)
        self.assertIn("#E8EEF7", MARKDOWN_QSS)
        self.assertNotIn("#F7F7F8", CHAT_QSS)
        self.assertIn("#5798F5", APP_QSS)


if __name__ == "__main__":
    unittest.main()
