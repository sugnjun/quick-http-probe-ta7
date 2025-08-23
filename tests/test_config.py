"""配置加载与校验测试。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from flowkit.config import load_config, load_default_config
from flowkit.errors import ConfigError
from flowkit.models import OutputConfig, StageConfig, validate_indent


class ConfigTests(unittest.TestCase):
    def test_load_default_config(self) -> None:
        config = load_default_config()

        self.assertEqual(config.version, 1)
        self.assertEqual([stage.name for stage in config.stages], ["noop"])
        self.assertEqual([stage.type for stage in config.stages], ["noop"])
        self.assertEqual(config.output.indent, 2)
        self.assertFalse(config.output.sort_keys)
        self.assertTrue(config.source.is_file())

    def test_explicit_config_overrides_default(self) -> None:
        raw = {
            "version": 1,
            "pipeline": [],
            "output": {"indent": None, "sort_keys": True},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "custom.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            config = load_config(path)

        self.assertEqual(config.stages, ())
        self.assertIsNone(config.output.indent)
        self.assertTrue(config.output.sort_keys)

    def test_rejects_unsupported_stage_type(self) -> None:
        raw = {
            "version": 1,
            "pipeline": [{"name": "transform", "type": "upper"}],
            "output": {},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "仅支持 'noop'"):
                load_config(path)

    def test_rejects_duplicate_stage_name(self) -> None:
        raw = {
            "version": 1,
            "pipeline": [
                {"name": "noop", "type": "noop"},
                {"name": "noop", "type": "noop"},
            ],
            "output": {},
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "名称不能重复"):
                load_config(path)

    def test_rejects_unknown_field(self) -> None:
        raw = {"version": 1, "pipeline": [], "output": {}, "typo": True}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "未知字段: typo"):
                load_config(path)

    def test_rejects_invalid_indent(self) -> None:
        raw = {"version": 1, "pipeline": [], "output": {"indent": 99}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "必须在 0 到 8 之间"):
                load_config(path)

    def test_missing_config(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ConfigError, "配置文件不存在"):
                load_config(Path(directory) / "missing.json")

    def test_models_smoke(self) -> None:
        stage = StageConfig(name="noop", type="noop")
        self.assertEqual(stage.name, "noop")
        self.assertEqual(stage.type, "noop")

        output = OutputConfig(indent=4, sort_keys=False)
        overridden = output.overridden(indent=0, sort_keys=True)
        self.assertEqual(overridden.indent, 0)
        self.assertTrue(overridden.sort_keys)
        # 原对象保持不变。
        self.assertEqual(output.indent, 4)
        self.assertFalse(output.sort_keys)

    def test_validate_indent_edges(self) -> None:
        self.assertIsNone(validate_indent(None))
        self.assertEqual(validate_indent(0), 0)
        self.assertEqual(validate_indent(8), 8)
        with self.assertRaisesRegex(ConfigError, "必须是整数或 null"):
            validate_indent(True)
        with self.assertRaisesRegex(ConfigError, "必须在 0 到 8 之间"):
            validate_indent(-1)

    def test_rejects_bool_version(self) -> None:
        raw = {"version": True, "pipeline": [], "output": {}}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text(json.dumps(raw), encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "version 必须是 1"):
                load_config(path)

    def test_rejects_invalid_json_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.json"
            path.write_text("{broken", encoding="utf-8")

            with self.assertRaisesRegex(ConfigError, "JSON 解析失败"):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
