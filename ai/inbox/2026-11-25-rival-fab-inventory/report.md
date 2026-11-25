=== 回報 ===
任務: 2026-11-25-rival-fab-inventory
代理: chatgpt-a
回合: 1
狀態: 部分完成
完成項目: 彙整7家公司共50筆具名或依SEC城市/尺寸辨識的候選廠點；整理有來源的轉手事件，標出不能證實的製程、年份與Foundry用途。
未完成或不確定: 多數早期廠房的量產年、停產年與單廠節點資料無可用一手來源；SMIC的SEC摘錄未列正式Fab名稱；三星與Intel的內部/外部代工產能無法逐線區分。
需要審查的地方: 節點只在來源支持時映射到遊戲節點；本報告對缺資料欄位使用null，且把三星/Intel模糊產線標為uncertain。轉手年份為事件完成年份；Fab 3E及Fab 10已停止屬GF，非實際關閉晶圓廠。
來源數: 24
附檔: ai/inbox/2026-11-25-rival-fab-inventory/fabs.json, ai/inbox/2026-11-25-rival-fab-inventory/report.md
=== 回報結束 ===

# 晶圓代工廠史實盤點

## 台積電（tsmc）

納入9筆廠點：Fab 12、14、15、18、16、10、Arizona Fab 21、JASM Fab 1、WaferTech Fab 11。台積電在1987開局即存在，但早期6吋與8吋廠雖確有生產，這次可取得的官方年報沒有逐廠量產年份和節點完整表，故1987–2000逐年資料仍有缺口。Fab 18官方年報列2020年商業生產、最先進量產3nm；Fab 21 Arizona第一期於2024 Q4量產4nm，JASM第一廠於2024年底開始量產。其餘無可核實單廠年份或節點維持null。來源：[TSMC 2024 Form 20-F](https://investor.tsmc.com/sites/ir/sec-filings/2024%2020-F.pdf)、[GIGAFAB Facilities](https://www.cld.tsmc.com/english/dedicatedFoundry/manufacturing/gigafab)、[2024 Annual Report](https://investor.tsmc.com/static/annualReports/2024/english/index.html)。

## 聯電（umc）

納入12筆：官方列出的Fab 8A/8C/8D/8E/8F/8S、和艦Fab 8N、Wavetek 6吋廠，以及Fab 12A/12i/12X/12M。官方來源可確認Fab 12A於2002年量產，Fab 12X於2016 Q4量產；多數8吋廠缺少官方量產年和完整節點表。Fab 12M（日本三重）在2019-10-01隨UMC完成收購成為全資子公司。較早1987–2001期間雖有聯電廠房，但缺逐廠歷史數據，缺口需用虛構點或後續補查。來源：[Fab Information](https://www.umc.com/en/Html/fab_information)、[Overview](https://www.umc.com/en/About/about_overview)、[收購公告](https://www.umc.com/en/News/press_release/Content/investor/20190925)。

## 特許半導體（chartered）

納入4筆新加坡前身廠點（Fab 2/3/5/7），均可證實該新加坡製造據點由Chartered轉入GlobalFoundries，但各Fab開量產和節點年份未查到可逐線核對的一手資料。Chartered在遊戲開局期已存在，2009併入GF後不再是獨立公司；早期各廠量產年和節點未能逐線核實。來源：[GF Singapore manufacturing](https://gf.com/manufacturing/singapore/)、[GF milestones](https://gf.com/wp-content/uploads/2026/05/GlobalFoundries-2017-Corporate-Responsibility-Report.pdf)。

## 三星代工（samsung）

納入7筆：Giheung S1、Austin S2、Hwaseong S3/V1、Giheung 8吋6 Line、Pyeongtaek未公布線號廠群與Taylor規劃址。三星官方表示代工業務2005年開始；S2於2010進入代工技術爬坡，V1於2020年開始量產EUV 7nm及以下製程；細分到遊戲節點時只將來源明確的7nm記錄，較先進端留null。部分廠同時服務三星自有產品，且無法從外部證據拆分對外產能，因此標成uncertain；Taylor屬規劃/建廠，未當作現役可交易廠點。2005年前是遊戲時間軸缺口（不把三星IDM廠視為外部代工）。來源：[Samsung manufacturing sites](https://semiconductor.samsung.com/foundry/manufacturing/manufacturing-sites/)、[Samsung history](https://news.samsungsemiconductor.com/global/about-us/)、[Austin history](https://semiconductor.samsung.com/sas/company/history/)、[V1 mass production](https://news.samsung.com/global/samsung-electronics-begins-mass-production-at-new-euv-manufacturing-line)。

## 格芯（globalfoundries）

納入6筆：Dresden Fab 1、新加坡Fab 7站點、Malta Fab 8、Vermont Fab 9、East Fishkill Fab 10及已轉手的Fab 3E。GF官方handbook載明Fab 1為300mm、55–22nm，Fab 8為300mm、14–12nm，Fab 9為200mm、350–90nm；來源未支持的開廠年留null。GF於2015年取得IBM East Fishkill Fab 10，並於2022-12-31轉讓予ON Semiconductor；Tampines Fab 3E於2019-12-31轉讓予VIS。GF於2009年創立/開始營運，故1987–2008是遊戲開局前身缺口，需使用AMD/Chartered/IBM歷史廠或虛構點。來源：[GF supplier handbook](https://gf.com/wp-content/uploads/2022/08/GlobalFoundries-Supplier-Handbook-1.1.pdf)、[Singapore](https://gf.com/manufacturing/singapore/)、[Fab 10 profile](https://gf.com/wp-content/uploads/2022/04/GF_2020_CSR_Report-1.pdf)、[GF 2022 Form 10-K](https://www.sec.gov/Archives/edgar/data/1709048/000170904823000013/gfs-20221231.htm)、[Fab 3E transfer](https://investors.gf.com/news-releases/news-release-details/vis-acquire-globalfoundries-fab-3e-singapore)。

## 中芯（smic）

納入6筆SEC文件明確列出的城市/尺寸：上海200/300mm、北京兩座300mm（第二座多數持有）、天津200mm、深圳200mm。該SEC摘錄沒有提供對應Fab官方名稱，也沒有這幾座廠的逐廠量產年、節點和停產年份，所以相應欄位都為null；不要將市場傳聞或二手表格補入JSON。SMIC於2000年成立，1987–2000無中芯本身廠點；2001起的早期逐年可用性仍待補查。來源：[SMIC 2015 Form 20-F](https://www.sec.gov/Archives/edgar/data/1267482/000114420416095923/v437675_20f.htm)。

## 英特爾代工（intel_foundry）

納入6筆具名量產/共同代工候選廠：Arizona Fabs 12/22/32、Ireland Fab 34、Israel Fab 28、Arizona Fab 42。Intel與UMC 2024公告明確指定Fabs 12/22/32製造共同開發的12nm平台（對應遊戲10nm）；Fab 34於2023年開始Intel 4高量產。Fab 12、Fab 28等缺少直接量產年份的欄位已留null。其餘Fab的Intel自用製造與外部foundry使用界線未被單廠證據確認，故標uncertain；量產年/節點未經來源核實就留null。Intel Foundry Services於2021年才推出，1987–2020屬遊戲代工業務歷史缺口，若遊戲要模擬外部接單，應以虛構廠/政策事件補位。來源：[Intel 2024 10-K](https://www.intc.com/filings-reports/all-sec-filings/content/0000050863-25-000009/intc-20241228.htm)、[Foundry fact sheet](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2024-06/foundry-fact-sheet.pdf)、[Intel–UMC collaboration](https://www.intel.com/content/www/us/en/newsroom/news/ifs-manufacturing-news-2024.html)、[Fab 34](https://www.intel.com/content/www/us/en/newsroom/news/new-fab-ireland-high-volume-production-intel-4-technology.html)。

## 可作為「出清清單」的真實轉手事件

| 公司/廠 | 年份 | 買方/承接方 | 史實 |
|---|---:|---|---|
| Chartered新加坡製造據點 | 2009 | GlobalFoundries | GF收購並整合Chartered。 |
| GF Fab 3E（新加坡Tampines） | 2019 | VIS | 8吋廠房、設備與MEMS IP轉讓，12月31日完成。 |
| UMC Fab 12M（三重） | 2019 | UMC / USJC | UMC收購Mie Fujitsu剩餘股權，轉為全資子公司。 |
| GF Fab 10（East Fishkill） | 2022 | ON Semiconductor | GF轉讓設施及營運資產，12月31日完成。 |

以上事件來源和所有權鏈均列於JSON的transfers及各fab的ownership。另可把實際關閉年份用作遊戲事件，但本次查得的轉手案例不等同關閉；沒有充分官方關廠佐證的設施不列為已關閉。

## 需要虛構/補史料的年份缺口

| 公司 | 缺口 | 原因 |
|---|---|---|
| 台積電 | 1987–2000早期單廠明細 | 公司當時已存在，但本次來源未逐廠核對早期廠名、量產年、節點。 |
| 聯電 | 1987–2001逐廠時間線 | 現行官方廠址頁沒有多數8吋廠啟用年份。 |
| 特許 | 1987–2008與2009後 | 公司在開局期存在，但逐廠量產資料缺；2009後併入GF，不再獨立。 |
| 三星 | 1987–2004 | Foundry業務2005年開始；更早IDM廠排除。 |
| 格芯 | 1987–2008 | 公司2009年起；遊戲開局早於其成立。 |
| 中芯 | 1987–2000 | 公司2000年成立；早期量產細節另缺。 |
| 英特爾代工 | 1987–2020 | 外部代工業務2021年推出，之前以IDM自用為主。 |

## 查不到或來源限制

- JSON中的null是本次找到的來源不足以確定，不代表現實中沒有該資訊。所有fab逐筆帶來源；node_raw保留來源原寫法，node_range只用遊戲允許的節點名或null。
- 本次收錄的候選廠點數量不是宣稱每家公司從成立日起的完整廠房總表。具體缺口詳列上表與JSON gaps。
- Chartered早期各Fab的起始量產年與節點不確定；已由GF官方歷史報告確認Woodlands Fab 2/3/5與Fab 7屬原Chartered廠群。
- GF Fab 10由GF轉到ON後仍運作；Fab 3E轉到VIS後亦非因此關閉。GF的closed欄只是原擁有者退出該廠，不表示建物/生產線停產。
- Samsung與Intel部分記錄標為foundry_use: uncertain；Taylor規劃廠、Pyeongtaek無線號廠群僅作候選記錄，遊戲實作前應決定是否排除。
