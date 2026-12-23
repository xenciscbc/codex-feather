# v1.12.1

本版調整 [`$claude-collab`](plugin.md#與-claude-code-協作) 的兩項行為。

- 啟動時，綁定工具會在主要 worktree 的 `.feather/claude-collab/` 中建立內容為 `*` 的 `.gitignore`。已有檔案會原樣保留。工具不修改專案根目錄的忽略規則，也不取消既有追蹤。
- Claude 明確指名的測試可唯讀查詢專案 Git 資訊，並在隔離的暫存測試儲存庫中執行 Git 寫入。不得修改專案 Git 狀態、推送或發布。無法確認影響範圍時，Codex 會先回報 Claude。

更新 Plugin 後開啟新 session 並手動呼叫 `$claude-collab` 即可使用。無須重新執行 setup。
