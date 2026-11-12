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
