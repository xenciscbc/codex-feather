# v1.11.1

修正交接工具讀取長進度時只回傳前 240 字的問題。先用 `read` 讀取進度、追加內容再用 `update` 存回，現在可以保留原文。`read` 回傳完整的 `progress`，不再附上 `progress_truncated`。`list` 保留 240 字的摘要與截斷標記。

本版對齊 cc-feather v0.52.1。既有交接檔不需轉換，先前已覆寫而遺失的文字無法自動還原。交接測試 409 項通過、9 項略過，兩套工具交替讀寫的結果見[驗收紀錄](handoff-tool-validation.md)。

更新 plugin 後開新 session 即可載入修正。本版沒有變更全域入口、角色或分派設定。
