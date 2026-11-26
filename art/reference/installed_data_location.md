# FEH 安裝資料位置（BlueStacks）

- Package: `com.nintendo.zaba`
- 安裝版本：`10.11.0`（由 BlueStacks `dumpsys package` 確認）
- Android app dataDir：`/data/user/0/com.nintendo.zaba`
- FEH 指南所列的下載素材位置：`/data/user/0/com.nintendo.zaba/files/assets/Common/`
- 舊式等價路徑：`/data/data/com.nintendo.zaba/files/assets/Common/`
- 安裝程式 codePath：`/data/app/~~YJxzDdahDCUo_r-mLC1BNQ==/com.nintendo.zaba-nvVyT78zlfw8tNkUtOh8iw==`

`dataDir` 和版本由目前連線的 BlueStacks 裝置回報；本次 shell 無法列出 app-private 資料夾內容，因此上面的 `files/assets/Common/` 是指南提供、相對於已確認 `dataDir` 的位置，尚未逐檔核對。未使用 root、run-as、解密或其他保護繞過方式。若需檢查已下載資料，請透過遊戲／模擬器可用的匯出或共享資料夾功能，提供匯出的 `Common` 資料夾或 ZIP。
