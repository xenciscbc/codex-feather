# v1.12.0

新增手動啟用的 [`$claude-collab`](plugin.md#與-claude-code-協作)。Codex 會綁定第一個透過 ai-mcp 提出有效請求的 Claude Code session。重新呼叫技能可更換對象，說「解除 Claude 協作模式」可停止並清除綁定。

協作期間，Codex 只在使用者授權及派工列出的檔案範圍內實作、審查或修復。遇到疑義、受阻或完成時，Codex 回覆原本的 Claude session 並結束當輪。收件確認與送達追蹤由 ai-mcp 處理。協作期間暫停交接維護，不管理租約、不轉派實作，Git 僅用於查詢 worktree 路徑。

使用前請確認 ai-mcp 已連線，具備 Python 3.11+、Git、`CODEX_THREAD_ID`，且 Codex 可以寫入主要 worktree 的 `.feather/claude-collab/`。請由 Claude 設定 Git 忽略此目錄。每個 Codex session 使用獨立的綁定檔，既有檔案不會自動啟動協作。

Windows 版 Git 將分工技能範本轉為 CRLF 換行時，安裝後的檢查曾誤報技能無效。現在安裝與檢查都支援 LF 和 CRLF，保留檔案原始內容。

更新 Plugin 後開啟新的 Codex session 即可使用。本版無須重新安裝角色或更新全域入口。
