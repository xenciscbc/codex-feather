"""The public JSON protocol stays UTF-8 under a legacy Windows-style process encoding."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().parents[1] / "skills/handoff/scripts/handoff.py"


class HandoffEncodingTest(unittest.TestCase):
    def test_utf8_json_producer_round_trips_create_and_history(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            title = "中文交接測試 🚀"
            payload = {"title": title, "fields": {
                "goal": "確認中文輸入", "progress": "已完成驗證", "next": "無",
                "status": "完成", "updated": "2026-11-20T10:00:00+08:00"}}
            producer = "import json; print(json.dumps(" + ascii(payload) + ", ensure_ascii=False))"
            for encoding in ("cp950", "cp1252"):
                with self.subTest(inherited_encoding=encoding):
                    environment = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": encoding}
                    produced = subprocess.run(
                        [sys.executable, "-B", "-c", producer], capture_output=True,
                        env={**environment, "PYTHONIOENCODING": "utf-8"}, timeout=30)
                    self.assertEqual(produced.returncode, 0, produced.stderr)
                    command = [sys.executable, "-B", str(TOOL), "--project", str(project), "--exact-root"]
                    created = subprocess.run(command + ["create", "--work", "encoding.md"],
                                             input=produced.stdout, capture_output=True,
                                             env=environment, timeout=30)
                    self.assertEqual(created.returncode, 0, created.stdout + created.stderr)
                    result = subprocess.run(command + ["history", "--work=" + title, "--timezone", "+08:00"],
                                            capture_output=True, env=environment, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    history = json.loads(result.stdout.decode("utf-8"))
                    self.assertEqual(len(history["entries"]), 1)
                    self.assertEqual(history["entries"][0]["title"], title)

    def test_read_emits_utf8_with_legacy_stdout_encoding(self):
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            record = project / ".feather/handoffs/work.md"
            record.parent.mkdir(parents=True)
            content = ("# 服務核對\n更新：2026-10-21T10:00:00+08:00\n狀態：進行中\n"
                       "目標：核對設定\n進度：等待驗收。\n下一步：保留待決項目。\n")
            record.write_bytes(content.encode("utf-8"))
            for encoding in ("cp950", "cp1252"):
                with self.subTest(encoding=encoding):
                    environment = {**os.environ, "PYTHONUTF8": "0", "PYTHONIOENCODING": encoding}
                    result = subprocess.run(
                        [sys.executable, "-B", str(TOOL), "--project", str(project), "--exact-root",
                         "read", "--work", "work.md"],
                        capture_output=True, env=environment, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    output = json.loads(result.stdout.decode("utf-8"))
                    self.assertEqual(output["content"], content)
                    self.assertEqual(output["work_status"], "進行中")
