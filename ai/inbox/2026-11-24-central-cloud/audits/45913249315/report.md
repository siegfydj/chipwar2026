# Central night measurements — original engine (V1)

Source SHA: `4061c34d8971b44f4ae8364d308aca2e52eb2797`. Failure = outcome != term. All rates are observed, not parameter recommendations.

## Verified shard coverage

| Mode | Company | Rows |
| --- | --- | --- |
| ablation | startup | 6100 |
| ablation | tsmc | 6700 |
| ablation | umc | 6000 |
| baseline | chartered | 1600 |
| baseline | globalfoundries | 1600 |
| baseline | intel_foundry | 1600 |
| baseline | samsung | 1600 |
| baseline | smic | 1600 |
| baseline | startup | 1600 |
| baseline | tsmc | 1600 |
| baseline | umc | 1600 |
| rd | chartered | 1120 |
| rd | globalfoundries | 1120 |
| rd | intel_foundry | 1120 |
| rd | samsung | 1120 |
| rd | smic | 1120 |
| rd | startup | 1120 |
| rd | umc | 1120 |

| Company | Source-derived variants | Expected ablation rows |
| --- | --- | --- |
| tsmc | 67 | 6700 |
| umc | 60 | 6000 |
| startup | 61 | 6100 |

Historical manifests recovered from independently hash-checked raw CSVs; originals unchanged.

## Baseline matrix

Wilson 95% CI uses z=1.959963984540054; n=200 per cell. Failure-year quartiles use inclusive interpolation. Repro checks compare 10 rows per company, all fields.

### tsmc

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 17 | 8.50% | 5.37–13.19% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 88 | 44.00% | 37.30–50.93% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 86 | 43.00% | 36.33–49.93% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 101 | 50.50% | 43.63–57.35% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | +35.50 |
| mid | +34.50 |
| big | +42.00 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 17 | 2002 | 2014.0 | 2016.0 | 2018.0 | 2026 | 15/17 (88.2%) | 2/17 (11.8%) | 0/17 (0.0%) |
| small | 88 | 1998 | 2007.0 | 2013.5 | 2016.0 | 2026 | 80/88 (90.9%) | 8/88 (9.1%) | 0/88 (0.0%) |
| mid | 86 | 2001 | 2008.25 | 2013.0 | 2015.0 | 2030 | 81/86 (94.2%) | 5/86 (5.8%) | 0/86 (0.0%) |
| big | 101 | 1997 | 2009.0 | 2014.0 | 2017.0 | 2029 | 96/101 (95.0%) | 5/101 (5.0%) | 0/101 (0.0%) |

### umc

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 63 | 31.50% | 25.46–38.23% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 74 | 37.00% | 30.61–43.88% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 82 | 41.00% | 34.42–47.92% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 96 | 48.00% | 41.18–54.90% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | +5.50 |
| mid | +9.50 |
| big | +16.50 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 63 | 2017 | 2028.0 | 2029.0 | 2030.0 | 2030 | 63/63 (100.0%) | 0/63 (0.0%) | 0/63 (0.0%) |
| small | 74 | 2018 | 2027.0 | 2029.0 | 2030.0 | 2030 | 74/74 (100.0%) | 0/74 (0.0%) | 0/74 (0.0%) |
| mid | 82 | 2016 | 2027.0 | 2029.0 | 2029.0 | 2030 | 82/82 (100.0%) | 0/82 (0.0%) | 0/82 (0.0%) |
| big | 96 | 2012 | 2026.75 | 2028.0 | 2029.0 | 2030 | 94/96 (97.9%) | 2/96 (2.1%) | 0/96 (0.0%) |

### chartered

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 107 | 53.50% | 46.59–60.28% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 70 | 35.00% | 28.73–41.84% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 63 | 31.50% | 25.46–38.23% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 58 | 29.00% | 23.15–35.64% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | -18.50 |
| mid | -22.00 |
| big | -24.50 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 107 | 2000 | 2014.0 | 2017.0 | 2020.0 | 2028 | 103/107 (96.3%) | 4/107 (3.7%) | 0/107 (0.0%) |
| small | 70 | 2009 | 2014.25 | 2018.0 | 2020.0 | 2029 | 65/70 (92.9%) | 5/70 (7.1%) | 0/70 (0.0%) |
| mid | 63 | 1997 | 2014.0 | 2017.0 | 2020.5 | 2028 | 61/63 (96.8%) | 2/63 (3.2%) | 0/63 (0.0%) |
| big | 58 | 1995 | 2012.0 | 2015.0 | 2017.0 | 2026 | 56/58 (96.6%) | 2/58 (3.4%) | 0/58 (0.0%) |

### samsung

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 28 | 14.00% | 9.87–19.49% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 14 | 7.00% | 4.22–11.41% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 7 | 3.50% | 1.71–7.05% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 11 | 5.50% | 3.10–9.58% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | -7.00 |
| mid | -10.50 |
| big | -8.50 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 28 | 2019 | 2019.0 | 2024.5 | 2027.25 | 2030 | 27/28 (96.4%) | 1/28 (3.6%) | 0/28 (0.0%) |
| small | 14 | 2019 | 2019.0 | 2020.0 | 2025.5 | 2029 | 14/14 (100.0%) | 0/14 (0.0%) | 0/14 (0.0%) |
| mid | 7 | 2019 | 2019.5 | 2020.0 | 2025.0 | 2029 | 7/7 (100.0%) | 0/7 (0.0%) | 0/7 (0.0%) |
| big | 11 | 2019 | 2022.5 | 2025.0 | 2028.0 | 2030 | 11/11 (100.0%) | 0/11 (0.0%) | 0/11 (0.0%) |

### globalfoundries

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 47 | 23.50% | 18.16–29.84% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 40 | 20.00% | 15.05–26.09% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 48 | 24.00% | 18.61–30.37% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 33 | 16.50% | 12.00–22.27% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | -3.50 |
| mid | +0.50 |
| big | -7.00 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 47 | 2014 | 2014.0 | 2014.0 | 2018.0 | 2030 | 43/47 (91.5%) | 4/47 (8.5%) | 0/47 (0.0%) |
| small | 40 | 2014 | 2014.0 | 2016.0 | 2018.0 | 2030 | 39/40 (97.5%) | 1/40 (2.5%) | 0/40 (0.0%) |
| mid | 48 | 2014 | 2014.0 | 2018.0 | 2018.0 | 2030 | 46/48 (95.8%) | 2/48 (4.2%) | 0/48 (0.0%) |
| big | 33 | 2014 | 2014.0 | 2014.0 | 2018.0 | 2030 | 31/33 (93.9%) | 2/33 (6.1%) | 0/33 (0.0%) |

### smic

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 73 | 36.50% | 30.14–43.37% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 102 | 51.00% | 44.12–57.84% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 132 | 66.00% | 59.19–72.21% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 140 | 70.00% | 63.32–75.93% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | +14.50 |
| mid | +29.50 |
| big | +33.50 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 73 | 2014 | 2019.0 | 2022.0 | 2025.0 | 2030 | 72/73 (98.6%) | 1/73 (1.4%) | 0/73 (0.0%) |
| small | 102 | 2014 | 2019.0 | 2022.0 | 2025.0 | 2029 | 100/102 (98.0%) | 2/102 (2.0%) | 0/102 (0.0%) |
| mid | 132 | 2016 | 2019.0 | 2022.0 | 2024.0 | 2030 | 130/132 (98.5%) | 2/132 (1.5%) | 0/132 (0.0%) |
| big | 140 | 2013 | 2018.0 | 2021.0 | 2023.0 | 2029 | 136/140 (97.1%) | 4/140 (2.9%) | 0/140 (0.0%) |

### intel_foundry

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 0 | 0.00% | 0.00–1.88% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 0 | 0.00% | 0.00–1.88% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 0 | 0.00% | 0.00–1.88% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 0 | 0.00% | 0.00–1.88% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | +0.00 |
| mid | +0.00 |
| big | +0.00 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 0 | — | — | — | — | — | — | — | — |
| small | 0 | — | — | — | — | — | — | — | — |
| mid | 0 | — | — | — | — | — | — | — | — |
| big | 0 | — | — | — | — | — | — | — | — |

### startup

| Offset | Policy | n | Failures | Rate | Wilson 95% CI |
| --- | --- | --- | --- | --- | --- |
| none | competent | 200 | 151 | 75.50% | 69.10–80.94% |
| none | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| small | competent | 200 | 159 | 79.50% | 73.37–84.51% |
| small | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| mid | competent | 200 | 144 | 72.00% | 65.41–77.76% |
| mid | spam | 200 | 200 | 100.00% | 98.12–100.00% |
| big | competent | 200 | 135 | 67.50% | 60.73–73.61% |
| big | spam | 200 | 200 | 100.00% | 98.12–100.00% |

| Competent offset | Delta vs none (pp) |
| --- | --- |
| small | +4.00 |
| mid | -3.50 |
| big | -8.00 |

| Competent offset | Failure n | Min | Q1 | Median | Q3 | Max | Bankruptcy | Delisting | Acquisition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 151 | 2006 | 2013.0 | 2016.0 | 2019.0 | 2030 | 142/151 (94.0%) | 9/151 (6.0%) | 0/151 (0.0%) |
| small | 159 | 1997 | 2011.0 | 2014.0 | 2017.0 | 2027 | 150/159 (94.3%) | 9/159 (5.7%) | 0/159 (0.0%) |
| mid | 144 | 1996 | 2010.0 | 2014.0 | 2017.0 | 2030 | 135/144 (93.8%) | 9/144 (6.2%) | 0/144 (0.0%) |
| big | 135 | 2002 | 2011.0 | 2015.0 | 2018.0 | 2029 | 123/135 (91.1%) | 12/135 (8.9%) | 0/135 (0.0%) |

### Baseline target checks

| Company | Competent mid rate | Mid-none pp | Target | Spam failed / 800 |
| --- | --- | --- | --- | --- |
| tsmc | 43.00% | +34.50 | 5–15% mid | 800 |
| umc | 41.00% | +9.50 | ±10pp vs none | 800 |
| chartered | 31.50% | -22.00 | ±10pp vs none | 800 |
| samsung | 3.50% | -10.50 | ±10pp vs none | 800 |
| globalfoundries | 24.00% | +0.50 | ±10pp vs none | 800 |
| smic | 66.00% | +29.50 | ±10pp vs none | 800 |
| intel_foundry | 0.00% | +0.00 | ±10pp vs none | 800 |
| startup | 72.00% | -3.50 | ±10pp vs none | 800 |

## Event ablation

n=100 per variant. Single-event delta >=10pp is a descriptive threshold, not a formal significance test; single-proportion standard error is at most 5pp for n=100.

### tsmc

All: 22.0%; none: 9.0%; all-none: +13.0pp. Sum of single-event deltas: +1.0pp; difference vs all-none: -12.0pp.

| Variant | n | Failures | Rate | Delta pp | Flag |
| --- | --- | --- | --- | --- | --- |
| fixed:intel_audit | 100 | 25 | 25.0% | +16.0 | >=10pp |
| __all__ | 100 | 22 | 22.0% | +13.0 |  |
| window:rand_wafer_spike | 100 | 12 | 12.0% | +3.0 |  |
| fixed:asian_financial_crisis | 100 | 11 | 11.0% | +2.0 |  |
| fixed:capacity_expansion | 100 | 11 | 11.0% | +2.0 |  |
| window:rand_power_outage | 100 | 11 | 11.0% | +2.0 |  |
| fixed:apple_a8_order | 100 | 10 | 10.0% | +1.0 |  |
| fixed:chips_act_subsidies | 100 | 10 | 10.0% | +1.0 |  |
| fixed:cryptomining_bust | 100 | 10 | 10.0% | +1.0 |  |
| fixed:pandemic_shortage_2020 | 100 | 10 | 10.0% | +1.0 |  |
| fixed:taiex_boom_1994 | 100 | 10 | 10.0% | +1.0 |  |
| fixed:tech_transfer | 100 | 10 | 10.0% | +1.0 |  |
| window:spec_ai_capex_bust | 100 | 10 | 10.0% | +1.0 |  |
| __none__ | 100 | 9 | 9.0% | +0.0 |  |
| fixed:0.25um_node | 100 | 9 | 9.0% | +0.0 |  |
| fixed:28nm_battle | 100 | 9 | 9.0% | +0.0 |  |
| fixed:2nm_mass_production | 100 | 9 | 9.0% | +0.0 |  |
| fixed:40nm_ramp | 100 | 9 | 9.0% | +0.0 |  |
| fixed:65nm_competition | 100 | 9 | 9.0% | +0.0 |  |
| fixed:7nm_race | 100 | 9 | 9.0% | +0.0 |  |
| fixed:ai_cowos_boom | 100 | 9 | 9.0% | +0.0 |  |
| fixed:arizona_fab_plan | 100 | 9 | 9.0% | +0.0 |  |
| fixed:drought_crisis | 100 | 9 | 9.0% | +0.0 |  |
| fixed:euv_mass_production | 100 | 9 | 9.0% | +0.0 |  |
| fixed:finfet_transition | 100 | 9 | 9.0% | +0.0 |  |
| fixed:founder_retirement | 100 | 9 | 9.0% | +0.0 |  |
| fixed:founder_returns | 100 | 9 | 9.0% | +0.0 |  |
| fixed:gf_drop_7nm | 100 | 9 | 9.0% | +0.0 |  |
| fixed:global_financial_crisis | 100 | 9 | 9.0% | +0.0 |  |
| fixed:huawei_export_ban | 100 | 9 | 9.0% | +0.0 |  |
| fixed:immersion_litho | 100 | 9 | 9.0% | +0.0 |  |
| fixed:info_packaging | 100 | 9 | 9.0% | +0.0 |  |
| fixed:inventory_correction | 100 | 9 | 9.0% | +0.0 |  |
| fixed:taiwan_quake_2024 | 100 | 9 | 9.0% | +0.0 |  |
| fixed:tsmc_founded | 100 | 9 | 9.0% | +0.0 |  |
| fixed:umc_five_in_one | 100 | 9 | 9.0% | +0.0 |  |
| fixed:us_tariffs_2025 | 100 | 9 | 9.0% | +0.0 |  |
| window:japan_germany_fabs | 100 | 9 | 9.0% | +0.0 |  |
| window:rand_chemical_shortage | 100 | 9 | 9.0% | +0.0 |  |
| window:rand_customer_bankruptcy | 100 | 9 | 9.0% | +0.0 |  |
| window:rand_engineer_poaching | 100 | 9 | 9.0% | +0.0 |  |
| window:rand_raise_request | 100 | 9 | 9.0% | +0.0 |  |
| window:rand_tax_incentive | 100 | 9 | 9.0% | +0.0 |  |
| window:spec_backside_power | 100 | 9 | 9.0% | +0.0 |  |
| window:spec_china_mature_war | 100 | 9 | 9.0% | +0.0 |  |
| window:spec_cpo_photonics | 100 | 9 | 9.0% | +0.0 |  |
| window:spec_high_na_euv | 100 | 9 | 9.0% | +0.0 |  |
| window:spec_taiwan_strait | 100 | 9 | 9.0% | +0.0 |  |
| fixed:copper_lowk | 100 | 8 | 8.0% | -1.0 |  |
| fixed:dotcom_bust | 100 | 8 | 8.0% | -1.0 |  |
| fixed:dram_slump | 100 | 8 | 8.0% | -1.0 |  |
| fixed:euv_consortium | 100 | 8 | 8.0% | -1.0 |  |
| fixed:tohoku_quake | 100 | 8 | 8.0% | -1.0 |  |
| window:rand_green_mandate | 100 | 8 | 8.0% | -1.0 |  |
| window:rand_rival_price_cut | 100 | 8 | 8.0% | -1.0 |  |
| window:rand_subsidy_offer | 100 | 8 | 8.0% | -1.0 |  |
| fixed:921_earthquake | 100 | 7 | 7.0% | -2.0 |  |
| fixed:first_fab_prod | 100 | 7 | 7.0% | -2.0 |  |
| fixed:foundry_price_war_1998 | 100 | 7 | 7.0% | -2.0 |  |
| fixed:sars_outbreak | 100 | 7 | 7.0% | -2.0 |  |
| fixed:umc_foundry_pivot | 100 | 7 | 7.0% | -2.0 |  |
| window:rand_double_booking | 100 | 7 | 7.0% | -2.0 |  |
| window:rand_equipment_delay | 100 | 7 | 7.0% | -2.0 |  |
| window:rand_patent_lawsuit | 100 | 7 | 7.0% | -2.0 |  |
| window:rand_quality_escape | 100 | 7 | 7.0% | -2.0 |  |
| window:rand_union_dispute | 100 | 7 | 7.0% | -2.0 |  |
| fixed:dotcom_boom_2000 | 100 | 6 | 6.0% | -3.0 |  |

intel_audit: fixed:intel_audit +16.0pp

### umc

All: 44.0%; none: 28.0%; all-none: +16.0pp. Sum of single-event deltas: +90.0pp; difference vs all-none: +74.0pp.

| Variant | n | Failures | Rate | Delta pp | Flag |
| --- | --- | --- | --- | --- | --- |
| __all__ | 100 | 44 | 44.0% | +16.0 |  |
| fixed:tohoku_quake | 100 | 37 | 37.0% | +9.0 |  |
| fixed:dotcom_boom_2000 | 100 | 35 | 35.0% | +7.0 |  |
| fixed:ai_cowos_boom | 100 | 34 | 34.0% | +6.0 |  |
| fixed:apple_a8_order | 100 | 34 | 34.0% | +6.0 |  |
| fixed:pandemic_shortage_2020 | 100 | 34 | 34.0% | +6.0 |  |
| window:rand_patent_lawsuit | 100 | 34 | 34.0% | +6.0 |  |
| window:rand_raise_request | 100 | 34 | 34.0% | +6.0 |  |
| fixed:foundry_price_war_1998 | 100 | 33 | 33.0% | +5.0 |  |
| window:rand_green_mandate | 100 | 33 | 33.0% | +5.0 |  |
| fixed:copper_lowk | 100 | 32 | 32.0% | +4.0 |  |
| fixed:global_financial_crisis | 100 | 32 | 32.0% | +4.0 |  |
| fixed:inventory_correction | 100 | 32 | 32.0% | +4.0 |  |
| fixed:asian_financial_crisis | 100 | 31 | 31.0% | +3.0 |  |
| fixed:dotcom_bust | 100 | 31 | 31.0% | +3.0 |  |
| fixed:huawei_export_ban | 100 | 31 | 31.0% | +3.0 |  |
| fixed:sars_outbreak | 100 | 31 | 31.0% | +3.0 |  |
| fixed:taiex_boom_1994 | 100 | 31 | 31.0% | +3.0 |  |
| window:rand_rival_price_cut | 100 | 31 | 31.0% | +3.0 |  |
| fixed:arizona_fab_plan | 100 | 30 | 30.0% | +2.0 |  |
| fixed:chips_act_subsidies | 100 | 30 | 30.0% | +2.0 |  |
| fixed:dram_slump | 100 | 30 | 30.0% | +2.0 |  |
| fixed:euv_consortium | 100 | 30 | 30.0% | +2.0 |  |
| fixed:immersion_litho | 100 | 30 | 30.0% | +2.0 |  |
| fixed:info_packaging | 100 | 30 | 30.0% | +2.0 |  |
| fixed:umc_sub12_decision | 100 | 30 | 30.0% | +2.0 |  |
| window:rand_double_booking | 100 | 30 | 30.0% | +2.0 |  |
| window:rand_quality_escape | 100 | 30 | 30.0% | +2.0 |  |
| window:spec_backside_power | 100 | 30 | 30.0% | +2.0 |  |
| fixed:cryptomining_bust | 100 | 29 | 29.0% | +1.0 |  |
| fixed:taiwan_quake_2024 | 100 | 29 | 29.0% | +1.0 |  |
| fixed:us_tariffs_2025 | 100 | 29 | 29.0% | +1.0 |  |
| window:japan_germany_fabs | 100 | 29 | 29.0% | +1.0 |  |
| window:rand_tax_incentive | 100 | 29 | 29.0% | +1.0 |  |
| window:spec_ai_capex_bust | 100 | 29 | 29.0% | +1.0 |  |
| window:spec_china_mature_war | 100 | 29 | 29.0% | +1.0 |  |
| window:spec_high_na_euv | 100 | 29 | 29.0% | +1.0 |  |
| window:spec_taiwan_strait | 100 | 29 | 29.0% | +1.0 |  |
| __none__ | 100 | 28 | 28.0% | +0.0 |  |
| fixed:0.25um_node | 100 | 28 | 28.0% | +0.0 |  |
| fixed:28nm_battle | 100 | 28 | 28.0% | +0.0 |  |
| fixed:2nm_mass_production | 100 | 28 | 28.0% | +0.0 |  |
| fixed:40nm_ramp | 100 | 28 | 28.0% | +0.0 |  |
| fixed:65nm_competition | 100 | 28 | 28.0% | +0.0 |  |
| fixed:7nm_race | 100 | 28 | 28.0% | +0.0 |  |
| fixed:drought_crisis | 100 | 28 | 28.0% | +0.0 |  |
| fixed:euv_mass_production | 100 | 28 | 28.0% | +0.0 |  |
| fixed:finfet_transition | 100 | 28 | 28.0% | +0.0 |  |
| fixed:gf_drop_7nm | 100 | 28 | 28.0% | +0.0 |  |
| fixed:tech_transfer | 100 | 28 | 28.0% | +0.0 |  |
| window:rand_power_outage | 100 | 28 | 28.0% | +0.0 |  |
| window:spec_cpo_photonics | 100 | 28 | 28.0% | +0.0 |  |
| fixed:921_earthquake | 100 | 27 | 27.0% | -1.0 |  |
| window:rand_engineer_poaching | 100 | 27 | 27.0% | -1.0 |  |
| window:rand_equipment_delay | 100 | 27 | 27.0% | -1.0 |  |
| window:rand_union_dispute | 100 | 27 | 27.0% | -1.0 |  |
| window:rand_customer_bankruptcy | 100 | 25 | 25.0% | -3.0 |  |
| window:rand_wafer_spike | 100 | 23 | 23.0% | -5.0 |  |
| window:rand_subsidy_offer | 100 | 22 | 22.0% | -6.0 |  |
| window:rand_chemical_shortage | 100 | 21 | 21.0% | -7.0 |  |

intel_audit: 

### startup

All: 60.0%; none: 75.0%; all-none: -15.0pp. Sum of single-event deltas: +21.0pp; difference vs all-none: +36.0pp.

| Variant | n | Failures | Rate | Delta pp | Flag |
| --- | --- | --- | --- | --- | --- |
| window:rand_engineer_poaching | 100 | 84 | 84.0% | +9.0 |  |
| fixed:tech_transfer | 100 | 82 | 82.0% | +7.0 |  |
| window:rand_chemical_shortage | 100 | 81 | 81.0% | +6.0 |  |
| window:rand_raise_request | 100 | 81 | 81.0% | +6.0 |  |
| fixed:umc_foundry_pivot | 100 | 80 | 80.0% | +5.0 |  |
| window:rand_customer_bankruptcy | 100 | 80 | 80.0% | +5.0 |  |
| window:rand_power_outage | 100 | 80 | 80.0% | +5.0 |  |
| window:rand_wafer_spike | 100 | 80 | 80.0% | +5.0 |  |
| window:rand_quality_escape | 100 | 79 | 79.0% | +4.0 |  |
| window:rand_subsidy_offer | 100 | 78 | 78.0% | +3.0 |  |
| window:rand_tax_incentive | 100 | 78 | 78.0% | +3.0 |  |
| fixed:euv_consortium | 100 | 77 | 77.0% | +2.0 |  |
| window:rand_rival_price_cut | 100 | 77 | 77.0% | +2.0 |  |
| window:rand_union_dispute | 100 | 77 | 77.0% | +2.0 |  |
| fixed:ai_cowos_boom | 100 | 76 | 76.0% | +1.0 |  |
| fixed:inventory_correction | 100 | 76 | 76.0% | +1.0 |  |
| fixed:pandemic_shortage_2020 | 100 | 76 | 76.0% | +1.0 |  |
| fixed:umc_five_in_one | 100 | 76 | 76.0% | +1.0 |  |
| window:rand_equipment_delay | 100 | 76 | 76.0% | +1.0 |  |
| window:rand_green_mandate | 100 | 76 | 76.0% | +1.0 |  |
| window:rand_patent_lawsuit | 100 | 76 | 76.0% | +1.0 |  |
| __none__ | 100 | 75 | 75.0% | +0.0 |  |
| fixed:0.25um_node | 100 | 75 | 75.0% | +0.0 |  |
| fixed:28nm_battle | 100 | 75 | 75.0% | +0.0 |  |
| fixed:2nm_mass_production | 100 | 75 | 75.0% | +0.0 |  |
| fixed:40nm_ramp | 100 | 75 | 75.0% | +0.0 |  |
| fixed:65nm_competition | 100 | 75 | 75.0% | +0.0 |  |
| fixed:7nm_race | 100 | 75 | 75.0% | +0.0 |  |
| fixed:dotcom_bust | 100 | 75 | 75.0% | +0.0 |  |
| fixed:drought_crisis | 100 | 75 | 75.0% | +0.0 |  |
| fixed:euv_mass_production | 100 | 75 | 75.0% | +0.0 |  |
| fixed:finfet_transition | 100 | 75 | 75.0% | +0.0 |  |
| fixed:gf_drop_7nm | 100 | 75 | 75.0% | +0.0 |  |
| fixed:taiwan_quake_2024 | 100 | 75 | 75.0% | +0.0 |  |
| fixed:us_tariffs_2025 | 100 | 75 | 75.0% | +0.0 |  |
| window:japan_germany_fabs | 100 | 75 | 75.0% | +0.0 |  |
| window:rand_double_booking | 100 | 75 | 75.0% | +0.0 |  |
| window:spec_ai_capex_bust | 100 | 75 | 75.0% | +0.0 |  |
| window:spec_backside_power | 100 | 75 | 75.0% | +0.0 |  |
| window:spec_china_mature_war | 100 | 75 | 75.0% | +0.0 |  |
| window:spec_cpo_photonics | 100 | 75 | 75.0% | +0.0 |  |
| window:spec_taiwan_strait | 100 | 75 | 75.0% | +0.0 |  |
| fixed:arizona_fab_plan | 100 | 74 | 74.0% | -1.0 |  |
| fixed:dram_slump | 100 | 74 | 74.0% | -1.0 |  |
| fixed:huawei_export_ban | 100 | 74 | 74.0% | -1.0 |  |
| fixed:info_packaging | 100 | 74 | 74.0% | -1.0 |  |
| fixed:sars_outbreak | 100 | 74 | 74.0% | -1.0 |  |
| fixed:taiex_boom_1994 | 100 | 74 | 74.0% | -1.0 |  |
| fixed:tohoku_quake | 100 | 74 | 74.0% | -1.0 |  |
| window:spec_high_na_euv | 100 | 74 | 74.0% | -1.0 |  |
| fixed:921_earthquake | 100 | 73 | 73.0% | -2.0 |  |
| fixed:apple_a8_order | 100 | 73 | 73.0% | -2.0 |  |
| fixed:chips_act_subsidies | 100 | 73 | 73.0% | -2.0 |  |
| fixed:global_financial_crisis | 100 | 72 | 72.0% | -3.0 |  |
| fixed:immersion_litho | 100 | 72 | 72.0% | -3.0 |  |
| fixed:copper_lowk | 100 | 71 | 71.0% | -4.0 |  |
| fixed:cryptomining_bust | 100 | 71 | 71.0% | -4.0 |  |
| fixed:asian_financial_crisis | 100 | 70 | 70.0% | -5.0 |  |
| fixed:dotcom_boom_2000 | 100 | 67 | 67.0% | -8.0 |  |
| fixed:foundry_price_war_1998 | 100 | 66 | 66.0% | -9.0 |  |
| __all__ | 100 | 60 | 60.0% | -15.0 |  |

intel_audit: 

### Cross-company threshold comparison

All three: none

Common eligible variants: 57. Missing company variants are N/A, not zero effect.

| Only one company | Events |
| --- | --- |
| tsmc | fixed:intel_audit |
| umc | none |
| startup | none |

## RD continuation coverage

These are only the seed 21–100 shards. Full RD report requires the original 8,960-row checkpoint and independently verified merge; never treat the continuation as the complete sweep.

| Company | Verified new rows |
| --- | --- |
| umc | 1120 |
| chartered | 1120 |
| samsung | 1120 |
| globalfoundries | 1120 |
| smic | 1120 |
| intel_foundry | 1120 |
| startup | 1120 |

## Status

Cloud coverage: 12800/12800 baseline, 18800/18800 ablation, 7840/7840 RD continuation. Cloud shards complete: True. Original RD merge is a separate gate.

## Final RD coefficient 0.35 acceptance

PASS: 2,400/2,400, zero mismatches. Central session compared actual checkpoint and continuation CSVs field-by-field. CI independently compares 1,120 archived continuation rows field-by-field and 1,280 original checkpoint rows using the independently generated canonical digest. Original RD checkpoint and complete merge ZIP are retained in the central conversation, not falsely claimed to be in GitHub.

Complete valid V1 research grid: 12,800 baseline + 18,800 ablation + 16,800 RD = 48,400 games. PoC/replay rows excluded. No simulations rerun by this audit.
