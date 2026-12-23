# v1.12.2

本版修正 [`$claude-collab`](plugin.md#與-claude-code-協作) 從主工作樹啟動後，無法接受同一儲存庫其他 worktree 派工的問題（F01）。

- Claude 每次派工可指定已登記的 worktree 根目錄絕對路徑，例如 `D:/project/.claude/worktrees/feature-a`。新派工未指定時，預設使用啟動協作時的 worktree。
- 綁定工具固定從啟動目錄執行。`bind` 和 `check` 會驗證指定位置，並以 `target_worktree` 回傳本次工作目錄。切換工作位置無須重新綁定 Claude session，狀態檔格式維持不變。
- 若指定位置已失效、屬於其他儲存庫、超出使用者授權或遭沙箱拒絕，Codex 會回報受阻，不會自行改到其他位置執行。

更新 Plugin 後開啟新 session 並手動呼叫 `$claude-collab` 即可使用。無須重新執行 setup。
