# 2026-11-22 高管史實補查：劉英達、宣明智、John Martin

## 結論與查證口徑

三人的真實身分、加入公司時間、至少一項主要職銜已找到可核對的公開來源，`historical.verified=true` **只表示下列明確證實的歷史核心**。遊戲角色 `available` 是遊戲可用時間，不保證等同全段真實職務任期。

| ID | 經核實的史實 | 遊戲 available | 仍有保留 |
| --- | --- | --- | --- |
| exec_067 劉英達 | 1980 年起為聯電創始成員，約 1990 年 VP Operations，2001 年副董事長，2002 年退休 | 1987–2002（原 1987–1991） | 1987 只是遊戲起年 |
| exec_068 宣明智 | 1982 年加入聯電；約 1990 年 VP Marketing，1991 年總經理，2000 年董事長，2002 年 CEO，2006 年卸任董事、轉任榮譽副董事長／顧問 | 1987–2006（不變） | 2006 表示董事職務結束，不代表一切顧問關係結束 |
| exec_071 John Martin | 1998/01 VP Technology Development，2000/05 VP & CTO，2004 年仍以 Chartered VP 身分參與技術合作 | 1998–2009（原 1999–2009） | **2009 為遊戲上限，非已查明的離職年**；目前有證據支持 1998–至少 2004，`end_year_verified=false` |

## 一手與同期資料

### exec_067 劉英達
- 1990 Dataquest 產業紀錄列 Alex I.D. Liu 為聯電 VP Operations：
  https://archive.computerhistory.org/resources/access/text/2013/04/102723216-05-01-acc.pdf
- 聯電 2001/06/06 董事會新聞稿列劉英達為副董事長：
  https://www.umc.com/zh-TW/News/press_release/Content/corporate/20010606
- 今周刊 2002/06/06 記錄卸任聯電副董事長退休：
  https://www.businesstoday.com.tw/article/category/183037/post/200206060049/
- 陽明交通大學科技先鋒人物紀錄：1980 年首位聯電員工、2002 年退休：
  https://www.youtube.com/watch?v=hm2BRl9rDck

### exec_068 宣明智
- 1990 Dataquest 產業紀錄列 John Hsuan 為聯電 VP Marketing：
  https://archive.computerhistory.org/resources/access/text/2013/04/102723216-05-01-acc.pdf
- SEC 2003 聯電 Form 20-F 記載 1982 年加入公司：
  https://www.sec.gov/Archives/edgar/data/1033767/000102140803009106/d20f.htm
- 聯電 2000/05/03 宣明智接任董事長：
  https://www.umc.com/zh-TW/News/press_release/Content/corporate/20000503
- 聯電 2002/04/01 宣明智接任 CEO：
  https://www.umc.com/en/News/press_release/Content/corporate/20020401
- 聯電 2006/01/09 退出董事職務並獲榮譽副董事長及資深顧問職銜：
  https://www.umc.com/en/News/press_release/Content/corporate/20060109
- 新竹科學園區發展報告／人物專訪記述 1982 加入、1991 總經理：
  https://www.cw.com.tw/article/5102893

### exec_071 John Martin
- Chartered Semiconductor 2001 SEC Form 20-F：Jan 1998 VP Technology Development，May 2000 VP CTO：
  https://www.sec.gov/Archives/edgar/data/1095270/000095014401003752/u91714e20-f.txt
- 2001/04/02 由 John Martin 以 VP & CTO 身分簽署合作契約：
  https://www.sec.gov/Archives/edgar/data/1095270/000095014401502462/u91747ex10-3.txt
- 2004 年 Chartered 與 IBM 技術合作訪問，仍有其 VP 紀錄：
  https://www.edn.com/chartered-ibm-extend-second-source-deal-to-soi/
- 2004/11 AMD 合作報導提及 VP Strategic Alliances：
  https://www.brecorder.com/news/amp/3099479

## 實作與範圍

- 已更新 `chipwar/data/executives.json` 的三個條目、`web/art/chibi_character_manifest.json` 的年份及驗證狀態，以及兩支相關測試。
- John Martin 的 `years_at_company=[1998,2004]` 是 **已證實的最低任職區間**，不是離職年；使用 `last_documented_year=2004`、`end_year_verified=false`、`verified_scope` 明示。
- **史實／架空模式的邏輯、創辦人不可挖角規則與全部 23 張已核准 Q 版肖像均未改動。** 遊戲最終平衡與舊版存檔須由 CI 驗證。

### 2026-11-22 補充：劉英達 1980 年第一位員工的文字佐證

Claude 審查指出先前只有 YouTube 影像來源。現補充兩份可直接閱讀的文字來源，均明確記載劉英達是聯電創立時的第一位員工：
- 國立陽明交通大學官方校友人物介紹（《培英啟山林 竹科先行者─劉英達》）：https://www.nycu.edu.tw/nycu/ch/app/data/view?id=4249&module=nycu0023&serno=09842ab4-f6f9-4e62-bc7b-39112f2d755f
- 自由財經，2024-02-10，劉英達人物專訪〈晶圓廠4班2輪 聯電1號員工全球首創〉：https://ec.ltn.com.tw/amp/article/paper/1630441

此補充僅加強文字史料出處，不變更遊戲能力、任職年份或美術核准。


### 2026-11-22 擁有者決定：劉英達改稱「創始成員」

「第一位員工」無法由兩份來源之外的獨立文字確認（另有報導指吳宏仁為 1980 年 5 月第三位報到員工）。擁有者決定遊戲內改用較保守的「創始成員」，`bio_zh`／`bio_en` 已更新；上一節的文字佐證保留作為紀錄，不再作為遊戲內宣稱。
