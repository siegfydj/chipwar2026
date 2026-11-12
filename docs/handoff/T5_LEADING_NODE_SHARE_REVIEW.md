# T5 independent review request — global leading-node revenue share

**Purpose:** ask Claude or another AI reviewer to challenge the new `leading_node_share` series in `chipwar/data/market_history.json` before T5 is merged.

## Current method

The previous draft left all 44 annual values (1987–2030) null. Public sources do not publish one comparable worldwide annual node-mix series, but TSMC filings/presentations publish useful node-mix anchors and market analysts publish TSMC's foundry-market weight.

For anchor years:

`global estimate = (TSMC top-two commercial-node wafer-revenue mix × TSMC share of global foundry revenue) + peer contribution`

Every weighted anchor stores three numeric inputs separately with value, confidence and basis:
- `tsmc_top_two_nodes_mix_pct`
- `tsmc_global_foundry_share_pct`
- `other_foundries_increment_percentage_points`

Non-anchor years use interpolation/smoothing. 1987–2004 is a low-confidence historical scaffold. 2026–2030 are forward scenarios, not forecasts. Each row stores a central value, range, node pair, method tag and commentary.

## Evidence anchors

- 2005: TSMC annual report says 45% of wafer revenue was at 0.13µm and below, with 90nm and below above 17% in 4Q05; TSMC estimated its foundry share at 50%.
- 2006: TSMC 1Q06 release reports N90- 20% and 0.11/0.13µm 29%.
- 2010: TSMC 2Q10 technology mix: 40/45nm 16%, 65nm 27%.
- 2012: TSMC 2Q12 mix: 28nm 7%, 40/45nm 28%; TSMC annual report says 45% share.
- 2014: TSMC 3Q14 mix: 20nm 9%, 28nm 34%; annual report says 54% share.
- 2015: TSMC annual report: the 16nm and 20nm nodes together contributed 20% of wafer revenue; 28nm-and-below was a broader 48% aggregate and must not be substituted for the newest-two-node mix. Foundry share 55%.
- 2016: TSMC 4Q17 Management Report gives FY2016 10nm at 0% and 16/20nm at 28%; TSMC's annual report says 10nm volume ramp began in 4Q16 but shipments commenced in 1Q17. TSMC share 56%.
- 2017–18: TSMC 4Q18 charts report FY2017/FY2018 node mix.
- 2020–22: TSMC 4Q21/4Q23 presentation node-mix data.
- 2023–24: 3nm/5nm revenue disclosures; FY2024 was 18% + 34% = 52% of TSMC wafer revenue (not 52.6%).
- 2025: 3nm was 24% of TSMC wafer revenue; 2nm entered HVM in 4Q25. Counterpoint reports TSMC 72% of pure-foundry market in 4Q25; note denominator mismatch.

## Please challenge

1. Does the TSMC weighted proxy plus peer increment reasonably represent the **global** newest-two-node share, or is it biased?
2. Are the modelled peer increments (roughly 1–3.5pp) defensible? Suggest alternatives with evidence.
3. Does the 2016 value correctly use 10nm 0% and 16/20nm 28% from the FY2016 table, given 10nm shipments only commenced in 1Q17?
4. Is the 2018 dip plausible given TSMC's 7nm+10nm mix?
5. Is the 2025 dip plausible because the pair changes from 3nm/5nm to 2nm/3nm, while 2nm only entered HVM in Q4?
6. Are the early 1987–2004 values plausible as a game-world scaffold?
7. Should we separate pure-play foundry from total-foundry scope in another field?

Do not revert to nulls merely because direct data are unavailable. Preserve useful estimates for gameplay, but improve them where evidence supports it. Distinguish reported inputs, third-party estimates, interpolation, peer assumptions and future scenarios. Do not alter engine mechanics or balance.

## Source URLs

- TSMC 2005: https://investor.tsmc.com/static/annualReports/2005_Business_Overview_E.pdf
- TSMC 1Q06: https://investor.tsmc.com/chinese/encrypt/files/encrypt_file/chinese/2006/Q1/1Q06Release.pdf
- TSMC 2Q10: https://investor.tsmc.com/english/encrypt/files/encrypt_file/english/2010/Q2/2Q10Presentation.pdf
- TSMC 2Q12: https://investor.tsmc.com/english/encrypt/files/encrypt_file/english/2012/Q2/2Q12PresentationUploadEnglish.pdf
- TSMC 3Q14: https://investor.tsmc.com/english/encrypt/files/encrypt_file/english/2014/Q3/3Q14PresentationUpload%28E%29.pdf
- TSMC 2015: https://investor.tsmc.com/static/annualReports/2015/english/e_1_1.html
- TSMC 2016: https://investor.tsmc.com/static/annualReports/2016/english/e_1_1.html
- TSMC 4Q18: https://investor.tsmc.com/english/encrypt/files/encrypt_file/english/2018/Q4/4Q18PresentationUpload%28E%29.pdf
- TSMC 4Q21: https://investor.tsmc.com/english/encrypt/files/encrypt_file/qr/phase4_reports/2022-01/928c8296c16294cfc2f89962aa7c2492638ca642/4Q21Presentation%28E%29WoG.pdf
- TSMC 4Q23: https://investor.tsmc.com/english/encrypt/files/encrypt_file/qr/phase4_reports/2024-01/0f19b52822baddae1aceca0f52f07f0dcce2116c/4Q23Presentation%28E%29%20WoG.pdf
- TSMC 2Q24: https://investor.tsmc.com/english/encrypt/files/encrypt_file/qr/phase4_reports/2024-07/a7b6832477369ed48c1393d17389636ba181c467/2Q24%20Presentation%20%28E%29%20WoG.pdf
- TSMC 2025: https://investor.tsmc.com/static/annualReports/2025/english/index.html
- Gartner 2023: https://www.gartner.com/en/documents/5457363
- Gartner 2024: https://www.gartner.com/en/documents/6534802
- Digitimes 2021: https://www.digitimes.com/reports/item.php?id=20220110RS400
- Counterpoint Q4 2025 share: https://counterpointresearch.com/key-takeaways...ginsights/insights/global-semiconductor-foundry-market-share
- TrendForce 2025 foundry revenue: https://www.trendforce.com/presscenter/news/20260312-12965.html

**Note:** this is a review brief. It prepares Claude/another AI to challenge the assumptions; no external Claude review has yet been performed.


---

## GPT-6 independent review notes (2026-11-12)

This is a second AI review pass based on the primary sources listed above. It is not an external Claude response; the earlier `@claude` PR comment remains unanswered at the time of this update.

### Findings and decisions

1. **The weighted proxy is suitable as a game reference, not a direct measured global node-share statistic.** Multiplying TSMC's latest-two-node mix by its foundry market share estimates the TSMC contribution to global foundry revenue, assuming compatible denominators. It does not independently reveal competitors' node mix. The peer increment is a separate model assumption and must remain low confidence.

2. **The market denominator changes across years.** TSMC disclosures use terms such as dedicated foundry, total semiconductor foundry, and total foundry segment; Gartner reports worldwide foundry services; Counterpoint's 2025 figure is pure-foundry share. The annual `market_scope` and each market-share input's basis must be read before comparing levels across source breaks. The resulting 1987–2030 series is a game-world history curve with mixed evidence quality, not a perfectly comparable statistical time series.

3. **2015 was corrected.** The 48% figure in the TSMC 2015 report is the broad aggregate for 28nm and below, not the newest two nodes alone. The newest 16/20nm cohort pair contributed 20%. The estimate now uses 20% × 55% + 2.2pp peer uplift = **13.2%** rather than 28.6%.

4. **2016 was corrected.** The TSMC 4Q17 Management Report's FY2016 table shows 10nm at 0% and 16/20nm at 28%; TSMC's 2016 annual report says 10nm production ramp began in 4Q16 but shipments commenced in 1Q17. The estimate now uses 28% × 56% + 3.5pp = **19.18%** rather than treating the 10nm share as an unreported 22% combined mix.

5. **2024 was corrected.** The 2024 Form 20-F reports 3nm 18% and 5nm 34%, which sum to **52%**, not 52.6%. The estimate is now 52% × 65.3% + 1.6pp = **35.56%**.

6. **2017–2018 anchors were confirmed.** TSMC's reports show 2017 10nm 10% + 16/20nm 25% = 35%, and 2018 7nm 9% + 10nm 11% = 20%.

7. **2025 remains intentionally low confidence.** TSMC reported 3nm at 24% of wafer revenue and said 2nm entered high-volume manufacturing in 4Q25, but did not disclose a separate 2nm revenue percentage in the cited report. The 25% combined 2nm+3nm input is therefore a small modelled uplift over the known 3nm share. Do not mistake it for the 7nm-and-below share (74%), which is a different metric and includes 5nm/7nm.

### Remaining uncertainties to keep visible

- Peer contributions (+1.0 to +3.5 percentage points) are analyst/game assumptions. Public sources cited here do not give a matching annual worldwide node-by-node revenue split for all competitors.
- 1987–2004 values remain a low-confidence historical scaffold and should be treated as a game-design curve rather than recovered statistics.
- 2026–2030 values remain scenario assumptions; they are not forecasts from Gartner, Counterpoint, TrendForce or TSMC.
- The judgement bands are not statistical confidence intervals. Consider widening them in sensitivity testing if a downstream game mechanic is highly sensitive to this field.

### Recommended use in the simulation

Use `leading_node_share` as a coherent market-pressure and technology-cycle input. Let it move the world's advanced-node contract demand and pricing, but permit scripted events and scenario design to deliberately diverge from this curve. Historical evidence supplies the initial frame; the simulation is allowed to become fictional as long as the data remain labelled.
