# 測試技能

來源為 cc-feather 0.48.0，移植 `test-design` 與 `test-speedup`，共用測試準則並保留明確呼叫模式。來源 commit、檔案雜湊與適配範圍見[來源清單](cc-feather-testing-manifest.json)。

| 技能 | 用法 | 結果 |
| --- | --- | --- |
| `test-design` | `$test-design path/to/spec.md`；未指定時使用對話中最近的提案 | 按需求或 ticket 提出測試、各自能抓出的缺陷、預期結果來源、最小資料量、執行次數、現有覆蓋與資源風險；靜態分析，不跑測試 |
| `test-speedup` | `$test-speedup tests` | 先分析測試與 runner 設定，指出加速與刪除候選、保留覆蓋的依據；量測須有對應範圍的授權 |
| 顯示加速紀錄 | `$test-speedup show`、`show items declined`、`show runs` | 唯讀查看摘要、建議狀態與歷次分析／量測 |
| 完整重查 | `$test-speedup --full tests` | 重查指定範圍，保留既有採用／拒絕決策 |
| 修剪加速紀錄 | `$test-speedup prune --keep-measurements 5` | 先預覽；確認相同選取與版本後才移除。未決、已採用與已拒絕項目不會被刪除 |

兩個技能都不會因提出建議便修改測試或開始實作。加速建議不能降低 assertion 強度、增加 skip、放寬 timeout 或減少生成案例；刪除候選須指出等價覆蓋，替代測試先完成才可移除原測試。`test-design` 的新測試依能揭露的不同缺陷選擇層級與資料量，避免重複驗證同一件事。

`test-speedup` 用 Python 3.11+ 的標準函式庫工具維護 `.feather/test-speedup/record.json` 及 `measurements/`。Git 專案的各 checkout 共用主 worktree 的儲存區，非 Git 專案使用自己的目錄；內部 `.gitignore` 忽略紀錄，不改專案根目錄的 ignore 規則。工具重用旁邊 handoff 的安全路徑、Git 與 CLI helpers，因此部署時需保留完整 plugin `skills/`。兩個新技能不加入 standalone handoff 安裝元件。

增量分析比較測試檔及其 shared fixtures／runner 設定的內容雜湊，runner／plugin 版本由指定檔案唯讀取得。每次仍檢查完整範圍的執行設定；只有使用者決定才能把建議標成 picked 或 declined。每次寫入核對讀取版本；若已變動，重讀整合後再試。此紀錄工具沒有跨程序鎖，不能保證同時寫入不遺失更新，應由主 Agent 協調單一寫入者。

量測只比較命令、測試選取、並行度、覆寫設定、限制及排除項相同且成功的執行。被終止或資源限制中斷的執行是未完成，不算加速成果。Codex 版使用[資源判斷指引](../skills/test-speedup/references/resource-safety.md)，未攜入 Claude 專用 Runner、Checkout lease、Claims 或驗收關卡；沒有可驗證的資源限制時保留靜態報告，另處理需要量測的部分。

`related-tests` 暫未納入：上游此技能是切換 Related-test acceptance 的設定入口，依賴 Claude 的設定儲存、delegation、Test suite catalogue 與 landing/release 驗收流程。直接複製會留下無效入口；需另行設計 Codex 的設定與驗收契約。本次新技能仍會查找既有相關測試，並遵守目標專案原有的必跑測試規則。
