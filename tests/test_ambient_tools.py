# Copyright (c) iGroup China.
# All rights reserved.
"""
大屏画面 AI 工具的保存与识别测试。

@author Kai
@date 2026/12/17 10:14
"""

from __future__ import annotations

import sys
import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from attendance_helper import ambient_tools  # noqa: E402


class AmbientToolTests(unittest.TestCase):
    """模型写入的画面必须能识别，并真正调用保存。"""

    def test_youtube_link_becomes_video_id(self) -> None:
        source, error = ambient_tools._source_from_args({
            "title": "国际空间站",
            "type": "youtube",
            "target": "https://www.youtube.com/watch?v=zY-ep8L9KGQ",
        })
        self.assertEqual(error, "")
        self.assertIsNotNone(source)
        assert source is not None
        self.assertEqual(source["video_id"], "zY-ep8L9KGQ")
        self.assertEqual(source["url"], "https://www.youtube.com/watch?v=zY-ep8L9KGQ")

    def test_invalid_or_unverified_youtube_never_overwrites(self) -> None:
        """验证格式错误及官方未确认的资源都不会覆盖现有列表。

        @author Kai
        @date 2026/12/17 13:52
        """
        bad = "2783282721500000000"
        correct = {"title": "有效直播", "type": "youtube", "video_id": "zY-ep8L9KGQ", "note": "保留"}
        damaged = {"title": "旧直播", "type": "youtube", "video_id": bad}
        with patch.object(ambient_tools, "load_config_dict", return_value={
            "desk_hub_ambient_sources": [correct, damaged],
        }), patch.object(ambient_tools, "save_config_dict") as save, patch.object(
            ambient_tools, "_verify_new_youtube_video", return_value="官方未确认"
        ) as verify:
            invalid = ambient_tools.dispatch_tool("update_ambient_source", {"index": 2, "target": bad})
            self.assertFalse(invalid["ok"])
            verify.assert_not_called()
            unverified = ambient_tools.dispatch_tool("update_ambient_source", {
                "index": 2, "target": "BVKRAzTSnB0",
            })
            self.assertFalse(unverified["ok"])
            save.assert_not_called()
            verify.return_value = ""
            fixed = ambient_tools.dispatch_tool("update_ambient_source", {
                "index": 2, "target": "https://www.youtube.com/live/BVKRAzTSnB0",
            })
            self.assertTrue(fixed["ok"])
            updated = save.call_args.args[0]["desk_hub_ambient_sources"]
            self.assertEqual(updated[0], correct)
            self.assertEqual(updated[1]["url"], "https://www.youtube.com/live/BVKRAzTSnB0")
            self.assertEqual(save.call_args.kwargs["operation"], "update_ambient_source")

    def test_replace_saves_only_recognized_sources(self) -> None:
        saved: dict = {}

        def fake_load() -> dict:
            return {"desk_hub_ambient_sources": []}

        def fake_save(updates: dict, **_audit: str) -> None:
            saved.update(updates)

        original_load = ambient_tools.load_config_dict
        original_save = ambient_tools.save_config_dict
        ambient_tools.load_config_dict = fake_load
        ambient_tools.save_config_dict = fake_save
        try:
            result = ambient_tools.dispatch_tool("replace_ambient_sources", {
                "sources": [
                    {"title": "泸沽湖", "type": "bilibili", "target": "22694438"},
                    {"title": "坏链接", "type": "image", "target": "not-a-url"},
                ]
            })
        finally:
            ambient_tools.load_config_dict = original_load
            ambient_tools.save_config_dict = original_save
        self.assertFalse(result["ok"])
        self.assertNotIn("desk_hub_ambient_sources", saved)

    def test_add_persists_room(self) -> None:
        stored = {"desk_hub_ambient_sources": []}

        def fake_load() -> dict:
            return stored

        def fake_save(updates: dict, **_audit: str) -> None:
            stored.update(updates)

        original_load = ambient_tools.load_config_dict
        original_save = ambient_tools.save_config_dict
        ambient_tools.load_config_dict = fake_load
        ambient_tools.save_config_dict = fake_save
        try:
            result = ambient_tools.dispatch_tool("add_ambient_source", {
                "title": "泸沽湖星空",
                "type": "bilibili",
                "target": "https://live.bilibili.com/22694438",
            })
        finally:
            ambient_tools.load_config_dict = original_load
            ambient_tools.save_config_dict = original_save
        self.assertTrue(result["ok"])
        self.assertEqual(stored["desk_hub_ambient_sources"][0]["room_id"], "22694438")

    def test_tool_audit_omits_inputs_and_dashboard_audit_can_restore_urls(self) -> None:
        """验证普通工具不记录敏感内容，看板改动保留前后地址。

        @author Kai
        @date 2026/12/17 13:55
        """
        from attendance_helper import ai_tools, config, paths

        old = [{"type": "youtube", "title": "直播", "url": "https://youtu.be/zY-ep8L9KGQ"}]
        new = [{"type": "youtube", "title": "直播", "url": "https://youtu.be/1NnJYU17ulc"}]
        with TemporaryDirectory() as temp:
            root = Path(temp)
            initial = {"desk_hub_ambient_sources": old, "desk_hub_token": "private-token"}
            with patch.object(paths, "LOG_DIR", root / "logs"), patch.object(
                config, "CONFIG_PATH", root / "config.json"
            ), patch.object(config, "load_config_dict", return_value=initial), patch.dict(
                ai_tools._DISPATCH, {"test_audit": lambda args: {"ok": True, "echo": args}}
            ):
                ai_tools.dispatch_tool("test_audit", {"secret": "private-argument"})
                ai_tools.dispatch_tool("unknown_example", {})
                config.save_config_dict({"desk_hub_ambient_sources": new}, actor="ai", operation="test_replace")
            raw = (root / "logs" / "operation-audit.jsonl").read_text("utf-8")
            entries = [json.loads(line) for line in raw.splitlines()]
        self.assertNotIn("private-argument", raw)
        self.assertNotIn("private-token", raw)
        self.assertTrue(entries[0]["ok"])
        self.assertFalse(entries[1]["ok"])
        self.assertEqual(entries[2]["before"]["desk_hub_ambient_sources"], old)
        self.assertEqual(entries[2]["after"]["desk_hub_ambient_sources"], new)
        self.assertEqual(entries[2]["change_id"], entries[3]["change_id"])
        self.assertEqual(entries[3]["status"], "saved")


if __name__ == "__main__":
    unittest.main()
