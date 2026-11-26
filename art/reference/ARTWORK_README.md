# FEH APK 10.11.0 — 全 APK 美術資產索引

- 圖像簽名辨識：357 張圖檔（PNG 226、WebP 131）。
- 另有 23 個 `.ssbp` 動畫檔、11 份 `.plist` 圖集描述檔。
- 131 個 WebP 的原始名稱以 `.png` 結尾；原始檔名在 `artwork/` 保留，副檔名校正的 byte-identical 副本在 `normalized_webp/`。
- 圖片依 magic bytes 辨識；`.lz`、`.enc` 等 payload 保持原樣，未解密。
- ZIP 來源有 928 項；926 個非 key/keystore 檔案已匯出。APK 內 12 個重複檔名各自保存在 `_duplicate_zip_entries/`，不互相覆寫。
- 全部 APK 檔案見 `contents/`，完整檔案清單與 hash 見 `apk_manifest.csv`；美術清單見 `artwork_manifest.csv`。
