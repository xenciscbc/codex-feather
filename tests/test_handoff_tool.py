"""Public handoff commands against real, isolated project files."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills/handoff/scripts/handoff.py"
RECORD = ("# config-audit\n更新：2026-09-11T10:00:00+08:00\n狀態：進行中\n\n"
          "目標：核對設定\n進度：port=7319；readiness 待確認。\n下一步：核對 readiness\n"
          "注意：timeout 等待使用者決定。\n\n## 詳細紀錄\n人工證據保留。\n")


class HandoffToolTest(unittest.TestCase):
    def test_cc_feather_todo_notes_round_trip_and_archive_without_schema_changes(self):
        notes = "待決：是否加 retry；待決：是否加 metrics；另立為工作 readme-install-docs。"
        content = RECORD.replace("timeout 等待使用者決定。", notes)
        work = self.write_work(content=content)
        original = self.run_tool("read", "--work", work.name)
        self.assertEqual(original["content"], content)
        self.assertTrue(self.run_tool("list")["complete"])

        self.run_tool("update", "--work", work.name, payload={
            "version": original["version"], "fields": {"progress": "已核對 readiness。"}})
        updated = self.run_tool("read", "--work", work.name)
        self.assertIn("注意：" + notes + "\n", updated["content"])

        self.run_tool("update", "--work", work.name, payload={
            "version": updated["version"],
            "fields": {"status": "完成", "next": "無"}})
        self.assertFalse(work.exists())
        history = self.run_tool("history")
        self.assertEqual(len(history["entries"]), 1)
        saved = (self.directory / "history.md").read_text(encoding="utf-8")
        self.assertIn("注意：" + notes + "\n", saved)
        self.assertEqual(saved.count("注意："), 1)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(os.path.realpath(self.temp.name))
        self.directory = self.project / ".feather/handoffs"

    def run_tool(self, *args, payload=None, expected=0):
        result = subprocess.run(
            [sys.executable, "-B", str(TOOL), "--project", str(self.project), *args],
            input=json.dumps(payload, ensure_ascii=False) if payload is not None else None,
            capture_output=True, text=True, encoding="utf-8", timeout=15,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def write_work(self, name="config-audit.md", content=RECORD):
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / name
        path.write_bytes(content.encode("utf-8"))
        return path

    def snapshot(self):
        return {p.relative_to(self.project).as_posix(): p.read_bytes()
                for p in self.project.rglob("*") if p.is_file()}

    def test_list_and_read_show_current_summary_without_writes(self):
        self.write_work()
        self.write_work("done.md", RECORD.replace("狀態：進行中", "狀態：完成"))
        self.write_work("history.md", "# 交接歷史\n")
        (self.directory / "archive").mkdir()
        (self.directory / "archive/old.md").write_text(RECORD, encoding="utf-8")
        before = self.snapshot()
        listed = self.run_tool("list")
        self.assertTrue(listed["complete"])
        self.assertEqual([item["work"] for item in listed["items"]], ["config-audit.md", "done.md"])
        self.assertEqual(listed["items"][0]["progress"], "port=7319；readiness 待確認。")
        self.assertEqual(listed["items"][1]["record_status"], "完成待歸檔")
        read = self.run_tool("read", "--work", "config-audit.md")
        self.assertEqual(read["content"], RECORD)
        self.assertEqual(len(read["version"]), 64)
        self.assertEqual(before, self.snapshot())

    def test_missing_empty_and_unsafe_work_names_are_distinct(self):
        self.assertEqual(self.run_tool("list")["status"], "missing")
        self.directory.mkdir(parents=True)
        empty = self.run_tool("list")
        self.assertEqual(empty["status"], "ok")
        self.assertEqual(empty["items"], [])
        self.write_work()
        for name in ["../outside.md", "history.md", "HISTORY.MD", "file.txt", "CON.md"]:
            with self.subTest(name=name):
                self.assertEqual(self.run_tool("read", "--work", name, expected=2)["code"], "unsafe-name")

    def test_ambiguous_record_is_not_reported_as_complete(self):
        self.write_work(content=RECORD.replace("目標：", "狀態：受阻\n目標："))
        result = self.run_tool("list", expected=2)
        self.assertFalse(result["complete"])
        self.assertEqual(result["issues"][0]["work"], "config-audit.md")

    def test_preamble_is_visible_as_format_problem_without_repair(self):
        path = self.write_work(content="manual preamble\n" + RECORD)
        before = path.read_bytes()
        result = self.run_tool("list", expected=2)
        self.assertEqual(result["items"][0]["record_status"], "格式待確認")
        self.assertEqual(path.read_bytes(), before)

    def test_partial_listing_keeps_legacy_and_readable_items_without_repair(self):
        self.write_work()
        self.write_work("old.md", "# old\n狀態：受阻\n進度：" + "等待資料。" * 100 + "\n")
        self.write_work("broken.md").write_bytes(b"\xff\xfe\xfa")
        before = self.snapshot()
        result = self.run_tool("list", expected=2)
        self.assertFalse(result["complete"])
        self.assertEqual([i["work"] for i in result["items"]], ["config-audit.md", "old.md"])
        old = result["items"][1]
        self.assertTrue(old["progress_truncated"])
        self.assertEqual(old["progress"], ("等待資料。" * 100)[:240])
        self.assertEqual(old["record_status"], "格式待確認")
        read = self.run_tool("read", "--work", "old.md", expected=2)
        self.assertIn("等待資料。" * 100, read["content"])
        self.assertEqual(read["progress"], "等待資料。" * 100)
        self.assertNotIn("progress_truncated", read)
        self.assertEqual(before, self.snapshot())

    def test_read_then_append_preserves_progress_beyond_list_excerpt(self):
        progress = "甲" * 240 + "原始結尾。"
        self.run_tool("create", "--work", "long.md", payload={
            "fields": {"goal": "Check TLS", "progress": progress, "next": "Verify certificate"}})
        read = self.run_tool("read", "--work", "long.md")
        self.run_tool("update", "--work", "long.md", payload={
            "version": read["version"], "fields": {"progress": read["progress"] + "已驗證。"}})
        updated = self.run_tool("read", "--work", "long.md")
        self.assertEqual(updated["progress"], progress + "已驗證。")
        self.assertNotIn("progress_truncated", updated)

    def test_create_summary_and_details_then_read_preserving_existing_work(self):
        self.write_work()
        payload = {"title": "new audit", "fields": {"goal": "Check TLS", "progress": "TLS pending.",
                   "next": "Read config", "notes": "Do not change timeout."},
                   "details": "Manual evidence\n\n### Config\nport=7319\n"}
        created = self.run_tool("create", "--work", "new.md", payload=payload)
        self.assertEqual(created["work"], "new.md")
        read = self.run_tool("read", "--work", "new.md")
        self.assertEqual(read["progress"], "TLS pending.")
        self.assertIn("## 詳細紀錄\nManual evidence", read["content"])
        self.assertIn("Do not change timeout.", read["content"])
        before = self.snapshot()
        error = self.run_tool("create", "--work", "new.md", payload=payload, expected=2)
        self.assertEqual(error["code"], "exists")
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.run_tool("read", "--work", "config-audit.md")["content"], RECORD)

    def test_create_and_update_refuse_control_characters_before_writing(self):
        # A non-raw Python string turns "J:\gotmp\axrg303-golden\tt_*.pdf" into BEL and TAB; refuse it unwritten.
        fields = {"goal": "Compare prints", "progress": "Golden set saved.", "next": "Rerun compare"}
        mangled = "J:\\gotmp\axrg303-golden\tt_*.pdf"
        cases = (({"title": "print\tcompare", "fields": fields}, "title", "U+0009 at offset 5"),
                 ({"fields": {**fields, "notes": mangled}}, "notes", "U+0007 at offset 8"),
                 ({"fields": {**fields, "environment": "shell\x7f"}}, "environment", "U+007F at offset 5"),
                 ({"fields": fields, "details": "line one\nbell\x07"}, "details", "U+0007 at offset 13"))
        for payload, name, where in cases:
            with self.subTest(value=name):
                error = self.run_tool("create", "--work", "print.md", payload=payload, expected=2)
                self.assertEqual(error["code"], "input")
                self.assertIn(f"{name} contains control character {where}", error["message"])
                self.assertEqual(self.snapshot(), {})
        literal = "J:\\gotmp\\axrg303-golden\\tt_*.pdf"
        created = self.run_tool("create", "--work", "print.md", payload={
            "fields": {**fields, "notes": literal}, "details": "col1\tcol2\r\nnext\n"})
        read = self.run_tool("read", "--work", "print.md")
        self.assertIn(f"注意：{literal}\n", read["content"])
        self.assertIn("col1\tcol2\nnext", read["content"])
        before = self.snapshot()
        for payload, name in (({"fields": {"next": "Rerun\x1b[0m"}}, "next"),
                              ({"replacement": read["content"] + "\x0c"}, "replacement")):
            with self.subTest(update=name):
                error = self.run_tool("update", "--work", "print.md",
                                      payload={"version": created["version"], **payload}, expected=2)
                self.assertEqual(error["code"], "input")
                self.assertIn(f"{name} contains control character", error["message"])
                self.assertEqual(before, self.snapshot())

    def test_create_validates_before_writing_and_respects_git_tracking(self):
        payload = {"fields": {"goal": "Audit", "progress": "Port checked", "next": "Read readiness"}}
        invalid = {"fields": {**payload["fields"], "status": "done"}}
        self.run_tool("create", "--work", "bad.md", payload=invalid, expected=2)
        self.assertEqual(self.snapshot(), {})
        subprocess.run(["git", "init", "--quiet", str(self.project)], check=True, capture_output=True, timeout=30)
        ignore = self.project / ".gitignore"
        ignore.write_bytes(b"# Existing\n*.log\n")
        self.run_tool("create", "--work", "audit.md", payload=payload)
        self.assertEqual(ignore.read_text(), "# Existing\n*.log\n/.feather/handoffs/\n")
        self.run_tool("create", "--work", "tracked.md", payload={**payload, "tracking": "track"})
        self.assertEqual(ignore.read_text(), "# Existing\n*.log\n# cc-feather: track /.feather/handoffs/\n")
        index = subprocess.run(["git", "-c", f"safe.directory={self.project.as_posix()}", "-C",
                                str(self.project), "ls-files"], capture_output=True, check=True, timeout=30)
        self.assertEqual(index.stdout, b"")

    def test_legacy_update_requires_reviewed_replacement_for_multiline_field(self):
        legacy = RECORD.replace("進度：port=7319；readiness 待確認。", "進度：\n- port=7319\n- readiness 待確認")
        path = self.write_work(content=legacy)
        read = self.run_tool("read", "--work", path.name, expected=2)
        self.run_tool("update", "--work", path.name, payload={"version": read["version"],
                      "fields": {"progress": "Port checked."}}, expected=2)
        self.assertEqual(path.read_bytes(), legacy.encode())
        replacement = RECORD.replace("人工證據保留。", "人工證據保留。\n- port=7319\n- readiness 待確認")
        saved = self.run_tool("update", "--work", path.name, payload={"version": read["version"],
                              "replacement": replacement})
        self.assertEqual(saved["content"], replacement)

    def test_update_preserves_manual_text_and_rejects_stale_version(self):
        self.write_work()
        original = self.run_tool("read", "--work", "config-audit.md")
        updated = self.run_tool("update", "--work", "config-audit.md", payload={
            "version": original["version"], "fields": {"progress": "Readiness verified; tests not run."}})
        self.assertNotEqual(updated["version"], original["version"])
        self.assertIn("人工證據保留。", updated["content"])
        self.assertIn("timeout 等待使用者決定。", updated["content"])
        current = self.snapshot()
        conflict = self.run_tool("update", "--work", "config-audit.md", payload={
            "version": original["version"], "fields": {"next": "Discard new evidence"}}, expected=2)
        self.assertEqual(conflict["code"], "conflict")
        self.assertEqual(current, self.snapshot())
        final = self.run_tool("update", "--work", "config-audit.md", payload={
            "version": updated["version"], "fields": {"next": "Await timeout decision"}})
        self.assertEqual(final["next"], "Await timeout decision")

    def test_details_update_preserves_sibling_sections_and_crlf_across_retries(self):
        sibling = "## 詳細紀錄補充\nUNREQUESTED NOTES\n"
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=repr(newline)):
                path = self.write_work(content=(RECORD + sibling).replace("\n", newline))
                for detail in ("first update", "second update"):
                    read = self.run_tool("read", "--work", path.name)
                    self.run_tool("update", "--work", path.name,
                                  payload={"version": read["version"], "details": detail})
                    data = path.read_bytes()
                    self.assertIn(sibling.replace("\n", newline).encode(), data)
                    self.assertNotIn(b"\r\r\n", data)
                    self.assertEqual(data.count(("## 詳細紀錄" + newline).encode()), 1)

    def test_duplicate_details_headings_require_reviewed_replacement(self):
        path = self.write_work(content=RECORD + "## 詳細紀錄\nSECOND MANUAL EVIDENCE\n")
        before = path.read_bytes()
        read = self.run_tool("read", "--work", path.name)
        result = self.run_tool("update", "--work", path.name, payload={
            "version": read["version"], "details": "new"}, expected=2)
        self.assertEqual(result["code"], "format")
        self.assertEqual(path.read_bytes(), before)

    def test_tracking_failure_reports_saved_create_and_update_for_recovery(self):
        subprocess.run(["git", "init", "--quiet", str(self.project)], check=True, capture_output=True, timeout=30)
        ignore = self.project / ".gitignore"
        ignore.write_bytes(b"\xff")
        fields = {"goal": "Audit", "progress": "Port checked", "next": "Read readiness"}
        created = self.run_tool("create", "--work", "saved.md", payload={"fields": fields}, expected=2)
        self.assertEqual(created["status"], "partial")
        self.assertEqual(created["state"], "saved")
        self.assertEqual(Path(created["work_path"]), self.directory / "saved.md")
        read = self.run_tool("read", "--work", "saved.md")
        self.assertEqual(created["version"], read["version"])
        self.assertIn("recovery", created)
        updated = self.run_tool("update", "--work", "saved.md", payload={
            "version": read["version"], "fields": {"progress": "New evidence retained"}}, expected=2)
        self.assertEqual(updated["state"], "saved")
        self.assertNotEqual(updated["version"], read["version"])
        self.assertEqual(self.run_tool("read", "--work", "saved.md")["progress"], "New evidence retained")
        self.assertEqual(ignore.read_bytes(), b"\xff")
        ignore.write_bytes(b"# corrected by user\n")
        recovered = self.run_tool("update", "--work", "saved.md", payload={
            "version": updated["version"], "fields": {"next": "Continue audit"}})
        self.assertEqual(recovered["next"], "Continue audit")


if __name__ == "__main__":
    unittest.main()
