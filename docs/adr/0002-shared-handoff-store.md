# Linked worktree 共用交接儲存區與歷史鎖

為對齊 cc-feather 0.31.0 起的共同格式與工具行為，未追蹤交接的 linked worktree 改用主 worktree 的交接儲存區，避免刪除 worktree 時一併遺失交接。來源基準仍屬於目前工作的 checkout；明確 root、非 Git 專案及追蹤交接的 checkout 保留本地儲存。

此決策取代 ADR 0001 中「不加入鎖定機制」的歷史寫入決策：共同歷史使用排他鎖，避免兩個 session 的完成紀錄互相覆蓋；個別工作仍需單一寫入者。過期鎖僅在使用者明確決定後清除，舊 checkout 紀錄僅搬入明確選定的內容。共用儲存區無權限時回報錯誤，不建立 worktree 本地替代品；因此工作 session 需要主 worktree 的寫入權限。
