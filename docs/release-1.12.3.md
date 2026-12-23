# v1.12.3

本版修正 [`$claude-collab`](plugin.md#與-claude-code-協作) 在 linked worktree 工作時，無法讀取主工作樹中指定 ticket 的問題。

- Claude 在派工中以絕對路徑逐一列出的參考檔案，可以位於 `target_worktree` 之外。例如 Claude 指定 `D:/project/.scratch/F01.md` 時，Codex 可以唯讀開啟這份 ticket，不能修改它，也不能據此讀取同目錄的其他檔案。
- 修改派工檔案及執行測試仍限於 `target_worktree`。使用者授權範圍與沙箱限制仍然優先。

更新 Plugin 後開啟新 session 並手動呼叫 `$claude-collab` 即可使用。無須重新執行 setup。
