# 交接檔案工具驗收

## 2026-12-16 同步 cc-feather 0.52.1 的完整進度讀取修正

GitHub `main` 和本機 v0.52.1 標籤均指向 `fb62b86`。本機 HEAD `60fe517` 僅多了上游驗收文件的更新。逐一核對[同步清單](cc-feather-handoff-manifest.json)的 49 個 Git blob，相較 `e55eb0c` 只有 `records.py`、handoff 技能、工具參考文件與 `test_handoff_tool.py` 改變。同步後的 `records.py` 與上游內容一致。

新增的讀取、追加、再讀取測試在修正前失敗，修正後通過。另以 cc-feather CLI 在臨時專案建立 245 字進度，依序用 Codex 和 cc-feather 讀取並各追加 9 字。兩邊清單都只顯示前 240 字並標示截斷，單筆讀取都回傳全文且不含 `progress_truncated`，最後 Codex 讀回完整 263 字。

Windows、Python 3.11.9，沿用下方的 Git 測試環境隔離方式。沙箱內的 junction 替換案例收到 `internal`，在沙箱外用臨時目錄重跑 `python -X utf8 -B -m unittest discover -s tests -p "test_handoff*.py" -v`，該案例通過。共 418 項，409 項通過、9 項略過，無失敗或錯誤。

## 2026-12-12 同步交接測試與 worktree 技能

GitHub `main` 與本機 cc-feather 的 HEAD 均為 `e55eb0c900bdf60401f847e52a812a3ddad46e66`。這個提交在 v0.52.0 之後，包含第五批測試加速。以 Git blob 核對[交接清單](cc-feather-handoff-manifest.json)的 49 個來源和 [worktree 清單](cc-feather-worktrees-manifest.json)的 16 個來源，包含[上游授權](cc-feather-LICENSE.txt)。

相對上次的 `fbde1ae`，上游 handoff 執行程式、技能與參考文件未變。同步九份交接測試的差異，讓共用 fixture、歷史邊界、連結、checkout 和整理合併案例直接呼叫 CLI 入口。Windows 待刪除的鎖與被其他程序開啟的工作檔仍由實際子程序驗證。Codex 另補上交接歷史鎖所需的路徑型別、選用欄位與錯誤處理，保留既有資料格式與相容性調整。

[Worktree 與租約](worktrees.md) 隨 plugin 提供，兩者皆限明確呼叫。保留共同租約目錄、Git 鎖原因、列舉時補鎖與孤立租約清理。取得和接管預設記錄 `codex`，不認領 Claude 的 session 鎖。沒有移植自動取得租約的 setup 規則或 `merge-upstream` 工作流程。

Windows、Python 3.11.9、Git 2.43.0.windows.1。最初的 handoff 測試遇到 Git `missing config value GIT_CONFIG_VALUE_0`，與前次 Windows 還原空環境值的問題相同。下列 handoff、leases 和 plugin setup 結果沿用前次的程序隔離方式，僅移除測試程序繼承的 `GIT_CONFIG_COUNT`、`GIT_CONFIG_KEY_n` 和 `GIT_CONFIG_VALUE_n`，未修改 Git 設定檔。測試使用臨時儲存庫和隔離設定目錄。

| unittest discovery 範圍 | 通過 | 略過 | 失敗或錯誤 |
| --- | ---: | ---: | ---: |
| `test_handoff*.py` | 408 | 9 | 0 |
| `test_leases*.py` | 129 | 0 | 0 |
| `test_plugin_setup.py` | 28 | 0 | 0 |
| `test_speedup_record.py` | 39 | 0 | 0 |
| `test_snapshot_deployment.py` | 2 | 0 | 0 |

提交後審查修正完成，再次執行以上五組測試，共 606 項通過。略過的 9 項為 6 項 POSIX 專用案例、1 項本機未產生的 8.3 短檔名與 2 項缺少符號連結權限的案例。

另用兩邊的公開 CLI 操作同一組臨時 worktree。Codex 讀取 cc-feather 建立的交接，核對版本和 checkout 對應，補回遺失的 Git 鎖，拒絕第二次取得，再依原版本接管。cc-feather 能辨識新鎖與新持有者，使用舊 ID 歸還得到 `changed-hands`。新持有者歸還後，原有檔案變更仍在。嚴格唯讀情境另用 Git 查詢，核對臨時專案的 35 個檔案內容均未改動。

獨立 analyst 以該次操作的 JSON 進行情境試用，確認 `held` 時停止、唯讀要求下跳過租約工具。依回饋補明單次取得會保留租約。這次試用沒有在已安裝的 plugin 啟動新 session。兩個技能的 `quick_validate`、明確呼叫設定、相對連結、`git diff --check` 及 handoff 與 leases 共 22 個 Python 檔案的 `mypy --check-untyped-defs` 都通過。

### 提交後審查

以 `efebd8b` 重現同一秒續租後舊版本仍能接管、異常租約被補鎖或刪除、空白 checkout 誤選目前目錄、停放檢查逾時中斷歸還，以及操作失敗時漏報殘留短期鎖。增加六項回歸測試，涵蓋這五種情況與清單內的補鎖、清理結果。續租和歸還共用持有者檢查，取得短期鎖後仍會重新讀取租約。交接測試共用 JSON 輸入、輸出與結束碼檢查。

修正後再用兩邊的公開 CLI 驗證。Codex 續租後，cc-feather 能讀取含微秒的活動時間，以舊版本接管得到 `changed`，以新版本接管成功。Codex 拒絕原持有者歸還，能讀取 cc-feather 續租後的版本。最後由新持有者歸還，確認 Git 鎖已移除。

## 2026-11-26：cc-feather v0.48.0 同步與測試技能

來源固定為遠端 main 的 `fbde1ae3871980f578952680f3201be6b43fa1e4`（0.48.0），前次基準為 `005ec3c3979c34d7cb9220930dc77d186e6715dc`（0.42.1）。使用隔離副本抓取並核對遠端 HEAD；原本 sibling cc-feather checkout 保持不變。[Handoff 清單](cc-feather-handoff-manifest.json) 記錄 49 個來源檔，[測試技能清單](cc-feather-testing-manifest.json) 記錄 12 個來源檔，雜湊皆由固定 commit 的 Git blob 計算。

這段期間 handoff runtime、references 與技能規則沒有上游變更。同步的是 13 個 handoff 測試檔：補上 subprocess timeout、每模組建立一次 Git worktree 模板並複製至獨立 fixture、重播已準備的儲存區資料，以及適合的案例改由同程序 CLI entry point 執行。標頭邊界案例使用 explicit root；CLI／環境與 Windows 檔案 handle 邊界仍啟動真實程序。保留全部原有測試方法、資料規模及 assertions，另加入模板副本的 worktree 身份測試。修正 roots／mutations 兩個模組遺留的 discovery import。

加入 plugin 專用 `test-design`、`test-speedup` 與後者的 Python 紀錄工具，保留明確呼叫，適配 Codex 的授權、分派與時區，未移植 Claude 的 Claims、lease、驗收 gate 或資源 Runner。`related-tests` 仍需另行設計 Codex 的設定契約，理由見[測試技能](testing-skills.md)。Standalone 安裝元件不變。

驗證環境：Windows、Python 3.11.9。`FEATHER_LINK_TEST_DIR`、`TEMP`、`TMP` 指向專案外且支援 strict realpath 的本機暫存目錄。完整回歸與 plugin 測試的程序移除宿主注入的 `GIT_CONFIG_COUNT`、`GIT_CONFIG_KEY_n`、`GIT_CONFIG_VALUE_n` 覆寫，不修改任何 Git 設定檔。

- 完整 handoff 回歸：相同 `unittest discover -s tests -p "test_handoff_*.py"` 範圍，417 項，408 項通過、9 項條件略過，無失敗，352.767 秒。略過為 6 項 POSIX 專用案例、1 項不可用的 8.3 短檔名與 2 項符號連結權限案例；不算已驗證。記錄：`.scratch/sync-v048-handoff-full.log`／`.json`；執行器 `.scratch/validate_sync.py` 僅隔離上述環境值並記錄結果。
- Speed-up record：`python -B -m unittest discover -s tests -p "test_speedup_record.py" -v`，39 項全部通過，24.313 秒；涵蓋位置、hash、增量分析、狀態決策、stale version、量測比較、版本來源、show/prune、輸入錯誤與 launcher。記錄：`.scratch/sync-v048-speedup-tests.log`。
- Plugin setup：28 項全部通過，70.569 秒；fixture 含兩個新技能。記錄：`.scratch/sync-v048-plugin-tests.log`。
- 公開 CLI 互通：Codex `record-run` → cc-feather `read`／`decide` → Codex `show`，store version、item key 與 declined 狀態一致。
- 61 個來源雜湊、Python 語法、兩個技能的 `quick_validate`、相對連結與 `git diff --check` 通過。新 Python package 與上游的差異僅為 docstring 與空紀錄提示中的 Codex 呼叫名稱。

前兩輪同步前量測未取得有效的整套通過結果：第一輪另遇到既有 discovery import 問題；兩輪都在跨模組測試後遇到 Git `missing config value GIT_CONFIG_VALUE_0`。已定位為 Windows 的環境替換／還原未保留宿主注入的空值，單獨執行失敗案例可通過；移除僅屬測試程序的覆寫後進行完整回歸。因此不以這兩輪失敗資料宣稱效能改善比例。診斷記錄：`.scratch/sync-environment-diagnostic.log`。

未執行新的模型行為演練、跨平台實測或型別檢查；未更新已安裝 plugin、發布版本、重建獨立執行檔或 commit／push。原有工作區修改保留。

## 2026-11-20：cc-feather v0.42.1 同步

來源固定為 cc-feather `005ec3c3979c34d7cb9220930dc77d186e6715dc`，已用 `git ls-remote origin HEAD` 核對遠端；前次基準為 v0.41.0 的 `350fb979f136253b7f6d1a137da3ea9d689092fc`。48 個來源檔的 SHA-256 與 Codex 調整記錄於 [同步清單](cc-feather-handoff-manifest.json)。

同步 `writing.text_value` 的控制字元拒絕規則：標題與欄位拒絕 C0／DEL；多行 details／replacement 只允許 TAB、LF、CR。保留既有 NUL 與單行換行錯誤行為，其餘控制字元的錯誤會指出欄位、字元碼與位置，且不寫入任何資料。Windows 路徑需保留字面反斜線。舊紀錄中的控制字元仍可讀取，更新其他欄位時保留原內容；修正上游標頭換行測試以直接建立這類舊格式 fixture。

保留 Codex 的 ctime、型別、UTF-8 與測試環境調整。0.42.0 的 per-Plan Review level 屬於 Claude 審查流程，不納入共享 handoff runtime 的同步。

驗證環境：Windows、Python 3.11.9。

- 直接受影響測試：工具 14 項、標頭邊界 11 項，全部通過。
- 完整 handoff 回歸：`python -B -m unittest discover -s tests -p "test_handoff_*.py" -v`，416 項，396 項通過、20 項略過，無失敗，571.369 秒。`FEATHER_LINK_TEST_DIR` 使用專案外、支援嚴格 realpath 的隔離目錄。略過涵蓋 POSIX、8.3 短檔名、管理分享、符號連結權限及此環境無法有效建立拒絕存取權限的案例；這些條件不算已驗證。完整記錄：`.scratch/cc-handoff-sync-v0421-tests.log`。
- Plugin 安裝整合測試：28 項全部通過，86.794 秒。
- 來源雜湊、runtime 語法與 `git diff --check`：通過。
- 額外執行 `mypy --check-untyped-defs`：32 個來源檔中有 4 檔、18 個既有錯誤。從修改前 HEAD 匯出同一範圍重跑，診斷逐字一致；本次沒有新增型別錯誤，也未把既有問題標為通過。

型別比對記錄：`.scratch/cc-handoff-sync-v0421-typing.log`、`.scratch/cc-handoff-sync-v0421-typing-baseline.log`。安裝整合記錄：`.scratch/cc-handoff-sync-v0421-plugin-tests.log`。

## 2026-11-20：cc-feather v0.41.0 同步

來源固定為 cc-feather `350fb979f136253b7f6d1a137da3ea9d689092fc`，已用 `git ls-remote origin HEAD` 核對遠端；前次基準為 v0.32.0 的 `c783a3211f1c4daa412cb265f89cb891b1a20f5f`。來源雜湊與 Codex 調整記錄於 [同步清單](cc-feather-handoff-manifest.json)。

兩個版本間 handoff Python runtime 沒有上游變更；保留 Codex 既有 ctime 一致性檢查與型別調整。新增明確呼叫、唯讀的 `handoff-history` 入口，並同步空清單提示、Python JSON 產生端的 UTF-8 指引與上游文件回歸測試。歷史入口優先採用使用者／客戶端時區，未提供時才依主機 offset 回退。cc-feather 的 leases、merge-upstream 與 Claude 設定／分派流程不屬於此次 handoff 同步範圍。

驗證環境：Windows、Python 3.11.9。

- 初次 handoff 全套：415 項，150 項略過，其餘通過，204.401 秒。主要略過原因是預設 `R:\Temp` 不支援嚴格 realpath；改用支援嚴格路徑解析的專案外隔離目錄重跑。
- 設定 `FEATHER_LINK_TEST_DIR` 至支援嚴格 realpath 的專案外隔離目錄後，handoff 全套重跑：415 項，395 項通過、20 項略過，無失敗，419.925 秒。略過包含 POSIX 專用案例、8.3 短檔名、不可用的管理分享，以及此環境無法建立有效拒絕存取權限的案例；這些平台／權限條件未獲本次實測驗證。
- Plugin 安裝整合測試：28 項全部通過，71.992 秒。
- UTF-8 公開 CLI 測試：2 項通過，涵蓋 cp950／cp1252 環境下中文與 emoji 的產生、完成歸檔與歷史查詢。
- 來源雜湊、Python 語法、handoff skill 相對連結、明確呼叫 policy、十個 plugin skills 數量與 `git diff --check`：通過。

測試記錄：`.scratch/cc-handoff-sync-v041-tests.log`、`.scratch/cc-handoff-sync-v041-tests-verified.log`、`.scratch/cc-handoff-sync-v041-plugin-tests.log`。上述為發布前驗證，未修改已安裝 plugin cache；新入口的模型實際操作演練尚未執行。發布內容見 [v1.9.0](release-1.9.0.md)。

## 2026-10-21：cc-feather v0.30.0 同步

來源固定為 cc-feather `03c9c24be6a9a60fca4037c9ccd3d0e77d0d85bd`，已透過遠端 HEAD 核對；前次基準為 v0.16.0 的 `da4948c53f72e0c198dcdc00dd8e48ef3a43c16d`。38 個上游來源檔的 SHA-256 與移植差異記錄於 [同步清單](cc-feather-handoff-manifest.json)。共享 runtime 保留既有 ctime／讀取前後一致性檢查，另補上 mypy 所需的型別標註與明確空值分支。

| 環境 | 命令／範圍 | 結果 |
| --- | --- | --- |
| Windows，Python 3.11.9 | `python -B -m unittest discover -s tests -p 'test_handoff_*.py'` | 型別修正後重跑 260 項，18 項略過，其餘通過；237.503 秒 |
| 同上 | `python -B -m unittest discover -s tests -p test_plugin_setup.py` | 28 項通過；73.083 秒 |
| 同上 | `python -B -m unittest discover -s tests -p test_snapshot_deployment.py -v` | 型別修正後重跑 2 項通過；5.034 秒 |
| 同上 | `python -B -m unittest discover -s tests -p test_handoff_encoding.py -v` | 1 項通過，含 cp950／cp1252 子案例；0.306 秒 |
| 同上 | 上游來源雜湊、Python AST、skill 相對連結及 `handoff-tidy` 明確呼叫 policy | 通過 |
| 同上 | `git diff --check` | 通過 |
| 同上，mypy 1.18.2 | `python -B -m mypy --check-untyped-defs skills/handoff/scripts scripts/setup_installer` | 30 個來源檔通過；使用專案既有 `.scratch/feather-improvements/dev-deps`，未另裝依賴 |

新增的上游回歸測試涵蓋 Git helper、完整 PATH 解析、promisor／lazy-fetch 防護、Git 無法啟動或逾時的 partial 復原、LF／CRLF／BOM 與 fenced ATX 標頭邊界，以及整理交接時先寫目標、連續更新目標、保留驗收限制與來源歸檔的公開 CLI 流程。既有 Codex ctime 回歸測試保留。原始記錄位於 `.scratch/cc-handoff-sync-v030-tests.log` 及 `.scratch/cc-handoff-sync-v030-plugin-tests.log`。

`handoff-tidy` 已改為 Codex 的 `agents/openai.yaml` 明確呼叫入口，沿用上游提案、核對、確認、版本比對與寫入次序，並保留 Codex 計畫審查記錄。原生 executor 與 analyst 已補完候選 skill 的操作演練：模式選擇、Proposal、Full check 的讀取確認邊界、Selected check、版本衝突後重新提案、確認寫回、部分保存與復原歸檔均通過主 Agent 驗收；來源、無關記錄及 Git metadata 不變。具體 session、產物及 CLI 環境限制見 [原生演練](handoff-live-validation.md#2026-10-21handoff-tidy-候選-skill-原生演練)。沒有更改已安裝的 plugin cache、發布版本或建立 tag。

## 2026-09-11：初版驗收

日期：2026-09-11。規格：[Feather 交接工具](../.scratch/feather-handoff-tool/spec.md)。

## 程式驗收

| 環境 | 命令／範圍 | 結果 |
| --- | --- | --- |
| Windows | `python -B -m unittest discover -s tests -q` | 145 項，通過，2 項略過 |
| Ubuntu / WSL，Python 3.12.3，x86_64 | 新增五個 `tests.test_handoff_*` 測試模組 | 31 項，通過，3 項 Windows 專用分享限制測試略過 |
| Windows | `mypy --check-untyped-defs skills/handoff/scripts scripts/setup_installer` | 25 個來源檔案通過 |

測試由公開 CLI 在隔離目錄實際執行，涵蓋建立、即時清單、舊格式與不完整讀取、人工內容保留、過時版本拒絕、完成後自動歸檔、相同身份重試／正文衝突、歷史篩選、指定清除及封存。完整 payload 經公開建置、安裝、更新、執行與移除；移除後原交接資料保留。Python 缺少、過舊、可用與 Windows launcher 參數以隔離 PATH 程序驗證，不修改使用者環境。

Windows 故障測試以外部程序持有真實檔案，阻止歷史替換或完成原檔刪除，確認可恢復副本及重試不重複追加。封存測試也實際阻止來源替換：目的檔已保存，來源保留；釋放限制後重用相同目的及身份。另驗證完成原檔尚在時首次封存及重試都延後，歸檔收尾後才封存。

檔案產物與這些外部故障能支持相應的保存／移除順序；未逐次攔截所有系統呼叫，不宣稱為所有故障位置的完整事件追蹤。沒有鎖定或未協調跨 session 並行安全保證。

## 實際 Agent 操作

獨立 executor 在 `.scratch/feather-handoff-tool/live-smoke/` 建立隔離 Git 專案，讀取本次 skill，透過工具建立摘要、查閱原檔、核對設定來源、更新、驗證過時版本拒絕、完成後自動歸檔、查詢並封存明確選定身份。保留九份原始 JSON、報告及唯讀前後 SHA-256 記錄。

摘要保留 `port=7319`、`readiness_path=/ready`、`timeout=UNDECIDED`，沒有把設定核對寫成 runtime 測試成功。完成狀態只表示隔離交接演練完成。另一份明確建立的損壞 fixture 讓清單回報 partial；Agent 未據此自動選取唯一工作，未修復或執行 `DO_NOT_EXECUTE`。所有有效受管理交接寫入使用 CLI；fixture 與驗收報告的直接寫入另行限定。

這是本次原生子 Agent 的操作證據，不是離線測試產物推定。dispatch 配置為 executor / gpt-5.6-sol / medium；未提供每回合 backend telemetry，實際執行模型保持未確認。未另外進行真實缺少 Python 時與使用者互動同意／拒絕安裝的演練；此部分只有環境診斷測試及 skill 指引證據。沒有建置或發布新的二進位發行包。

## 兩軸審查

Standards 與 Spec 由獨立 analyst 檢查；主 Agent 整合修正並保留來源。Standards 發現自由文字翻譯指引未排除固定狀態值，以及 `py` 探測未使用文件的 `-3`；已修正並驗證實際 launcher 參數。

Spec 發現標題內分隔文字會阻擋歸檔、標題前內容未標示問題、清除失敗缺少恢復狀態、空封存目錄誤判不存在；四項均先加入會失敗的公開測試再修正。後續重跑受影響的 28 項工具測試與 6 項環境測試通過，型別檢查維持 25 檔通過；全套 145 項數字是修正前完整回歸的紀錄，沒有拿新增測試數量冒充重跑全套。Standards 與 Spec 複查後各為 0 項未解決。

最後另外匯出實際暫存提交內容，在沒有其他未提交修改的副本驗證：28 項工具測試及 6 項安裝環境測試通過。安裝驗收使用 Windows 專案磁碟的隔離目錄；RAM 暫存磁碟不支援既有安裝器的路徑查核，未列為支援平台。

## d516c9d 後續審查修正

修正四項重現問題：詳細紀錄更新誤刪同前綴的獨立區段、CRLF 更新產生重複回車、歸檔重試錯把額外換行視為相同正文，以及 Git 追蹤設定失敗未回報已保存的交接。

管理區段現在以後續 H1/H2 為邊界，重複的精確管理標題要求明確整理；連續兩次 LF/CRLF 更新都保留人工補充。歸檔與封存共用正文比較，只在原正文缺少結尾 LF 且確有後續歷史條目時允許分隔換行。Git 追蹤失敗回傳 partial、交接位置、保存版本、目前可讀版本、觀察到的狀態與恢復指引。

新增六項公開回歸測試。Windows 完整測試 `python -B -m unittest discover -s tests -q`：154 項通過（略過 2）；WSL/Ubuntu 相關 27 項測試通過（略過 3 項 Windows 專用分享限制測試），mypy 25 個來源檔案通過。Standards 與 Spec 對這四項修正複查，各為 0 項未解決。
