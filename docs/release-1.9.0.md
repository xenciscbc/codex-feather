# v1.9.0

Handoff 規則與 Python 工具指引對齊 cc-feather v0.41.0（`350fb97`）。新增 `$handoff-history` 明確呼叫入口，預設唯讀列出最近十筆完成紀錄，支援日期、工作名稱、關鍵字與封存篩選，以及依編號查看全文。交接清單或接續入口沒有未完成工作時，提示可查詢完成歷史。

補齊 Python JSON 產生端的 UTF-8 設定指引與中文／emoji 回歸測試。上游 handoff Python runtime 自 0.32.0 起沒有變更；既有交接格式、Codex ctime 一致性檢查與型別修正保留。cc-feather 的 leases、merge-upstream 與 Claude 設定／分派流程不在本次同步範圍。

驗證：handoff 415 項（395 通過、20 項平台／權限條件略過），plugin setup 28 項全數通過；來源雜湊、Python 語法、skill 連結、明確呼叫設定與 diff 檢查通過。新歷史入口尚未執行模型實際操作演練。詳見 [驗證紀錄](handoff-tool-validation.md)。

更新 marketplace 後重新安裝 `codex-feather@codex-feather`，核對已安裝版本並開新 session 載入新版技能。本次發布為 Git marketplace plugin，未重建獨立安裝器執行檔。
