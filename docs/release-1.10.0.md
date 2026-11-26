# v1.10.0

新增明確呼叫的 `test-design` 與 `test-speedup`。前者依需求提出能揭露具體缺陷的最小測試；後者分析加速機會，透過 Python 紀錄工具保留建議決策、執行增量分析並比較條件相同的成功量測。兩個技能隨 plugin 提供，量測與實作依使用者授權進行。詳見[測試技能](testing-skills.md)。

來源對齊 cc-feather v0.48.0（`fbde1ae`）。自 v0.42.1 起 handoff runtime 與技能規則沒有上游變動；本次同步測試的共用 fixture、同程序 CLI 呼叫及 subprocess timeout，保留程序邊界測試與既有 Codex 調整。Claude 專用的 `related-tests` 設定開關、驗收流程與資源 Runner 未移植。

驗證：handoff 417 項（408 通過、9 項平台／權限條件略過）、加速紀錄工具 39 項與 plugin setup 28 項全部無失敗。Codex 與 cc-feather 的加速紀錄互讀及決策相容驗證通過；來源雜湊、語法、技能格式、相對連結與 diff 檢查通過。詳見[驗收紀錄](handoff-tool-validation.md)。

本版本為 Git marketplace plugin，未重建獨立安裝器執行檔。更新 marketplace 後重新安裝 plugin，核對版本並開新 session 載入新版技能。
