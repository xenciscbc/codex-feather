# v1.8.0

Python handoff 工具與維護規則對齊 cc-feather v0.32.0（`c783a32`）。未追蹤交接的 linked worktree 改為共用主 worktree 的交接儲存區，來源基準仍描述目前工作的 checkout；共用儲存區不可寫入時回報錯誤，不會改存 worktree 內。

新增共同歷史寫入鎖、明確決定後才可執行的過期鎖清理 `unlock`、其他 checkout 遺留紀錄的 `other_stores` 回報，以及搬入已確認紀錄的 `adopt`。原有交接格式、Codex 計畫審查紀錄與 Windows ctime 檢查保留。cc-feather 0.32.0 的 delegation 資源風險 runner 不在本次同步範圍。

驗證：handoff 回歸 413 項（393 通過、20 條件略過），plugin setup 28 項全數通過；Codex 與 cc-feather 公開 CLI 的建立、讀取、完成歸檔及歷史查詢互通驗證通過。Python 語法、來源雜湊及 diff 檢查通過。環境未安裝 mypy，未執行型別檢查；未執行新的模型行為測試或實測 Codex desktop worktree session 的共用儲存區寫入權限。詳見 [驗證紀錄](handoff-validation.md)。

更新 marketplace 後重新安裝 `codex-feather@codex-feather`，核對已安裝版本並開新 session 載入新版技能。本次發布為 Git marketplace plugin，未重建獨立安裝器執行檔。
