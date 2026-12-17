# Copyright (c) iGroup.
# All rights reserved.
"""托盘右键直播控制。

@author Kai
@date 2026/12/17 15:34
@description 读取已保存资源，仅写入播放指令。
"""

from datetime import datetime
from typing import Any, Callable

from PySide6.QtWidgets import QMenu

from ..config import load_config_dict, save_config_dict
from ..paths import LOG


def send_ambient_command(action: str, source: dict[str, Any] | None = None) -> None:
    """立即发布看板播放指令，保留资源列表和自动播放偏好。

    @param action 播放、停止、下一路或播放指定资源
    @param source 指定资源时使用的画面配置
    @author Kai
    @date 2026/12/17 15:34
    """
    from desk_hub.ambient_sources import sanitize_command

    command = sanitize_command({
        "action": action,
        "at": datetime.now().astimezone().isoformat(timespec="microseconds"),
        "source": source,
    })
    if not command or (action == "source" and "source" not in command):
        raise ValueError("看板播放指令无效")
    save_config_dict({"desk_hub_ambient_command": command}, operation=f"ambient_{action}")


class AmbientMenu(QMenu):
    """提供当前直播的快捷操作。

    @author Kai
    @date 2026/12/17 15:34
    @description 每次展开时从配置读取已保存的画面。
    """

    def __init__(self, parent: QMenu, show_error: Callable[[str], None]) -> None:
        """构建右键菜单并绑定快捷操作。

        @param parent 托盘主菜单
        @param show_error 向用户显示命令发送失败的回调
        @author Kai
        @date 2026/12/17 15:34
        """
        super().__init__("看板直播", parent)
        # 托盘宿主负责给出失败提示，正常切换无需弹窗。
        self._show_error = show_error
        for label, action in (("立即播放", "play"), ("下一路", "next"), ("停止播放", "stop")):
            self.addAction(label).triggered.connect(
                lambda _checked=False, command=action: self._send(command)
            )
        self.addSeparator()
        # 单独列出资源，避免大列表影响播放、停止入口的位置。
        self._sources_menu = self.addMenu("选择直播源")
        self.aboutToShow.connect(self._refresh_sources)

    def _refresh_sources(self) -> None:
        """展开选源菜单时读取当前列表并重建动作。

        @author Kai
        @date 2026/12/17 15:34
        """
        self._sources_menu.clear()
        try:
            from desk_hub.ambient_sources import effective_sources

            sources = effective_sources(load_config_dict().get("desk_hub_ambient_sources"))
        except (ImportError, OSError, ValueError):
            LOG.exception("无法读取看板直播源")
            self._sources_menu.addAction("无法读取直播列表").setEnabled(False)
            return
        for source in sources:
            title = " ".join(source["title"].split()).replace("&", "&&")
            self._sources_menu.addAction(title).triggered.connect(
                lambda _checked=False, current=source: self._send("source", current)
            )

    def _send(self, action: str, source: dict[str, Any] | None = None) -> None:
        """发送用户从右键菜单选择的命令。

        @param action 用户选择的播放动作
        @param source 用户选择的直播源
        @author Kai
        @date 2026/12/17 15:34
        """
        try:
            send_ambient_command(action, source)
        except (ImportError, OSError, ValueError):
            LOG.exception("看板播放指令发送失败 action=%s", action)
            self._show_error("发送失败，请检查桌面设置和看板服务。")
