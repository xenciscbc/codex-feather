# v1.9.1

Handoff Python 工具與指引對齊 cc-feather v0.42.1（`005ec3c`）。建立及更新時拒絕標題、欄位中的 C0／DEL 控制字元，多行 details／replacement 僅允許 TAB、LF、CR，避免 Windows 路徑的意外跳脫字元污染紀錄。驗證失敗時不寫入資料；既有舊紀錄仍可讀取，更新其他欄位時保留原內容。

保留 Codex 的 ctime、型別與 UTF-8 調整，並同步上游回歸測試與來源雜湊。Claude 的 per-Plan Review level 不在此次 handoff 同步範圍。

驗證：handoff 416 項（396 通過、20 項平台／權限條件略過），plugin setup 28 項通過；來源雜湊、Python 語法與 diff 檢查通過。額外型別檢查有 18 個既有錯誤，與修改前基準逐字一致，未新增錯誤。詳見 [驗收紀錄](handoff-tool-validation.md)。

本次發布為 Git marketplace plugin，未重建獨立安裝器執行檔。更新 marketplace 後重新安裝 plugin，核對版本並開新 session 載入新版技能。
