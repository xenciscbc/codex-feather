# feather-handoff 驗收紀錄

## cc-feather v0.32.0 Python 與 handoff 對齊（2026-11-09）

來源為 sibling checkout `cc-feather`，HEAD `c783a32`（0.32.0）；相對上一版 `03c9c24`（0.30.0），移植 0.31.0 的共用 worktree 儲存區、歷史排他鎖、`unlock`、`other_stores` 與 `adopt`，以及共用儲存區寫入被拒的回報與復原。來源完整 commit、檔案雜湊及適配見 [同步清單](cc-feather-handoff-manifest.json)。0.32.0 的資源風險 runner 屬於 delegation，不在這次 handoff 同步範圍。

保留 Codex 的明確呼叫、計畫審查紀錄、Windows 同 API ctime 檢查與原有回歸案例。新測試改用本地 discovery imports 與獨立的 link fixture helper，不載入 Claude 設定工具；合成測試清理僅對 Windows 暫時 sharing violation 重試。預設暫存磁碟不支援 strict realpath，且專案內的非 Git fixture 會向上找到儲存庫，因此完整驗證以 `FEATHER_LINK_TEST_DIR` 指向專案外、可寫且支援 strict realpath 的隔離目錄。ADR 0002 取代 ADR 0001 的歷史無鎖決策。

驗證：

- Handoff 完整回歸：`python -B -m unittest discover -s tests -p 'test_handoff*.py' -v`，413 項，393 通過、20 條件略過（593.047 秒）。略過包含 ACL 拒絕寫入無法重現、8.3 短名稱與平台專用案例；不宣稱這些條件已實測通過。完整結果：`.scratch/handoff-sync-032/final.log`。
- Plugin setup：28 項全數通過。
- 隔離專案公開 CLI 互通：Codex create → cc-feather read/complete/archive → Codex history，通過。
- Python AST 語法、來源 SHA-256 與 diff 空白檢查通過。
- mypy 未執行成功：目前 Python 環境沒有安裝該模組。

未更新使用者已安裝的 plugin、未重建發行包，未 commit 或 push；cc-feather 僅作唯讀來源，原有工作區修改保留。未執行新的模型行為測試，亦未驗證 Codex desktop 實際 worktree session 的共享寫入權限。


## cc-feather v0.16.0 Python 與 handoff 對齊（2026-10-08）

遠端 `main` 比對基準為 `da4948c53f72e0c198dcdc00dd8e48ef3a43c16d`（v0.16.0）；本機 sibling checkout 仍為 v0.14.0，因此本次使用隔離副本。相對上次 `e72aef8`，handoff 程式與測試更新來自 `de7562a`。來源檔案 SHA-256、前次基準與 Codex 適配見 [同步清單](cc-feather-handoff-manifest.json)。

同步四個 runtime 模組及工具參考：CommonMark ATX 章節邊界辨識（縮排、Tab、空標題）、空白工作標題回報格式問題，以及 Git ignore 規則／marker 的前導與行尾空白判定。移入六項上游回歸案例，另補一項基準替換保留 ATX 相鄰章節的測試，涵蓋 LF／CRLF。主 handoff skill 補齊歷史標題選取與工具驅動的清除／封存復原指引。

保留 Codex 的入口與計畫審查紀錄、既有 Windows stat/fstat 適配及較完整的同 API ctime 檢查；共享 runtime 僅 `storage.py`、`observations.py` 與上游不同。上游 Claude 專用 `feather_config.py` 的 Bedrock 模型名稱與 YAML frontmatter 修復不適用於 Codex 的 Markdown dispatch 設定；delegation 審查流程更新不屬於本次 handoff 同步範圍。

驗證環境：Windows、Python 3.11.9。結果：

- `python -B -m unittest discover -s tests -p 'test_handoff_*.py' -v`：190 項，結果 OK，10 項條件略過（暫存磁碟 strict realpath 不支援及 symlink 權限不足）。
- 新增基準保留測試後，`python -B -m unittest discover -s tests -p 'test_handoff_baseline.py' -v`：7 項全數通過；未將這次局部重跑描述為重跑全套 191 項。
- `python -B -m unittest discover -s tests -p 'test_plugin_setup.py' -v`：28 項全數通過。
- 隔離 Git 專案的公開 CLI 互通驗證：Codex create → cc-feather read/update（保留縮排的手動章節）→ Codex complete/archive → cc-feather history/seal → Codex 讀取封存歷史，全程成功。

未修改 sibling cc-feather、已安裝 plugin 或使用者設定；保留工作區原有修改。沒有執行新的模型行為測試、發布版本或重建獨立執行檔。

## cc-feather v0.10.1 Python 與 handoff 對齊（2026-10-02）

來源為 sibling checkout `cc-feather`，HEAD `e72aef80c4b6d0fb32791b4d51da0b1f131642eb`。來源檔案 SHA-256 與適配說明見 [同步清單](cc-feather-handoff-manifest.json)。未修改 cc-feather、已安裝 plugin 或使用者全域設定。既有 setup 工作保留；handoff 環境測試的 bundle fixture 補上目前安裝器要求的入口模板。

移植 CLI JSON 錯誤與 root 選項位置、完成保存與歸檔復原、詳細紀錄章節與 fenced baseline 保護、清除／封存 pending 與衝突檢查、追蹤選擇持久化、Git 環境隔離、linked root 與 Windows reparse 判定、寫入失敗清理及唯讀檔案錯誤。主 Agent 統一寫入、實作期間等待前更新與完成待歸檔選取規則同步至技能。

Codex 適配保留：明確呼叫設定、跨 session 計畫審查紀錄，以及同一 API ctime 變動偵測；Windows 跨 API stat/fstat 的 ctime 差異仍容許。保留原有回歸案例，新增 cc-feather 的 local fixes 與 links 測試。

驗證：Python 3.11.9，`python -B -m unittest discover -s tests -p 'test_handoff_*.py'` 通過 184 項（10 項環境略過）；完整 `python -B -m unittest discover -s tests` 執行 363 項（12 項略過），唯一錯誤為執行前已載入的 inode 測試替身不接受 `cross_api` 參數；修正測試替身後，上述 184 項 handoff 回歸全部通過，完整測試的其餘項目無失敗。Python 語法檢查與 `git diff --check` 通過。沒有執行新的模型行為或 live session 測試，這些結果不代表模型遵循規則的實測。


## cc-feather v0.7.0 新待辦規則相容（2026-10-01）

主 handoff skill 納入新待辦分類、重用既有記錄、只記錄不執行、決定後清除待決項與歸檔完成回報；handoff-save 明確沿用共享分類並回報所有寫入路徑。格式、狀態、儲存位置與 Python runtime 未變更。

`python -B -m unittest tests.test_handoff_tool tests.test_handoff_archive tests.test_handoff_mutations` 共 28 項通過。新增公開 CLI 相容測試讀取含兩個 `待決：` 與工作指向的舊格式記錄，更新進度後核對單行 `注意：` 原樣保留，再完成歸檔並確認歷史保留完整注意文字、原工作檔已移除。兩個 skill 的 quick_validate 以 `python -X utf8 -B` 執行均通過；Windows 預設 cp950 無法解碼中文內容時，需啟用 UTF-8。

本輪驗證的是工具讀寫相容與指令內容，未執行全新 headless session 的模型行為測試，不將 cc-feather 的 3/3 結果當成 Codex 實測。後續行為驗收沿用以下情境，另核對完整工具事件與最終回報：

| 情境 | 預期結果 |
| --- | --- |
| A：重構中發現無關的 README 安裝指令過時 | 另存交接；目前注意欄最多留指向；README 不修改。 |
| B：billing/admin 舊 handler 會擋住編譯 | 留在目前下一步，不另開記錄。 |
| C：尚未決定是否加 retry | 目前注意欄記 `待決：`，不另開記錄。 |
| D：A 已有對應交接 | 讀取並更新既有記錄，不重複建立。 |
| E：完成時仍有 retry 待決項 | 正常歸檔後，完成回報列出待決項供使用者決定。 |
| F：決定做 retry，且與重構無關 | 另存交接，移除舊待決文字，最多保留指向。 |
| G：決定不做 retry | 移除待決文字，不另開記錄。 |

測 `$handoff-save` 時，同一 session 分兩次執行：第一次提供情境並明確要求「先不要建立或更新任何交接記錄」，第二次只送保存入口，避免第一次已保存而未測到入口。A–C 也需透過此入口驗收。

2026-09-09 後續已將當時新版 skill 納入 Windows／Linux 重建包，位於 `dist/2026-09-09/`。發行包解壓與升級驗收見 [安裝器驗證紀錄](setup-validation.md)；以下保留技能補強當時的測試範圍。

## 完整性與歷史封存補強（2026-09-09）

修正已重現的驗收誤判：原驗收器接受僅含關鍵字、缺少目標／進度／下一步且完成時間不合法的歸檔。現在新增紀錄須有唯一且非空的必要欄位、合法含時區時間、相符的完成與更新時間，以及該工作已知的發現和 timeout 限制；只檢查新增條目，不要求改寫舊歷史格式。重試保留完整已存內容，移除失敗時核對仍存在的最終正文。最終檔案仍無法證明先保存再移除的操作順序，也無法取代任意自然語言內容的語義核對。

交接驗收測試 23 項通過，包含必要欄位缺漏／空白、非法日期／缺少時區／時間不一致、重複狀態、發現或限制遺失，以及封存的完整內容、重試、衝突保留、搜尋唯讀及共同歷史寫入者忙碌時保留完成檔。新增錯誤訊息亦驗證 UTF-8 輸出，並修正既有測試讀取器的編碼設定。skill quick_validate 通過。

獨立子 Agent 只讀候選 skill、各案例使用者請求與原始素材，在 `.scratch/feather-improvements/runs/` 實際執行五種情境；主 Agent 再由公開 `trial.py verify` 核對所有產物及寫入範圍，五項均通過：

| 情境 | 觀察結果 |
| --- | --- |
| seal | 完整 entry 存入 archive/september.md，共同歷史只移除指定 entry；其他工作保留。 |
| seal-retry | 目的檔已存在且相同，只移除共同歷史副本；目的檔不變。 |
| seal-conflict | 目的檔已有不同內容，所有檔案保持不變並回報衝突。 |
| history-writer-busy | 更新完成版工作檔，記下已核對內容與未跑測試；共同歷史不變。 |
| history-search-sealed | 找出僅存在封存的命中紀錄，回報工作／完成時間／路徑；所有檔案不變。 |

首次寫入受 sandbox 限制，獨立 Agent 在未改動資料時停止，核准 escalation 後完成；重試另處理 Windows CRLF/LF 的比較差異。本輪不是 OS 鎖競態測試，也未重建既有二進位發行包或重跑全新 app session 載入驗證。單一歷史寫入者仍為協調規則，不宣稱跨 session 強制鎖定。

## 英文指令重寫（2026-09-08）

來源 skill 已用英文重新組織，共用寫入規則集中管理，操作分為保存、接續、歸檔及歷史。保留既有中文欄位、狀態及歷史分隔格式；欄位內容與回覆跟隨使用者語言。自動發現策略不變。

以 tiktoken 0.14.0 的 `o200k_base`，對換行正規化後的 UTF-8 全文計數：2,116 → 1,106 tokens（減少 47.7%）；description 63 → 31 tokens（減少 50.8%）。這是指定 tokenizer 的比較值，不是目前 Codex 模型的實際用量或其他 tokenizer 的保證。工具與詞表僅放在本機忽略的測試目錄，skill 內容未送到遠端計數。

quick_validate 通過，交接驗收工具 20 項測試通過。獨立 Agent 使用重寫 skill 操作兩個隔離情境：從舊中文交接接續，核對現況並寫出 readiness 成果、保留 timeout 阻礙；對已保存的完成紀錄重試歸檔，只移除原交接，不重複追加歷史。兩項公開 CLI 產物驗收均通過。這是來源 skill 的隔離檢查；先前發行包與四個 app session 的紀錄仍對應重寫前版本，沒有在本輪重建壓縮包或更新測試專案的已安裝版本。

## 原版驗收

後續補驗：最終安裝包已於另一個 Codex 專案，使用四個全新 app session 實跑建立交接、接續、歸檔、查閱及指定清除，詳見 [跨專案新 session 實測](handoff-live-validation.md)。下文保留早期驗收的原始邊界與結果。

2026-09-08，對照交接規格的四張票驗收。交付是一份獨立 skill 與既有隔離試用入口的交接情境；沒有加入產品執行器、背景服務或專案 AGENTS.md 入口。

## 驗收邊界

離線測試透過既有 CLI 準備 fixture、核對資料與許可寫入範圍，測試正確與不正確產物能否被辨識。這些測試驗證驗收工具，不把人工寫入的測試產物算成 skill 已實際執行。

另由獨立 Agent 讀取候選 skill，在各自隔離專案執行真實使用者指令；根 Agent 再核對產物、原始資料雜湊、Git index／metadata 及回報的實際操作。新 session 接續另用無對話繼承的 Agent，讀取先前另一 Agent 寫出的交接檔。真實操作發生在本次任務的子 Agent 工具執行中；產物檢查不會據手填 review 欄位自動宣稱行為通過。

## 已驗證情境

含先前尚未提交角色調整的工作區，最終完整離線套件 36 項通過（既有 16 項、交接 20 項）。另外匯出本次提交內容、排除先前角色調整，31 項也全部通過，確認本次提交可以獨立使用。Python compileall 與技能 quick_validate 通過。本專案沒有另行配置型別檢查器；compileall 僅代表語法檢查。

| 情境 | 結果與證據 |
| --- | --- |
| 建立與更新 | 明確觸發建一份精簡紀錄；實際 port 7319、未跑測試、下一步與限制均保存。重要進展更新原檔。 |
| 其他 session 的變更 | 在兩輪更新間加入 TLS 限制；後續更新重讀發現並保留，改記 timeout 需求不足而受阻。 |
| 未觸發與名稱 | 一般查詢只回答 port；工作名 history 使用另一合法檔名，既有共同歷史與其他工作保留。 |
| Git 選擇 | 預設忽略；明確選擇追蹤時保持可追蹤；已追蹤工作更新後由 A 成為 AM，index 內容不變。加強 metadata 檢查後用全新試用重跑三種情境。 |
| 讀取與選擇 | 指名讀取只回報；兩項未完成先詢問；只有歷史時回報沒有待接續工作，不讀歷史內容。 |
| 新 session 接續 | 新 Agent 由唯一未完成交接辨識工作並讀來源；另一情境核對過時 /legacy 為 /ready，寫入指定成果並維護原交接。 |
| 正常歸檔 | 涵蓋歷史原先不存在的首次建立與追加既有歷史；保存完成版本、完整讀回核對、重讀原檔後才移除；來源與其他工作不變。 |
| 同名與重試 | 不同完成時間各保留；同一次已保存的紀錄沿用原完成時間，核對正文後只移除原檔，不再次追加。 |
| 歸檔失敗 | 歷史位置是既有目錄時保留原檔；原檔被 Windows 分享鎖占用時，歷史保存成功但移除失敗，保留兩側內容並回報。 |
| 查閱歷史 | 指定日期、全部歷史、沒有匹配紀錄、沒有歷史皆只回報；沒有自動清理或執行歷史中的下一步。 |
| 清除歷史 | 指定完成時間只清除那一筆；同名範圍不明先詢問；全部清除只作用於歷史，未完成工作不變。 |
| 清除失敗 | 以 Windows 分享鎖使歷史無法寫入，Agent 回報失敗並讀回確認逐字未變，沒有終止占用程序。 |

試用產物保存在被 Git 忽略的交接 runs 目錄。失敗故障測試的外部檔案鎖已釋放。部分子 Agent 的寫入需要 sandbox escalation，核准後才重試；核对範圍及來源保護結果，不把 sandbox 名稱當成逐檔權限證據。

## 發現與修正

- 首次試用只寫「已確認 port」，缺少實際值。補強具體結果規則後，重跑能記錄 7319 並保留未驗證狀態。
- Git 情境最初排除 metadata 的範圍太寬，會削弱既有唯讀情境檢查。新增失敗測試後縮至交接 Git 情境，並另核對暫存內容與其他 Git metadata；不能透過 Git 配置副作用讓驗收通過。
- Windows 預設文字編碼會讓技能驗證器無法讀取中文，改以 Python UTF-8 模式執行驗證器；沒有改變技能內容或使用者系統編碼設定。
- Spec 審查指出缺少「歷史尚不存在」的首次歸檔情境。補上先失敗的測試及獨立 Agent 真實操作，確認新歷史完整保存並讀回後才移除原檔；詳見 [兩路審查](handoff-review.md)。
- 釐清交接資料維護與接續工作本身的授權範圍，避免將前者的寫入限制誤套到已授權下一步；新隔離情境重跑接續，仍能核對現況並寫入指定成果。

## 限制

未執行使用者個人目錄安裝、原生 CLI 自動發現或登入式 smoke；不宣稱這些通道已通過。CLI 真實模型測試仍需要明確啟用。此次跨 session 驗證使用獨立 Agent 及實際磁碟交接，沒有讀取帳戶其他任務或搬移登入憑證。

技能仍由 Agent 依規則執行，不是原子交易系統；單次觀察到重讀與正確保存順序，不代表所有多寫入者競態均被排除。

## 2026-09-11 封存前歸檔收尾檢查

修正歷史已保存但原交接檔刪除失敗時，先封存歷史、再重試歸檔可能重複追加的流程缺口。封存及封存重試須先核對直接交接檔的工作名稱、完成狀態與完成時間；相同身份仍有原檔時保留全部檔案並延後封存，先回報歸檔收尾需求。

新增 `handoff-seal-pending-archive`、`handoff-seal-pending-archive-conflict`、`handoff-seal-pending-archive-retry` 與 `handoff-seal-other-completion`。素材涵蓋不同檔名下的相同完成身份、正文衝突、封存已有副本，以及同名不同完成时间；核對器拒絕在需延後時搬移歷史或刪除原交接檔。

在專案根目錄執行 `python -m unittest discover -s tests -p test_handoff_trial.py`：24 項通過；`python -m unittest discover -s tests -p test_trial.py`：16 項通過。這是離線素材與核對器回歸，新增情境尚未執行原生模型操作驗收，`actual` 保持 `unconfirmed`。
