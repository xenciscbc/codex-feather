# Git worktree 與 checkout 租約

同一個 Git 儲存庫有多個工作目錄時，用 `$worktrees` 查看各處還有哪些工作，用 `$leases` 登記哪個 session 正在使用哪個 checkout。兩個技能都必須明確呼叫。安裝 plugin、開啟專案、執行 setup 或接續交接都不會自動取得租約。

## 查看各個 checkout

> **列清單可能寫入。** `$worktrees` 和 `$leases list` 會為持有中卻未上鎖的 linked worktree 補回 Git 鎖，並清理 Git 已不再登記的 checkout 所留下的孤立租約。`acquire` 也可能執行這些維護操作。要求嚴格唯讀時不執行這些命令。只需要 Git 的路徑、分支與鎖定資訊時，可用 `git worktree list --porcelain`。只需要交接清單時可用 `$handoff-list`。

清單先列主 worktree，再列各 linked worktree。每筆列出路徑、分支或 detached HEAD、目錄是否存在、Git 是否標記為可清理、租約與鎖的持有者、未提交和未追蹤的檔案，以及相對預設分支的提交差距。每類檔案最多顯示 100 個路徑，另列總數。比較優先採用本地預設分支，並標明實際使用的 ref。

交接工具會讀取主 worktree 的交接儲存區和其他 checkout 的本地交接。依 `環境` 中的完整路徑對應 checkout，同時吻合時選最長路徑。舊交接沒有路徑時，清單可能無法把它歸到某個 checkout。查看或接續這些紀錄請依[交接說明](handoff.md)操作。

清單會回報補鎖、已移除和保留的孤立租約。若租約 ID 或版本格式錯誤，或 JSON 有重複欄位，工具會保留檔案並回報原因，跳過該筆補鎖與清理。只要 Git 仍登記該 checkout，即使目錄遺失或 Git 已標記為可清理，也會保留租約。無法辨識某個 checkout 的識別碼時，工具會暫停所有孤立租約清理。請留意 `complete: false`、未知項目的原因和未受鎖保護的租約。「未登記使用」無法證明目錄可安全重用。

## 取得、續租和歸還

| 想做的事 | 可以這樣說 |
| --- | --- |
| 只取得一次 | 用 `$leases` 為目前 checkout 取得租約，session 叫 beta，用途是修正匯出。 |
| 維護到工作結束 | 用 `$leases` 在這次修正期間管理目前 checkout 的租約，工作結束時歸還。 |
| 更新用途 | 用 `$leases` 續租 beta 在這個 checkout 的租約，用途改成驗證匯出。 |
| 歸還 | 用 `$leases` 歸還本 session 的租約，保留原分支。 |
| 歸還並停放 | 用 `$leases` 歸還指定 linked worktree 的租約，已合併且乾淨時停放。 |

單次取得後保留回傳的 `lease_id`，續租和歸還需要同一個 ID。指定整項工作由主 Agent 管理時，主 Agent 會在各 checkout 開始寫入前取得各自的租約，於里程碑、受阻、等待回覆及完成時續租，停止使用時歸還。交接歸檔和租約歸還各自獨立。租約只供協作，無法阻擋其他工具寫入，也不授權更動既有檔案。

- 遇到 `held` 或 `locked` 時，先看持有者、用途、開始與最後活動時間，或 Git 鎖的原因。沒有自動逾時接管。使用者決定接管特定租約後，工具以當時顯示的 `version` 核對。即使同一秒內只續租、用途未變，Codex 也會更新版本。若版本已變更就停止，重新確認後才能接管。舊持有者收到 `changed-hands` 後須停止使用該 checkout。
- 一般歸還保留工作目錄和 HEAD。加上 `--park` 時，工具會先檢查 linked worktree 的分支、未提交和未追蹤檔案，確認分支已被本地預設分支包含，才將 HEAD 分離到該分支的最新提交。也可用 `--continue-in` 指定接手的 checkout 作為替代目標。停放不會刪除分支或 worktree。停放和歸還的結果要分別核對。若分支包含關係的檢查逾時，工具會保留 HEAD 並繼續歸還。
- 若出現 `critical_section_left`，表示操作結束時留下了短期鎖。請連同原本操作的結果一起回報，先確認持有者，勿自行刪鎖。
- 主 worktree 無法加 Git worktree 鎖。Linked worktree 保留上游的 `cc-feather lease <lease_id>` 鎖定原因。歸還只會移除該租約自己的鎖。Codex 不會認領 Claude Code 的 session 鎖。

## 位置與相容性

需要 Git 和 Python 3.11+。工具使用標準函式庫，入口為 plugin 的 `skills/leases/scripts/leases.py`，依賴相鄰的 `skills/handoff/scripts/`。即使交接採用本地追蹤或指定根目錄，所有 checkout 仍共用主 worktree 的 `.feather/leases/`，目錄內的 `.gitignore` 會忽略租約。無法存取主 worktree 時，請先處理工具回報的路徑或權限問題。跨電腦或 Windows 和 WSL 共同使用同一個 checkout 不在支援範圍內。

兩個技能只隨 plugin 提供。完整參數與回傳狀態見 [leases](../skills/leases/SKILL.md) 和 [worktrees](../skills/worktrees/SKILL.md)。實作對齊 cc-feather `e55eb0c`，Codex 取得或接管租約時預設記錄 `runtime: codex`。移植範圍見[來源清單](cc-feather-worktrees-manifest.json)與[上游授權](cc-feather-LICENSE.txt)。
