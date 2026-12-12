# v1.11.0

新增須明確呼叫的 `$worktrees` 與 `$leases`。前者列出各 checkout 的分支、變更、交接與租約，後者可取得、續租、歸還或依使用者決定接管租約。列清單時可能補回遺失的 Git 鎖並清理孤立租約。需要嚴格唯讀時，請使用 `git worktree list --porcelain` 查看 Git 登記資訊。詳見 [worktree 與租約](worktrees.md)。

交接測試與租約工具對齊 cc-feather `e55eb0c`。Codex 續租會更新接管版本，即使在同一秒內續租也會拒絕舊版本。列清單時會保留格式異常的租約並回報殘留的短期鎖。若停放時檢查分支包含關係逾時，工具會保留 HEAD 並繼續歸還租約。

`analyst`、`executor` 和 `security-executor` 的預設模型改為 `gpt-6.3-astra`，推理強度均為 `high`。`scout` 和 `mech-executor` 維持原值。已儲存的角色設定仍優先於安裝範本。

交接、租約、plugin setup、快照部署與加速紀錄共 606 項測試通過，另有 9 項因平台或權限略過。模型、試跑與審查設定另有 42 項測試通過。跨工具續租與接管驗證詳見[驗收紀錄](handoff-tool-validation.md)。

本版透過 Git marketplace 提供。更新並重新安裝 plugin 後，請開新 session 載入技能。既有安裝可用 [setup](plugin.md) 更新 delegation 入口。本次未重建獨立安裝器執行檔。
