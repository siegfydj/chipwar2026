# V1 night batch — final acceptance (2026-11-27)

**PASS / CLOSED for the three V1 measurement grids and their acceptance gates.** No additional simulation was run during this recovery; no game rule change, main push, or merge.

- Measurement source: `4061c34d8971b44f4ae8364d308aca2e52eb2797`.
- RD run [45844935533](https://github.com/siegfydj/chipwar2026/actions/runs/45844935533): success.
- Baseline/ablation run [45845351564](https://github.com/siegfydj/chipwar2026/actions/runs/45845351564): historical failure caused by incorrectly assuming the TSMC event inventory applies to UMC and Startup. The underlying results were preserved; do not rerun the original jobs.
- Corrected report verifier commit `4be13faf615cdc8c75cd7a6a583c957dc99c798e`; corrected workflow commit `ec8eea1b5d55cb4cd9b987ad48e1641364ef478f`.
- Corrected audit-only CI [45913249315](https://github.com/siegfydj/chipwar2026/actions/runs/45913249315): completed/success; audit job 140226331853 passed; simulation jobs skipped intentionally.
- CI archived its corrected outputs in commit `90dd2153bd4951f3189f429084b4f0f62bdb293d`. Central agent independently fetched all three files from that commit and checked their contents.

| Gate | Verified result |
| --- | --- |
| Baseline | 12,800/12,800; eight 10-row replays = 80/80 |
| Event ablation | TSMC 67 variants / 6,700 rows; UMC 60 / 6,000; Startup 61 / 6,100; total 18,800/18,800. Exact inventory recomputed from pinned source, both historical missing manifests recovered with verified hashes; no missing or unexpected keys. |
| RD | 16,800/16,800, including 8,960 original and 7,840 cloud continuation; 224-row environment replay previously passed |
| RD coefficient 0.35 | 2,400/2,400 exact field-by-field matches in central session (1,280 original, 1,120 continuation); missing 1,248 from prior automation is now resolved. CI rechecked 1,120 directly and 1,280 using independently derived canonical digest; zero mismatches. |
| Total | 48,400 valid games; 1,300 fewer than original planning estimate because company-specific event inventories differ, not missing simulations. PoC and replay runs excluded. |
| Audit completeness | complete=true, errors=[]; 0 games rerun. |
| Scheduled check | Remote automation state read via dashboard: disabled (is_enabled=false), next_run_time=null. No new schedule created. |

## Durable evidence index

- [Corrected baseline and ablation report](audits/45913249315/report.md) (Git blob `d53e35131287cb1378c80e009594b09a0d5e88bd`)
- [Completeness and recovered manifests](audits/45913249315/audit_status.json) (Git blob `b20b6df120b117ec11cfd87a29021cff807d53f6`)
- [RD baseline cross-check](audits/45913249315/rd_baseline_crosscheck.json) (Git blob `4fbdc32d9a07656790c712c27f7ebec3c7d19b75`)
- [Independent RD reference digests](rd-baseline-reference-v1.json)
- [RD complete measurement report](../2026-11-24-night-rd-penalty-sweep/report.cloud-complete-v1.md)
- [Post-merge PR review and factcheck follow-up](review-followup-20261126.md)

Original RD checkpoint and complete merged ZIP are preserved in the central conversation, not committed as raw files in GitHub. All cloud raw CSV evidence is preserved in the existing run archive. The old locally executed baseline output remains unavailable; its independent cloud replacement is verified, not double counted. V1 results are not V2 balance acceptance; previous PR111 semantic validation follow-up and document corrections remain separately scoped. Actual account billing is not accessible from this connector.
