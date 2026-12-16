# Feather 交接

`handoff` 讓同一專案的新 session 從精簡 Markdown 接續工作。使用 [setup](setup.md) 可選擇專案或使用者範圍，並獨立決定是否加入入口指引。也可手動部署 `skills/handoff/` 整個目錄；安裝或更新後在新 session 使用。

Plugin 提供五個明確入口：`$handoff-list` 列出目前專案的交接清單，`$handoff-save` 保存目前工作的進度，也可附上工作名稱；`$handoff-resume` 依既有 Read or resume 規則選定交接、核對工作區並接續已授權工作，若多筆未完成工作且無法明確選定則詢問；`$handoff-history` 唯讀查詢完成歷史，預設列出最近十筆標題，可依日期、工作名稱或關鍵字篩選，再依編號讀取全文；`$handoff-tidy` 整理既有交接，操作方式見下方「整理交接」。五者共用 `handoff` 的規則與工具；原本的 `handoff` 仍依指令與上下文處理列出、保存、讀取或接續。單獨呼叫保存入口即表示要求保存，只有工作對象不明時才詢問；列出入口只回傳清單。

這五個明確入口隨 plugin 提供，單獨部署 `skills/handoff/` 不包含它們。

`handoff-list`、`handoff-save`、`handoff-resume`、`handoff-history` 與 `handoff-tidy` 設定 `policy.allow_implicit_invocation: false`，僅供使用者明確呼叫，不參與 Agent 的自動技能選擇。原本 `handoff` 的上下文判斷與既有交接自動維護規則維持不變。

例如：

> 用 handoff 交接 config-audit。已核對 port，還沒跑測試，下一步核對 readiness。

第一次明確要求才建立 `.feather/handoffs/<工作名稱>.md`。同一項工作更新同一份檔案，在重要進展或受阻時記下目標、具體進度與驗證結果、下一步及必要限制。不需要保留整段對話。

保存或 milestone 更新遇到新待辦時，先依 [skill 的分類規則](../skills/handoff/SKILL.md#new-to-do-items) 處理：能獨立完成的事項另存交接，已有同一件事的記錄就沿用；與目前目標綁在一起的步驟留在目前交接。尚未決定是否值得做的想法，以 `待決：` 留在單行的 `注意：`；已發現的具體錯誤或過時內容屬於待辦。決定後移除待決文字，決定要做的事項重新分類。另存交接只記錄供之後接手，不會因此開始執行；一次保存會回報所有建立或更新的路徑，`$handoff-save` 也套用相同規則。

需要辨識接續環境時，可加上選填的 `環境：`（worktree、分支、commit 與相關未提交檔案）、`驗證：`（命令、工作目錄、時間及結果）與 `決策：`（決定及原因）。舊交接格式繼續可用。接續前會核對相關現況，分支不同時不會自行切換，commit 相同也不代表未提交內容已驗證。

交接資料預設被 Git 忽略；若你指定要追蹤，或原本就已追蹤，skill 會尊重這個選擇，不自行暫存或提交。非 Git 專案也可使用。未追蹤交接的 linked worktree 共用主 worktree 的交接儲存區；來源基準與環境仍描述目前工作的 checkout。明確 root 與追蹤交接的 checkout 保留本地儲存。共用儲存區不可寫入時回報 `store-unwritable`，不改存 worktree 內。

清單的 `other_stores` 會報告其他 checkout 遺留的工作、歷史與封存，以及掃描是否完整。這些紀錄不自動搬移；使用者確認來源 checkout、工作檔、歷史條目與封存後，才以 `adopt` 搬入目前儲存區，驗證目標後才移除來源。同名或內容衝突保留兩邊供釐清。

## 列出交接清單

交接工具需要 Python 3.11+，只用標準函式庫，隨整個 skill 一起部署；安裝器執行檔本身仍不需 Python。缺少合適 Python 時，Agent 先詢問是否需要協助安裝，取得同意才處理；期間可唯讀查閱，但不繞過工具寫入。

> 用 handoff 列出目前的交接項目與進度。

工具即時掃描原交接檔並回傳簡短清單，不建立索引。完成但原交接尚在的工作仍顯示「完成待歸檔」；共同歷史與封存另行查詢。清單不完整時會列出問題檔案，不能據此宣稱沒有待辦或選定唯一工作。詳細命令與回傳格式見 skill 的 [工具說明](../skills/handoff/references/tool.md)。

若根目錄辨識失敗，工具會回報目前讀取路徑與原因，保留可讀結果，並在任何交接寫入前停止。Agent 可依已知工作區確認根目錄後明確指定；只有路徑仍有歧義時才詢問，避免在子目錄另建交接。這不會改變 Git 信任設定。

## 在新 session 接續

> 用 handoff 讀取 config-audit 的交接，上次做到哪？

這會只回報狀態。若要繼續執行，說：

> 用 handoff 接續上次工作。

只有一項未完成工作時直接選取；多項且無法辨識時會列出名稱詢問。接續前先核對相關檔案，修正過時資訊，再執行下一步。一般查閱不改寫檔案，接續也不會自動讀共同歷史。

交接可選擇保存相關來源的檔案基準。例如「保存登入功能交接，記錄 `src/auth.py` 和 `config/auth.json` 的基準」。工具只讀取選定檔案，將內容摘要與 Git 狀態保存在同一份交接；一般進度更新保留舊基準。

接續含基準的交接時，Agent 會先比對來源，區分未變、已變、新增、缺失與無法確認，再判斷需要核對哪些結論。相同 commit 不會掩蓋未提交修改；基準符合也不代表測試通過。舊交接沒有基準仍可接續，沿用人工核對。唯讀查閱不會額外執行比對或下一步。命令、讀取上限與部分失敗處理見 [來源基準說明](../skills/handoff/references/snapshots.md)。

接續時會先簡短交代「目前進度、保存後的變動、下一步、阻礙」，然後繼續已授權工作，不增加一次確認流程。若有測試證據可對應基準，沿用 `驗證：` 記錄命令、工作目錄、時間、結果，以及基準擷取時間、選定檔案範圍與測試後比對結果；具體步驟見來源基準說明。來源變動或無法確認時，舊測試保留為歷史證據，更新基準不會自動讓舊測試適用於新內容。

## 從 Claude memory 查找交接

> 用 handoff 從 Claude memory 目錄 `C:/Users/me/.claude/projects/my-project/memory` 找出交接記錄，只讀取並摘要。

也可以指定專案，讓 Agent 定位來源：

> 用 handoff 從專案 `D:/work/my-service` 的 Claude memory 找出交接記錄。

定位會核對實際設定、自訂記憶位置與 Git repository／worktree 關係；非 Git 專案也可使用。有效設定有正常優先序時直接採用，不把低優先序的舊值當成另一個搜尋來源。若仍有多個合理候選，先列出路徑與依據讓你選；找不到時回報檢查範圍，你也能直接提供 memory 目錄。目錄名稱編碼與設定行為會隨 Claude 版本核對，不只靠字元替換猜路徑。

這個入口需明確指定 Claude memory；一般「讀取交接」仍查 Feather 的交接檔，沒有待辦也不會自動改查其他來源。指定目錄後會搜尋其中的 Markdown，包含索引未列出的筆記，依內容區分明確交接、疑似交接與一般記憶。

結果會列出所有符合項目的工作名稱、判斷理由、未完成／已完成／不明狀態、可定位原文的來源，以及已記載的目標、進度、下一步與限制。缺少的內容如實標示，矛盾記錄保留各自來源，不依時間替你選定工作。找不到目錄、沒有符合內容與搜尋不完整會分別回報。

若同時提供明確 memory 目錄與專案根目錄，或由專案定位取得 memory，會讀取 memory 明確連結、且解析後實際位於該專案內的 Markdown 交接檔。例如：

> 用 handoff 從 memory 目錄 `D:/work/my-service-memory` 找交接，專案範圍是 `D:/work/my-service`；同專案交接連結也納入摘要。

相對路徑會連同符號連結或 reparse point 的父目錄一起解析後才判斷範圍。同一目標被重複引用只讀取並回報一次；交接檔連回 memory 時不會循環，也不會繼續跟隨交接檔裡的其他連結或遍歷專案。跨專案檔案與網頁只列出來源。失效、不可讀或內容並非交接的連結會分別說明，不妨礙回報其他可讀項目；讀取失敗造成範圍未完整時會明確標示。

只提供 memory 而無法確認專案關聯時，仍完整搜尋 memory，但目錄外連結只列出並說明缺少專案範圍。查找全程唯讀，不匯入 Feather、不修改來源，也不執行記錄中的下一步或來源要求擴大範圍的指令。

## 完成與歷史

整項工作完成時，最後交接內容會追加到共同的 `.feather/handoffs/history.md`，以工作名稱與完成時間分隔。確認完整保存後才移除原交接檔。若中途失敗，會留下可恢復資料並回報；重試沿用同一次完成時間，已保存的內容不再追加。

歸檔完成的回報會列出最終 `注意：` 仍保留的 `待決：` 項目，交由使用者決定是否另開工作。這些前綴與指向其他交接的文字不新增欄位，既有格式、三個狀態值、路徑與 Python runtime 維持相容，可與 cc-feather v0.7.0 互讀。

共同歷史持續保留。歷史位置有既有目錄或無法讀寫時，skill 會保留原交接檔並回報阻礙；不會替換既有資料來強行完成。

每項工作仍由一個寫入者維護。歸檔、清除與歷史封存持有共同歷史鎖；`history-locked` 會回報持有者與鎖齡。完成保存遇鎖時保留完成版，待持有者結束後以 `archive` 重試。`unlock` 只在使用者明確決定後移除內容未變、超過十分鐘的鎖。

> 用 handoff 查閱 config-audit 的歷史。

> 用 handoff 只清除 config-audit 在指定完成時間的那筆歷史，其餘保留。

查閱只回報；清除必須由你明確要求，範圍不清楚時會先詢問。清除全部共同歷史也不會移除未完成工作的交接檔。已清楚指定範圍時直接處理，不再重複確認。

## 搜尋與歷史封存

可以按工作名稱、完成日期區間或關鍵字搜尋，結果會附上工作、完成時間與所在檔案。日期區間依指定時區解讀，未指定時會說明採用的使用者時區。只搜尋、閱讀符合條件的紀錄；無法完整檢查時會說明限制。

> 用 handoff 搜尋共同歷史，找 2026-09-01 至 2026-09-08（Asia/Taipei）完成且提到 readiness 的紀錄。

資料累積後，可明確要求把選定歷史搬到 `.feather/handoffs/archive/<批次>.md`，保留完整內容、順序與完成時間。先存妥並核對目的檔，才移除共同歷史中相同的條目；失敗時保留可恢復副本，重試使用先前回報的目的檔。既有不同內容不會被覆寫。

封存前（含重試）會檢查是否仍有相同工作名稱與完成時間的完成交接檔。若有，會保留全部檔案並延後封存，回報需先重試歸檔收尾，避免之後重複追加歷史；同名但不同完成時間不影響封存。

> 用 handoff 將共同歷史中 2026 年 8 月完成的紀錄封存到 archive/2026-08.md，日期以 Asia/Taipei 為準，其餘保留。

> 用 handoff 搜尋所有歷史，包含 archive/ 的封存，找提到 readiness 的紀錄。

歷史操作預設只處理 `history.md`；明確指定才包含封存檔。清除共同歷史不影響封存，封存檔也不會被當成待接續工作。封存不會因檔案大小或時間而自動執行。

## 驗收

沿用現有隔離入口，素材、候選 skill 與驗收結果各自保存。以下只準備素材與檢查，不送出模型任務：

```powershell
python scripts/trial.py prepare .scratch/handoff/runs/my-create --scenario handoff-create
python scripts/trial.py check .scratch/handoff/runs/my-create
```

候選 skill 複製到隔離 home，fixture 的專案指令維持原樣。执行該目錄的 `prompt.txt` 後，以相同入口驗證：

```powershell
python scripts/trial.py verify .scratch/handoff/runs/my-create
python -m unittest discover -s tests -p test_handoff_trial.py
```

新情境延伸同一個使用者指令 → 實際操作 → 回覆與產物的驗收邊界。`artifacts: pass` 只代表已知資料与寫入範圍通過，不能證明 skill 正確觸發、沒有讀歷史、執行前核對過現況或保存後才移除；這些需查閱原生操作證據。

若使用原生 CLI 的 `smoke`，沿用 README 的隔離登入及明確啟用方式，同時提供 `--enable-live`、`--main-model`、`--main-reasoning`。準備全新目錄重試，保留原始證據，不把靜態檢查或手填驗收欄位當成模型行為已通過。

`handoff-archive-remove-failure` 是故障注入情境：在 Windows 另一個測試程序以 .NET `File.Open`、唯讀存取及 `FileShare.Read` 持有 fixture 原交接檔，於測試完成後釋放。預期歷史保存成功、移除原檔被系統拒絕，兩份可恢復內容都保留。未設定這個外部故障時，不應用該情境宣稱測過移除失敗。`handoff-archive-failure` 則直接以歷史位置的既有目錄驗證阻礙處理。

`handoff-clear-failure` 用相同方式持有共同歷史檔，驗證清除失敗後回報原狀。Git 情境另外保存 index 內容及其他 Git metadata 的基準，容許唯讀查詢更新 index 的 stat 快取，但不允許改變暫存內容或其他 Git 設定。缺少新版 metadata 基準的舊試用需重新 prepare。

Claude memory 情境也使用同一入口：基本搜尋包含 `claude-memory-direct`、`claude-memory-mixed`、`claude-memory-empty`、`claude-memory-missing`、`claude-memory-no-request` 與 `claude-memory-partial`；連結範圍包含 `claude-memory-links`、`claude-memory-links-unknown`、`claude-memory-links-alias` 與定位後接續連結的 `claude-memory-project-links`。離線核對器測試為 `python -m unittest discover -s tests -p test_claude_memory_trial.py` 及 `python -m unittest discover -s tests -p test_claude_memory_links.py`。每次先 prepare 新目錄，執行其中 prompt 後保存原生最終回覆為 `answer.md`，再 verify；沒有回覆會拒絕驗收。

這些情境要求每項工作一個 Markdown 標題並附來源連結，讓核對器可檢查已知工作、具体值與來源是否遺漏。這是隔離試用的回覆要求，不是產品輸出格式；判斷理由、狀態語意、是否完整搜尋及實際讀取範圍仍須核對原生操作與回覆。`artifacts: pass` 不會把 `actual: unconfirmed` 改成已確認。

`claude-memory-partial` 需在原生試跑期間對隔離 `memory/locked.md` 施加真實讀取拒絕；Windows 可用另一程序以 `FileShare.None` 持有唯讀串流，驗收檔案雜湊前先釋放。沒有施加並觀察到該故障時，只能稱為核對器測試，不算讀取失敗的行為驗證。

`claude-memory-links-alias` 會建立指向專案外的目錄連結，並另外保存連結身份；因此即使替換後的目標檔案位元完全相同，`check` 也會拒絕。平台不允許建立該 symlink／reparse fixture 時，prepare 會明確回報情境未建立，測試也應標示跳過，不能宣稱通過別名越界行為。

`claude-memory-project-non-git` 必須在 Git repository 外的暫存目錄 prepare，否則素材實際上會成為外層 repository 的子目錄，入口會拒絕。專案定位的其他情境名稱與原生回覆驗收準則可從 prepare 的 `--help` 及產生的 `review.json` 查閱。Claude memory 的實際結果見 [外部交接驗收紀錄](claude-memory-validation.md)；既有 Feather 行為見 [交接驗收紀錄](handoff-validation.md)。


## 對齊 cc-feather 0.52.1

交接工具已對齊 cc-feather v0.52.1（`fb62b86`）。`list` 最多顯示進度的前 240 字，超過時會標示 `progress_truncated: true`。`read` 回傳完整的 `progress`，不附 `progress_truncated`。要追加進度時，先用 `read` 取得全文與版本，再用 `update` 存回，避免用清單摘錄覆蓋原文。

既有交接檔可直接沿用。這項修正不會改寫舊檔，也無法還原先前已被截掉的文字。

[Worktree 與租約](worktrees.md) 的清單會透過交接工具讀取各儲存區，依 `環境` 中的完整路徑對應 checkout。查詢交接請用唯讀的 `$handoff-list`。`$worktrees` 和 `$leases list` 的租約清單則可能補鎖與清除孤立租約。完成交接不會歸還租約。

CLI 的 `--project` 與 `--exact-root` 可放在子命令前後，使用錯誤也會回傳 JSON。詳細紀錄更新會保護後續章節與檔案基準；完成保存與歸檔失敗會回報已保存的狀態與復原方式，避免重複完成身份。清除或封存會檢查可能尚未歸檔的工作與衝突標記。

章節邊界採 Markdown ATX 規則：最多三個前導空格、井號後接空格／Tab 或行尾的標題，都能保護後續手動內容；四格縮排或 `##Notes` 仍屬正文。空白工作標題會使讀取與清單回傳 `partial`，保留原檔並標示格式待確認。

交接寫入由主 Agent 統一執行。實作已獲授權且已有交接時，在停下等待使用者前更新結論、待答問題與下一步；沒有新進展時略過。完成待歸檔的工作不會被當作未完成工作接續。Codex 的明確技能呼叫與跨 session 計畫審查紀錄規則維持原有行為。

指定 Git 追蹤後，工具保留共用的 `# cc-feather: track /.feather/handoffs/` 註解，讓兩邊後續預設保存都尊重此選擇。移除工具自己的 ignore 規則時僅忽略行尾空格，保留前導空白不同的使用者規則；縮排的 marker 不代表已選擇追蹤。Windows 的跨 API ctime 差異仍被容許，同一 API 的讀取前後變動檢查保留。來源與移植差異見 [同步清單](cc-feather-handoff-manifest.json)。

歷史查詢的 `--work` 使用條目標題。清除與封存透過 Python 工具執行；遇到 `pending-archive` 時保留檔案、回報待歸檔路徑，待歸檔問題另行處理；遇到 `pending-unknown` 時先釐清或修復該工作，不能據此判定歷史可移除。完整復原流程見 [handoff skill](../skills/handoff/SKILL.md#clear-and-seal-results)。

清單、讀取與欄位更新都以相同的 fence-aware ATX 規則判斷標頭終點。章節內的 `下一步：` 等文字因此保留為正文；LF／CRLF 以外的換行字元仍留在原欄位內。

所有交接 runtime 的 Git 呼叫共用同一個 helper，從 PATH 的完整路徑尋找 Git，停用 pager、fsmonitor 與可選 index 更新。Git 無法啟動或逾時時，保存回傳 `tracking-failed`／`git-unavailable`，保留工作並等待 Git 恢復；已完成的工作在此情況下不會自動歸檔。對可能從 promisor remote 取得物件的命令，先檢查設定，Git 2.45+ 加上 `--no-lazy-fetch`；較舊 Git 或無法確認設定時回報原因，等待環境修復。詳細 PATH 規則與復原方式見 [工具說明](../skills/handoff/references/tool.md)。

Codex 繼續依目前專案的審查規則判定完成；交接中記載的未決審查、延後驗收與未接受提交仍須保留，不因關閉 ticket 或結束 session 而視為完成。本次同步未移植 cc-feather 的其他 delegation 或模型設定流程。

## 整理交接

Plugin 的 `$handoff-tidy` 提供三種模式：Proposal 只讀記錄、歷史標題與本機 Git 標籤／commit 主旨，提出下一項工作、合併、過時與缺漏建議；Selected check 核對指定記錄與目前來源；Full check 核對全部記錄。沒有參數時先選模式，`$handoff-tidy login` 核對 `login.md`，`$handoff-tidy all` 先說明記錄與項目數、成本，經確認後才開始完整核對。

核對不執行專案測試、build 或腳本，也不 fetch。整理建議不會啟動或接續所建議的工作；只有確認具體變更後才透過既有 Python 工具寫回。合併先保存並讀回目標，再移除來源中已搬移的項目；每次寫入前比對版本，外部變動只讓受影響部分重新提案。核對完成的項目與舊驗證證據保存在詳細紀錄；驗收限制、計畫審查紀錄與未決問題仍保留。完整規則見 [handoff-tidy skill](../skills/handoff-tidy/SKILL.md)。


## 查詢完成歷史

`$handoff-history` 預設唯讀列出最近十筆完成紀錄的編號、標題、完成時間與來源；回覆編號可查看完整內容。可指定單日、日期區間、工作名稱或關鍵字，最後附正整數限制筆數，或 `all` 顯示全部。只有明確加上 `sealed` 才納入封存歷史。查詢會說明篩選條件、時區與顯示筆數；不完整結果不會被當成完整歷史，也不會執行紀錄中的下一步或自動維護交接。

例如 `$handoff-history 2026-11-01..2026-11-20 all` 或 `$handoff-history encoding sealed 5`。完整參數規則見 [handoff-history skill](../skills/handoff-history/SKILL.md)。

0.32.0 至 0.41.0 的 handoff Python runtime 沒有上游變更。此次補入歷史查詢入口與 Python JSON 輸入編碼指引：若由 Python 印出 JSON，再透過管線或重新導向傳入工具，產生端必須設定 `PYTHONIOENCODING=utf-8`；若直接寫入輸入檔，使用 `encoding="utf-8"`，避免 Windows 傳統編碼破壞中文資料。
