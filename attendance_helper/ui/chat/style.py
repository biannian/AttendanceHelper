# Copyright (c) iGroup.
# All rights reserved.
"""
AI 聊天窗口样式常量。

@author Kai
@date 2026/08/05 16:44
@description ChatGPT Windows 风格配色与控件 QSS
"""

from __future__ import annotations

from ..theme import APP_QSS

# 主消息列最大宽度；窗口变宽时消息与输入框一起变宽
CONTENT_MAX_WIDTH = 1080

# 工具名 → 中文展示名
TOOL_LABELS: dict[str, str] = {
    "create_item": "创建事项",
    "list_items": "查看事项",
    "complete_item": "完成事项",
    "get_attendance": "查询今日考勤",
    "get_day_attendance": "查询某日考勤",
    "get_month_attendance": "查询本月考勤",
    "get_app_usage": "查询使用时长",
    "web_search": "搜索网页",
    "read_file": "读取文件",
    "list_dir": "列出目录",
    "ls": "列出目录",
    "dir": "列出目录",
    # 直播工具在聊天中以中文显示操作结果。
    "list_ambient_sources": "查看大屏画面",
    "add_ambient_source": "添加大屏画面",
    "update_ambient_source": "修改大屏画面",
    "remove_ambient_source": "删除大屏画面",
    "replace_ambient_sources": "更换大屏画面",
    "set_ambient_playback": "调整大屏播放",
}

CHAT_QSS = APP_QSS + r"""
QDialog#ChatDialog { background: #0B1220; }
QWidget#ChatHeader {
    background: #111C2E;
    border-bottom: 1px solid #26384F;
}
QLabel#ChatTitle { color: #F8FAFC; font-size: 16px; font-weight: 700; }
QLabel#ChatSub { color: #91A2B8; font-size: 12px; }
QScrollArea#ChatMessageArea, QWidget#ChatMessageViewport { background: #0B1220; border: none; }
QLabel#UserBubble {
    background: #1E3A5F;
    color: #EAF3FF;
    border: 1px solid #315B8A;
    border-radius: 16px;
    padding: 10px 14px;
    font-size: 14px;
}
QLabel#AssistantAvatar {
    background: #315B8A;
    color: #FFFFFF;
    border-radius: 14px;
    min-width: 28px; max-width: 28px;
    min-height: 28px; max-height: 28px;
    font-size: 12px; font-weight: 700;
}
QTextBrowser#AssistantContent {
    background: transparent;
    color: #E8EEF7;
    border: none;
    padding: 0;
    font-size: 14px;
}
QFrame#ToolCard {
    background: #142238;
    border: 1px solid #30445F;
    border-radius: 12px;
}
QFrame#ToolCard[done="true"] {
    background: #173B37;
    border: 1px solid #24584F;
}
QFrame#ToolCard[done="error"] {
    background: #42262F;
    border: 1px solid #75404C;
}
QLabel#ToolIcon { color: #83B9FA; font-size: 14px; font-weight: 700; }
QLabel#ToolText { color: #B9D7FF; font-size: 13px; font-weight: 600; }
QWidget#ComposerWrap, QFrame#ComposerWrap {
    background: #111C2E;
    border-top: 1px solid #26384F;
}
QFrame#ComposerCard {
    background: #0D1726;
    border: 1px solid #30445F;
    border-radius: 18px;
}
QTextEdit#ChatInput {
    background: transparent;
    color: #E8EEF7;
    border: none;
    padding: 8px 6px;
    font-size: 14px;
}
QPushButton#ChatSend {
    background: #3B82F6;
    color: #FFFFFF;
    border: none;
    border-radius: 14px;
    min-width: 72px;
    min-height: 32px;
    font-weight: 700;
}
QPushButton#ChatGhost {
    background: transparent;
    color: #A7B7CA;
    border: none;
    border-radius: 9px;
    padding: 6px 10px;
}
QPushButton#ChatGhost:hover { background: #1A2A40; color: #F8FAFC; }
QPushButton#ChatGhost:checked { background: #1E3A5F; color: #B9D7FF; }
QLabel#ChatStatus, QLabel#ChatReasoningLabel { color: #91A2B8; font-size: 12px; }
QComboBox#ChatReasoning {
    background: #142238;
    color: #DCE7F5;
    border: 1px solid #30445F;
    border-radius: 9px;
    padding: 4px 10px;
    min-width: 132px;
    min-height: 32px;
    font-size: 13px;
    font-weight: 600;
}
QComboBox#ChatReasoning:hover { background: #1A2A40; }
QComboBox#ChatReasoning QAbstractItemView {
    background: #142238;
    color: #E8EEF7;
    border: 1px solid #30445F;
    selection-background-color: #24476E;
    selection-color: #FFFFFF;
}
"""
MARKDOWN_QSS = r"""
body, p, li, span, div {
    color: #E8EEF7;
    background: transparent;
    font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif;
    font-size: 14px;
}
p { margin: 0 0 10px 0; }
ul, ol { margin: 4px 0 10px 20px; }
h1, h2, h3, h4 { color: #F8FAFC; margin: 14px 0 8px 0; }
blockquote {
    color: #AFC1D8;
    border-left: 3px solid #5798F5;
    padding-left: 10px;
}
code {
    background: #1A2A40;
    color: #B9D7FF;
    padding: 1px 5px;
    border-radius: 5px;
}
pre {
    background: #0D1726;
    color: #DCE7F5;
    border: 1px solid #26384F;
    padding: 10px 12px;
    border-radius: 10px;
    white-space: pre-wrap;
}
a { color: #93C5FD; }
hr { border: none; border-top: 1px solid #26384F; }
table { border-collapse: collapse; }
th, td { border: 1px solid #30445F; padding: 6px 8px; }
th { background: #17263A; color: #F8FAFC; }
"""
