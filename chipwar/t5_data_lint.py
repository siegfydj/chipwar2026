"""Schema and consistency checks for T5 market, TSMC fab and lithography data."""
from __future__ import annotations

import json
from pathlib import Path
from typing import List

CONFIDENCE = {"high", "med", "low"}
CYCLES = {"boom", "normal", "bust"}
DATA = Path(__file__).parent / "data"


def _read(path: Path, errors: List[str]):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{path.name}: cannot read valid JSON: {exc}")
        return None


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _confidence(value, where: str, errors: List[str]):
    if value not in CONFIDENCE:
        errors.append(f"{where}: confidence must be high|med|low")


def lint_market_history(data_dir: Path = DATA) -> List[str]:
    errors: List[str] = []
    doc = _read(data_dir / "market_history.json", errors)
    if doc is None:
        return errors
    rows = doc.get("annual")
    if not isinstance(rows, list):
        return ["market_history.json: annual must be an array"]
    years = [r.get("year") for r in rows if isinstance(r, dict)]
    if years != list(range(1987, 2031)):
        errors.append("market_history.json: annual must contain exactly one ordered row for every year 1987..2030")
    for row in rows:
        if not isinstance(row, dict):
            errors.append("market_history.json: annual rows must be objects")
            continue
        year = row.get("year", "?")
        expected = "projection" if isinstance(year, int) and year >= 2026 else "actual_or_historical_estimate"
        if row.get("period") != expected:
            errors.append(f"market_history.json {year}: period must be {expected}")
        if row.get("cycle") is not None and row.get("cycle") not in CYCLES:
            errors.append(f"market_history.json {year}: invalid cycle")
        conf = row.get("confidence", {})
        status = row.get("data_status", {})
        fields = ("foundry_revenue_usd_b", "foundry_wafer_shipments_k8eq_per_year", "leading_node_share", "cycle")
        for key in fields:
            _confidence(conf.get(key), f"market_history.json {year}.{key}", errors)
            value = row.get(key)
            if value is not None and not _is_number(value) and key != "cycle":
                errors.append(f"market_history.json {year}.{key}: must be numeric or null")
            if value is None and not status.get(key):
                errors.append(f"market_history.json {year}.{key}: null requires data_status (use 待查)")
        rev = row.get("foundry_revenue_usd_b")
        if rev is not None and rev <= 0:
            errors.append(f"market_history.json {year}: foundry_revenue_usd_b must be positive")
        vol = row.get("foundry_wafer_shipments_k8eq_per_year")
        if vol is not None and vol <= 0:
            errors.append(f"market_history.json {year}: shipments must be positive")
        share = row.get("leading_node_share")
        if share is not None and not 0 <= share <= 1:
            errors.append(f"market_history.json {year}: leading_node_share must be 0..1")
        if share is not None:
            pair = row.get("leading_node_pair")
            method = row.get("leading_node_share_method")
            band = row.get("leading_node_share_range")
            if not (isinstance(pair, list) and len(pair) == 2 and all(isinstance(x, str) and x for x in pair)):
                errors.append(f"market_history.json {year}: leading_node_pair must identify two node cohorts")
            if method not in {"weighted_tsmc_proxy", "historical_interpolation", "scenario_projection"}:
                errors.append(f"market_history.json {year}: invalid leading_node_share_method")
            if not (isinstance(band, list) and len(band) == 2 and all(_is_number(x) for x in band)
                    and 0 <= band[0] <= share <= band[1] <= 1):
                errors.append(f"market_history.json {year}: leading_node_share_range must contain estimate within 0..1")
            if not row.get("leading_node_share_note"):
                errors.append(f"market_history.json {year}: leading_node_share_note is required")
            if method == "weighted_tsmc_proxy":
                inputs = row.get("leading_node_share_inputs", {})
                needed = ("tsmc_top_two_nodes_mix_pct", "tsmc_global_foundry_share_pct",
                          "other_foundries_increment_percentage_points")
                if any(not isinstance(inputs.get(k), dict) for k in needed):
                    errors.append(f"market_history.json {year}: weighted proxy needs three documented inputs")
                else:
                    vals = []
                    for k in needed:
                        item = inputs[k]
                        if not _is_number(item.get("value")) or not item.get("basis"):
                            errors.append(f"market_history.json {year}.{k}: value and basis required")
                        _confidence(item.get("confidence"), f"market_history.json {year}.{k}", errors)
                        vals.append(item.get("value") if _is_number(item.get("value")) else 0)
                    calc = vals[0] * vals[1] / 10000 + vals[2] / 100
                    if abs(calc - share) > 0.001:
                        errors.append(f"market_history.json {year}: weighted proxy calculation mismatch")
            if method == "scenario_projection" and year < 2026:
                errors.append(f"market_history.json {year}: scenario_projection only allowed from 2026")
            if year >= 2026 and method != "scenario_projection":
                errors.append(f"market_history.json {year}: projection years must use scenario_projection")
            if row.get("data_status", {}).get("leading_node_share") == "待查":
                errors.append(f"market_history.json {year}: populated estimate cannot be marked 待查")
        if not row.get("market_scope"):
            errors.append(f"market_history.json {year}: market_scope is required because source coverage changes by era")
        if not row.get("basis"):
            errors.append(f"market_history.json {year}: basis is required")
    if not doc.get("source_urls"):
        errors.append("market_history.json: source_urls required")
    return errors


def lint_fab_history(data_dir: Path = DATA) -> List[str]:
    errors: List[str] = []
    doc = _read(data_dir / "fab_history.json", errors)
    if doc is None:
        return errors
    rows = doc.get("annual")
    if not isinstance(rows, list) or [r.get("year") for r in rows if isinstance(r, dict)] != list(range(1987, 2026)):
        errors.append("fab_history.json: annual must contain one ordered row for every year 1987..2025")
    numeric_fields = ("operating_fab_count", "capacity_k8eq_wafers_per_month", "capex_usd_b", "revenue_usd_b")
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict):
            errors.append("fab_history.json: annual rows must be objects")
            continue
        y = row.get("year", "?")
        for key in numeric_fields:
            value = row.get(key)
            _confidence(row.get("confidence", {}).get(key), f"fab_history.json {y}.{key}", errors)
            if value is not None and not _is_number(value):
                errors.append(f"fab_history.json {y}.{key}: must be numeric or null")
            if value is None and row.get("data_status", {}).get(key) != "待查":
                errors.append(f"fab_history.json {y}.{key}: null must be marked 待查")
            if value is not None and value < 0:
                errors.append(f"fab_history.json {y}.{key}: cannot be negative")
        if not row.get("capacity_qualifier"):
            errors.append(f"fab_history.json {y}: capacity_qualifier is required")
        if not row.get("basis"):
            errors.append(f"fab_history.json {y}: basis is required")
        basis_by_field = row.get("basis_by_field", {})
        for key in numeric_fields:
            if not basis_by_field.get(key):
                errors.append(f"fab_history.json {y}.{key}: field-specific basis_by_field is required")
    site_ids = [s.get("fab") for s in doc.get("fab_sites", [])]
    if len(site_ids) != len(set(site_ids)):
        errors.append("fab_history.json: duplicate fab site id")
    for site in doc.get("fab_sites", []):
        if not all(site.get(k) is not None for k in ("fab", "commercial_start_year", "wafer_size_in", "location", "confidence", "basis")):
            errors.append(f"fab_history.json {site.get('fab', '?')}: incomplete fab site fields")
        _confidence(site.get("confidence"), f"fab_history.json {site.get('fab', '?')}", errors)
    expected_node_classes = {"2um–0.8um", "0.5–0.25um", "0.18–0.13um", "90–40nm", "28nm", "16/14nm", "7nm", "5nm", "3nm", "2nm"}
    actual_node_classes = {item.get("node_class") for item in doc.get("typical_new_fabs", [])}
    if actual_node_classes != expected_node_classes:
        errors.append("fab_history.json: typical_new_fabs must cover exactly the 10 specified node classes")
    for item in doc.get("typical_new_fabs", []):
        for key in ("capacity_wafers_per_month_range", "capex_usd_b_range", "construction_months_range", "lithography_scanner_count_range", "euv_scanner_count_range"):
            value = item.get(key)
            if not (isinstance(value, list) and len(value) == 2 and all(_is_number(x) for x in value) and value[0] <= value[1]):
                errors.append(f"fab_history.json {item.get('node_class', '?')}.{key}: expected [low, high]")
            confidence_key = {
                "capacity_wafers_per_month_range": "capacity",
                "capex_usd_b_range": "capex",
                "construction_months_range": "construction_months",
                "lithography_scanner_count_range": "lithography_scanner_count",
                "euv_scanner_count_range": "euv_scanner_count",
            }[key]
            _confidence(item.get("confidence", {}).get(confidence_key),
                        f"fab_history.json {item.get('node_class', '?')}.{key}", errors)
        if not item.get("basis"):
            errors.append(f"fab_history.json {item.get('node_class', '?')}: basis required")
    if len(doc.get("site_constraints", [])) < 3:
        errors.append("fab_history.json: at least three site_constraints are required")
    for site in doc.get("site_constraints", []):
        conf = site.get("confidence", {})
        for key in ("water_supply_park_m3_per_day", "tsmc_water_consumption_park_m3_per_day", "tsmc_water_share_pct"):
            value = site.get(key)
            _confidence(conf.get("water"), f"fab_history.json {site.get('site', '?')}.{key}", errors)
            if value is not None and not _is_number(value):
                errors.append(f"fab_history.json {site.get('site', '?')}.{key}: must be numeric or null")
            if value is None and "待查" not in site.get("basis", ""):
                errors.append(f"fab_history.json {site.get('site', '?')}.{key}: null must be explained as 待查")
    if not doc.get("source_urls"):
        errors.append("fab_history.json: source_urls required")
    return errors


def lint_litho(data_dir: Path = DATA) -> List[str]:
    errors: List[str] = []
    doc = _read(data_dir / "litho.json", errors)
    if doc is None:
        return errors
    suppliers = doc.get("suppliers", [])
    ids = {s.get("id") for s in suppliers}
    if ids != {"asml", "nikon", "canon"}:
        errors.append("litho.json: suppliers must contain exactly asml, nikon and canon")
    snapshots = {}
    for supplier in suppliers:
        if not supplier.get("name_en") or not supplier.get("name_zh"):
            errors.append(f"litho.json {supplier.get('id')}: supplier names are required")
        _confidence(supplier.get("confidence"), f"litho.json {supplier.get('id')}", errors)
        for share in supplier.get("share_snapshots", []):
            y, metric, pct = share.get("year"), share.get("metric"), share.get("share_pct")
            valid_value = pct is None and share.get("data_status") == "待查" or _is_number(pct) and 0 <= pct <= 100
            if metric not in ("revenue", "units") or not valid_value:
                errors.append(f"litho.json {supplier.get('id')}: invalid share snapshot")
            else:
                snapshots.setdefault((y, metric), set()).add(supplier.get("id"))
            _confidence(share.get("confidence"), f"litho.json {supplier.get('id')} share {y}", errors)
            if not share.get("basis"):
                errors.append(f"litho.json {supplier.get('id')} share {y}: basis required")
    for key, covered_ids in snapshots.items():
        if covered_ids != ids:
            errors.append(f"litho.json {key}: each snapshot must provide a row for all three named vendors (null allowed only with 待查)")
    gen_ids = [g.get("id") for g in doc.get("tool_generations", [])]
    if len(gen_ids) != len(set(gen_ids)) or not gen_ids:
        errors.append("litho.json: tool generation ids must be unique and non-empty")
    for gen in doc.get("tool_generations", []):
        for k in ("name", "wavelength_nm", "pilot_year", "hvm_year", "first_shipment_note", "unit_price_usd_m_range", "confidence", "basis"):
            if k not in gen:
                errors.append(f"litho.json {gen.get('id')}: missing {k}")
        if "first_commercial_year" in gen:
            errors.append(f"litho.json {gen.get('id')}: deprecated first_commercial_year; use pilot_year/hvm_year")
        for year_key in ("pilot_year", "hvm_year"):
            year_value = gen.get(year_key)
            if year_value is not None and (not isinstance(year_value, int) or isinstance(year_value, bool) or not 1970 <= year_value <= 2030):
                errors.append(f"litho.json {gen.get('id')}: invalid {year_key}")
        if gen.get("pilot_year") is not None and gen.get("hvm_year") is not None and gen["hvm_year"] < gen["pilot_year"]:
            errors.append(f"litho.json {gen.get('id')}: hvm_year cannot be earlier than pilot_year")
        price = gen.get("unit_price_usd_m_range")
        if not (isinstance(price, list) and len(price) == 2 and all(_is_number(x) for x in price) and price[0] <= price[1]):
            errors.append(f"litho.json {gen.get('id')}: invalid unit price range")
        for key in ("pilot_year", "hvm_year", "approx_units_per_year", "unit_price", "wavelength_nm", "numerical_aperture"):
            _confidence(gen.get("confidence", {}).get(key), f"litho.json {gen.get('id')}.{key}", errors)
        for observation in gen.get("observed_shipments", []):
            year = observation.get("year", "?")
            units = observation.get("units", {})
            confidence_by_vendor = observation.get("confidence_by_vendor", {})
            basis_by_vendor = observation.get("basis_by_vendor", {})
            status_by_vendor = observation.get("data_status_by_vendor", {})
            for vendor in ("asml", "nikon", "canon"):
                value = units.get(vendor)
                if value is None and status_by_vendor.get(vendor) != "待查":
                    errors.append(f"litho.json {gen.get('id')} {year}.{vendor}: null shipment count must be 待查")
                elif value is not None and (not _is_number(value) or value < 0):
                    errors.append(f"litho.json {gen.get('id')} {year}.{vendor}: shipment count must be non-negative number or 待查")
                _confidence(confidence_by_vendor.get(vendor), f"litho.json {gen.get('id')} {year}.{vendor}", errors)
                if not basis_by_vendor.get(vendor):
                    errors.append(f"litho.json {gen.get('id')} {year}.{vendor}: basis required")
        if gen.get("approx_units_per_year") is None and not gen.get("observed_shipments"):
            # No fabricated annual shipment count: null + note is acceptable.
            if "待查" not in gen.get("basis", "") and "not publicly" not in gen.get("basis", ""):
                errors.append(f"litho.json {gen.get('id')}: missing annual shipments must be explained")
    for m in doc.get("milestones", []):
        if not isinstance(m.get("year"), int) or not m.get("event_zh") or not m.get("basis"):
            errors.append("litho.json: malformed milestone")
        if m.get("supplier_id") not in ids:
            errors.append(f"litho.json milestone {m.get('year')}: unknown supplier")
        _confidence(m.get("confidence"), f"litho.json milestone {m.get('year')}", errors)
    forbidden = {"lead_time_quarters", "sanction_tier"}
    if any(forbidden & set(x) for x in doc.get("tool_generations", [])):
        errors.append("litho.json: must not add engine-only fields lead_time_quarters/sanction_tier")
    if not doc.get("source_urls"):
        errors.append("litho.json: source_urls required")
    return errors


def lint_t5_data(data_dir: Path = DATA) -> List[str]:
    return (lint_market_history(data_dir) + lint_fab_history(data_dir) + lint_litho(data_dir))
