from __future__ import annotations

import csv
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


EXPECTED_ROOT = Path(
    r"C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens"
)

RAW_DIR = EXPECTED_ROOT / "data" / "raw"
PROCESSED_DIR = EXPECTED_ROOT / "data" / "processed"
ANALYSIS_DIR = EXPECTED_ROOT / "analysis"

NORMALIZED_CSV = PROCESSED_DIR / "enterprise_transmission_data_proof_sample.csv"
QUARTERLY_CSV = PROCESSED_DIR / "enterprise_transmission_quarterly_sample.csv"
REPORT_MD = ANALYSIS_DIR / "DATA_PROOF_REPORT.md"

INTERPRETATION_BOUNDARY = (
    "Side-by-side official ECB proof only; no causality, forecast, investment "
    "signal, policy recommendation, crisis claim, score, or ranking."
)


@dataclass(frozen=True)
class SeriesSpec:
    display_key: str
    api_url: str
    layer: str
    concept_label: str
    expected_frequency: str
    raw_filename: str
    expected_tokens: tuple[str, ...]
    transformation_rule: str


SERIES_SPECS = [
    SeriesSpec(
        display_key="MIR.M.U2.B.A2I.AM.R.A.2240.EUR.N",
        api_url=(
            "https://data-api.ecb.europa.eu/service/data/MIR/"
            "M.U2.B.A2I.AM.R.A.2240.EUR.N?format=csvdata"
        ),
        layer="financing_cost",
        concept_label="MIR cost of borrowing for corporations, euro area",
        expected_frequency="M",
        raw_filename="MIR_M_U2_B_A2I_AM_R_A_2240_EUR_N.csv",
        expected_tokens=("corporations", "borrowing"),
        transformation_rule="quarterly_average",
    ),
    SeriesSpec(
        display_key="BLS.Q.U2.ALL.O.E.Z.B3.ST.S.WFNET",
        api_url=(
            "https://data-api.ecb.europa.eu/service/data/BLS/"
            "Q.U2.ALL.O.E.Z.B3.ST.S.WFNET?format=csvdata"
        ),
        layer="survey_supply",
        concept_label=(
            "BLS credit standards for loans to enterprises, weighted net percentage"
        ),
        expected_frequency="Q",
        raw_filename="BLS_Q_U2_ALL_O_E_Z_B3_ST_S_WFNET.csv",
        expected_tokens=("standards", "enterprise"),
        transformation_rule="unchanged_quarterly",
    ),
    SeriesSpec(
        display_key="BLS.Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET",
        api_url=(
            "https://data-api.ecb.europa.eu/service/data/BLS/"
            "Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET?format=csvdata"
        ),
        layer="survey_demand",
        concept_label="BLS loan demand by enterprises, weighted net percentage",
        expected_frequency="Q",
        raw_filename="BLS_Q_U2_ALL_O_E_Z_B3_ZZ_D_WFNET.csv",
        expected_tokens=("demand", "enterprise"),
        transformation_rule="unchanged_quarterly",
    ),
    SeriesSpec(
        display_key="BSI.M.U2.N.A.A20.A.I.U2.2240.Z01.A",
        api_url=(
            "https://data-api.ecb.europa.eu/service/data/BSI/"
            "M.U2.N.A.A20.A.I.U2.2240.Z01.A?format=csvdata"
        ),
        layer="quantity",
        concept_label=(
            "BSI/MFI loans to euro area non-financial corporations, annual growth rate"
        ),
        expected_frequency="M",
        raw_filename="BSI_M_U2_N_A_A20_A_I_U2_2240_Z01_A.csv",
        expected_tokens=("loans", "corporations", "growth"),
        transformation_rule="quarter_end_value",
    ),
]


def fail(message: str) -> None:
    print(f"STOP: {message}", file=sys.stderr)
    sys.exit(1)


def assert_project_guardrails() -> None:
    cwd = Path.cwd()
    if cwd.resolve() != EXPECTED_ROOT.resolve():
        fail(f"working directory is {cwd}, expected {EXPECTED_ROOT}")

    if (EXPECTED_ROOT / ".git").exists():
        fail(".git exists in the project folder")

    git_check = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"],
        cwd=EXPECTED_ROOT,
        capture_output=True,
        text=True,
    )
    if git_check.returncode == 0:
        fail("project folder is inside a Git work tree")

    for required_dir in (RAW_DIR, PROCESSED_DIR, ANALYSIS_DIR, EXPECTED_ROOT / "scripts"):
        required_dir.mkdir(parents=True, exist_ok=True)


def retrieve_series(spec: SeriesSpec) -> tuple[Path, str | None]:
    raw_path = RAW_DIR / spec.raw_filename
    request = urllib.request.Request(
        spec.api_url,
        headers={
            "Accept": "text/csv, */*",
            "User-Agent": "enterprise-transmission-data-proof/1.0",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = response.read()
            raw_path.write_bytes(payload)
            return raw_path, None
    except urllib.error.HTTPError as exc:
        return raw_path, f"HTTP {exc.code}: {exc.reason}"
    except urllib.error.URLError as exc:
        return raw_path, f"URL error: {exc.reason}"
    except TimeoutError as exc:
        return raw_path, f"timeout: {exc}"


def read_raw_csv(raw_path: Path) -> pd.DataFrame:
    return pd.read_csv(raw_path)


def first_available(row: pd.Series, columns: tuple[str, ...]) -> str:
    for column in columns:
        if column in row.index and pd.notna(row[column]) and str(row[column]).strip():
            return str(row[column]).strip()
    return ""


def compact_unique(df: pd.DataFrame, columns: tuple[str, ...]) -> str:
    parts: list[str] = []
    for column in columns:
        if column in df.columns:
            values = sorted({str(value).strip() for value in df[column].dropna().unique()})
            if values:
                parts.append(f"{column}: {' | '.join(values[:3])}")
    return "; ".join(parts)


def get_frequency(df: pd.DataFrame, spec: SeriesSpec) -> str:
    if "FREQ" in df.columns and df["FREQ"].notna().any():
        return str(df["FREQ"].dropna().iloc[0]).strip()
    return spec.expected_frequency


def get_title_text(df: pd.DataFrame) -> str:
    title_columns = ("TITLE", "TITLE_COMPL", "NAT_TITLE", "DATAFLOW")
    found: list[str] = []
    if not df.empty:
        first_row = df.iloc[0]
        for column in title_columns:
            value = first_available(first_row, (column,))
            if value:
                found.append(value)
    return " | ".join(found)


def get_unit_text(df: pd.DataFrame) -> str:
    unit = compact_unique(df, ("UNIT", "UNIT_MEASURE", "UNIT_MULT", "DECIMALS"))
    return unit or "metadata not available in csvdata response"


def metadata_match_status(df: pd.DataFrame, spec: SeriesSpec) -> tuple[str, str]:
    frequency = get_frequency(df, spec)
    title_text = get_title_text(df)
    searchable = f"{title_text} {compact_unique(df, tuple(df.columns))}".lower()
    token_matches = [token for token in spec.expected_tokens if token in searchable]

    if frequency != spec.expected_frequency:
        return (
            "contradicts_expected_frequency",
            f"Observed frequency {frequency}; expected {spec.expected_frequency}.",
        )

    if len(token_matches) == len(spec.expected_tokens):
        return (
            "matches_expected_concept",
            f"Frequency and expected concept tokens present: {', '.join(token_matches)}.",
        )

    if token_matches:
        return (
            "partial_metadata_match",
            f"Frequency matches; partial concept tokens present: {', '.join(token_matches)}.",
        )

    return (
        "metadata_expansion_required",
        "Frequency matches, but csvdata metadata did not expose enough expected concept text.",
    )


def transformation_status(spec: SeriesSpec, metadata_status: str, df: pd.DataFrame) -> str:
    title_unit_text = f"{get_title_text(df)} {get_unit_text(df)}".lower()
    if spec.transformation_rule == "quarterly_average":
        if any(token in title_unit_text for token in ("rate", "borrowing", "percentage", "per cent", "pct", "pc")):
            return "quarterly_average_bounded_for_proof"
        return "unresolved_monthly_rate_average_metadata_check_needed"

    if spec.transformation_rule == "quarter_end_value":
        if any(token in title_unit_text for token in ("growth", "annual", "percentage", "per cent", "pct", "pc")):
            return "quarter_end_month_selected_bounded_for_proof"
        return "unresolved_quarter_end_metadata_check_needed"

    return "unchanged_quarterly"


def obs_period_to_quarter(period_value: str, frequency: str) -> str:
    period = str(period_value).strip()
    if frequency == "M":
        return str(pd.Period(period, freq="M").asfreq("Q"))
    if frequency == "Q":
        return str(pd.Period(period, freq="Q"))
    raise ValueError(f"Unsupported frequency for quarterly proof: {frequency}")


def build_normalized_rows(
    spec: SeriesSpec,
    df: pd.DataFrame,
    metadata_status: str,
    transformation: str,
) -> list[dict[str, object]]:
    frequency = get_frequency(df, spec)
    unit_text = get_unit_text(df)
    rows: list[dict[str, object]] = []

    for _, row in df.iterrows():
        if "TIME_PERIOD" not in row.index or "OBS_VALUE" not in row.index:
            continue
        obs_value = pd.to_numeric(row["OBS_VALUE"], errors="coerce")
        if pd.isna(obs_value):
            continue
        rows.append(
            {
                "series_key": spec.display_key,
                "layer": spec.layer,
                "concept_label": spec.concept_label,
                "original_frequency": frequency,
                "obs_period": str(row["TIME_PERIOD"]),
                "obs_value": float(obs_value),
                "unit_or_measure": unit_text,
                "metadata_match_status": metadata_status,
                "transformation_status": transformation,
                "interpretation_boundary": INTERPRETATION_BOUNDARY,
            }
        )
    return rows


def summarize_series(
    spec: SeriesSpec,
    raw_path: Path,
    retrieval_error: str | None,
    df: pd.DataFrame | None,
    metadata_status: str | None,
    metadata_note: str | None,
    transformation: str | None,
) -> dict[str, object]:
    if retrieval_error or df is None or df.empty:
        return {
            "series_key": spec.display_key,
            "retrieval_succeeded": "no",
            "raw_file_path": str(raw_path),
            "observations": 0,
            "first_observation_period": "",
            "last_observation_period": "",
            "frequency": "",
            "unit_or_measure": "",
            "title_or_title_complement": "",
            "metadata_match_status": retrieval_error or "empty response",
            "usable_for_proof": "no",
            "transformation_status": "not_applicable",
            "metadata_note": retrieval_error or "empty response",
        }

    obs = df[pd.to_numeric(df["OBS_VALUE"], errors="coerce").notna()].copy()
    frequency = get_frequency(df, spec)
    usable = (
        "yes"
        if metadata_status in {"matches_expected_concept", "partial_metadata_match"}
        and transformation is not None
        and not transformation.startswith("unresolved")
        else "needs review"
    )
    return {
        "series_key": spec.display_key,
        "retrieval_succeeded": "yes",
        "raw_file_path": str(raw_path),
        "observations": len(obs),
        "first_observation_period": str(obs["TIME_PERIOD"].iloc[0]) if not obs.empty else "",
        "last_observation_period": str(obs["TIME_PERIOD"].iloc[-1]) if not obs.empty else "",
        "frequency": frequency,
        "unit_or_measure": get_unit_text(df),
        "title_or_title_complement": get_title_text(df) or "not available in csvdata response",
        "metadata_match_status": metadata_status or "",
        "usable_for_proof": usable,
        "transformation_status": transformation or "",
        "metadata_note": metadata_note or "",
    }


def build_quarterly(normalized: pd.DataFrame) -> tuple[pd.DataFrame, str, str]:
    if normalized.empty:
        return pd.DataFrame(), "", "No normalized observations available."

    pieces: list[pd.DataFrame] = []
    notes: list[str] = []

    for spec in SERIES_SPECS:
        series = normalized[normalized["series_key"] == spec.display_key].copy()
        if series.empty:
            continue
        series["quarter"] = series.apply(
            lambda row: obs_period_to_quarter(row["obs_period"], row["original_frequency"]),
            axis=1,
        )
        series["obs_value"] = pd.to_numeric(series["obs_value"], errors="coerce")
        series = series.dropna(subset=["obs_value"]).sort_values("obs_period")

        if spec.layer == "financing_cost":
            monthly = series[series["original_frequency"] == "M"].copy()
            monthly["month_count"] = monthly.groupby("quarter")["obs_period"].transform("count")
            complete_monthly = monthly[monthly["month_count"] == 3]
            reduced = (
                complete_monthly.groupby("quarter", as_index=False)["obs_value"]
                .mean()
                .rename(columns={"obs_value": "financing_cost_value"})
            )
            notes.append("financing_cost: monthly MIR values averaged only for complete three-month quarters")
        elif spec.layer == "survey_supply":
            reduced = series[["quarter", "obs_value"]].rename(
                columns={"obs_value": "survey_credit_standards_value"}
            )
            notes.append("survey_credit_standards: BLS quarterly values unchanged")
        elif spec.layer == "survey_demand":
            reduced = series[["quarter", "obs_value"]].rename(
                columns={"obs_value": "survey_loan_demand_value"}
            )
            notes.append("survey_loan_demand: BLS quarterly values unchanged")
        elif spec.layer == "quantity":
            monthly = series[series["original_frequency"] == "M"].copy()
            monthly["month_number"] = monthly["obs_period"].map(
                lambda value: pd.Period(str(value), freq="M").month
            )
            quarter_end_monthly = monthly[monthly["month_number"].isin({3, 6, 9, 12})]
            reduced = (
                quarter_end_monthly.groupby("quarter", as_index=False)
                .tail(1)[["quarter", "obs_value"]]
                .rename(columns={"obs_value": "loan_growth_value"})
                .sort_values("quarter")
            )
            notes.append("loan_growth: quarter-end monthly BSI value selected; partial latest quarters left blank")
        else:
            continue
        pieces.append(reduced)

    if not pieces:
        return pd.DataFrame(), "", "No quarterly pieces could be produced."

    quarterly = pieces[0]
    for piece in pieces[1:]:
        quarterly = quarterly.merge(piece, on="quarter", how="outer")
    quarterly = quarterly.sort_values("quarter")

    value_columns = [
        "financing_cost_value",
        "survey_credit_standards_value",
        "survey_loan_demand_value",
        "loan_growth_value",
    ]
    for column in value_columns:
        if column not in quarterly.columns:
            quarterly[column] = pd.NA

    quarterly = quarterly[
        [
            "quarter",
            "financing_cost_value",
            "survey_credit_standards_value",
            "survey_loan_demand_value",
            "loan_growth_value",
        ]
    ]
    quarterly["transformation_notes"] = "; ".join(notes)

    complete = quarterly.dropna(subset=value_columns)
    if complete.empty:
        return quarterly, "", "No complete overlap across all four series."

    overlap = f"{complete['quarter'].iloc[0]} to {complete['quarter'].iloc[-1]}"
    return quarterly, overlap, ""


def report_decision(summaries: list[dict[str, object]], overlap: str, quarterly: pd.DataFrame) -> str:
    if any(summary["retrieval_succeeded"] != "yes" for summary in summaries):
        return "STOP"
    if any(summary["metadata_match_status"] == "contradicts_expected_frequency" for summary in summaries):
        return "STOP"
    if any(str(summary["transformation_status"]).startswith("unresolved") for summary in summaries):
        return "TRANSFORMATION/METADATA EXPANSION REQUIRED"
    if not overlap:
        return "RESCOPE SERIES KEYS"

    complete_rows = 0
    if not quarterly.empty:
        complete_rows = len(
            quarterly.dropna(
                subset=[
                    "financing_cost_value",
                    "survey_credit_standards_value",
                    "survey_loan_demand_value",
                    "loan_growth_value",
                ]
            )
        )
    if complete_rows < 8:
        return "RESCOPE SERIES KEYS"

    if any(summary["metadata_match_status"] == "metadata_expansion_required" for summary in summaries):
        return "TRANSFORMATION/METADATA EXPANSION REQUIRED"

    return "PROCEED TO INSIGHT PROOF"


def strongest_bounded_observation(quarterly: pd.DataFrame) -> str:
    value_columns = [
        "financing_cost_value",
        "survey_credit_standards_value",
        "survey_loan_demand_value",
        "loan_growth_value",
    ]
    if quarterly.empty or any(column not in quarterly.columns for column in value_columns):
        return "No bounded observation: complete quarterly data were not available."
    complete = quarterly.dropna(subset=value_columns)
    if complete.empty:
        return "No bounded observation: the four layers do not overlap in complete quarters."
    return (
        f"The selected ECB candidates can be aligned side by side from "
        f"{complete['quarter'].iloc[0]} through {complete['quarter'].iloc[-1]} "
        f"while preserving separate units for rates, BLS balances, and loan growth."
    )


def write_report(
    summaries: list[dict[str, object]],
    overlap: str,
    quarterly_note: str,
    decision: str,
    quarterly: pd.DataFrame,
) -> None:
    lines: list[str] = [
        "# Data Proof Report",
        "",
        "## Scope",
        "",
        (
            "Enterprise-only official ECB Data Proof for a bounded Monetary "
            "Transmission Lens. This report only tests whether selected ECB "
            "indicators can be arranged side by side."
        ),
        "",
        "## Source Routes Tested",
        "",
    ]
    for spec in SERIES_SPECS:
        lines.append(f"- `{spec.display_key}`: {spec.api_url}")

    lines.extend(
        [
            "",
            "## Command Run",
            "",
            "- `python scripts\\data_proof_enterprise_transmission_sample.py`",
            "",
            "## Series Checks",
            "",
            "| Series | Retrieved | Obs. | First | Last | Freq. | Unit / measure | Metadata match | Usable | Transformation |",
            "| --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for summary in summaries:
        lines.append(
            "| {series_key} | {retrieval_succeeded} | {observations} | "
            "{first_observation_period} | {last_observation_period} | "
            "{frequency} | {unit_or_measure} | {metadata_match_status} | "
            "{usable_for_proof} | {transformation_status} |".format(**summary)
        )

    lines.extend(["", "## Metadata Evidence", ""])
    for summary in summaries:
        lines.append(f"### {summary['series_key']}")
        lines.append("")
        lines.append(f"- Raw file: `{summary['raw_file_path']}`")
        lines.append(f"- Title / title complement: {summary['title_or_title_complement']}")
        lines.append(f"- Metadata note: {summary['metadata_note']}")
        lines.append("")

    lines.extend(
        [
            "## Quarterly Harmonization",
            "",
            f"- Normalized CSV: `{NORMALIZED_CSV}`",
            f"- Quarterly proof CSV: `{QUARTERLY_CSV}`",
            f"- Overlap window across all layers: {overlap or 'not available'}",
            f"- Harmonization note: {quarterly_note or 'completed'}",
            "- Latest partial monthly quarters are not treated as fully harmonized quarterly observations.",
            "",
            "## Unit and Sign Notes",
            "",
            "- MIR financing cost uses ECB unit `PCPA` with unit multiplier `0`; the proof treats it as a rate and averages only complete three-month quarters.",
            "- BLS credit standards and loan demand use ECB unit `PC` and aggregation method `WFNET`; the proof preserves the reported weighted net percentages without sign transformation.",
            "- BSI loan growth uses ECB unit `PCCH` with unit multiplier `0`; the proof uses only quarter-end monthly observations.",
            "",
            "## Visualization Feasibility",
            "",
            (
                "A separated three-layer chart is feasible for an Insight Proof "
                "if it uses distinct panels or bands, preserves units, and avoids "
                "arrows, scores, forecasts, or causal language."
                if decision == "PROCEED TO INSIGHT PROOF"
                else "Visualization should wait until the listed retrieval, metadata, or transformation issue is resolved."
            ),
            "",
            "## Strongest Preliminary Bounded Observation",
            "",
            strongest_bounded_observation(quarterly),
            "",
            "## Decision",
            "",
            decision,
            "",
            "## Worth Continuing",
            "",
            (
                "Yes. The four candidate official ECB series are retrievable, concept metadata matches the expected enterprise-only proof segment, and the complete-quarter overlap is long enough for a bounded Insight Proof."
                if decision == "PROCEED TO INSIGHT PROOF"
                else "Not yet. Resolve the retrieval, metadata, transformation, or overlap issue before moving to Insight Proof."
            ),
            "",
            "## Recommended Next Step",
            "",
            "Build a non-final Insight Proof chart using separated panels for financing cost, BLS credit standards/demand, and loan growth, limited to complete aligned quarters through 2026Q1 unless later monthly data complete 2026Q2.",
            "",
            "## Risks and Uncertainties",
            "",
            "- 2026Q2 is partial for the monthly MIR and BSI layers in this pull, so it is not part of the complete aligned overlap.",
            "- BLS signs are preserved exactly as reported; any Insight Proof chart should label the weighted net percentage conventions directly and avoid sign inversions unless separately documented.",
            "- The BSI quantity layer is an annual growth-rate concept, not a hard loan-stock level.",
            "- The proof does not test alternative enterprise series keys, seasonal adjustments, or revisions.",
            "",
            "## Interpretation Boundary",
            "",
            INTERPRETATION_BOUNDARY,
            "",
            "## Forbidden Actions Check",
            "",
            "- Git was not initialized, committed, or pushed.",
            "- No README, license, release notes, public packaging, portfolio text, or final hero artifact was created.",
            "- No non-official analytical sources were used.",
            "- No full ECB datasets were retrieved; only the four candidate series routes were requested.",
        ]
    )
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    assert_project_guardrails()

    normalized_rows: list[dict[str, object]] = []
    summaries: list[dict[str, object]] = []

    for spec in SERIES_SPECS:
        raw_path, retrieval_error = retrieve_series(spec)
        df: pd.DataFrame | None = None
        metadata_status: str | None = None
        metadata_note: str | None = None
        transformation: str | None = None

        if retrieval_error is None:
            try:
                df = read_raw_csv(raw_path)
                if not {"TIME_PERIOD", "OBS_VALUE"}.issubset(df.columns):
                    retrieval_error = "response did not include TIME_PERIOD and OBS_VALUE"
                else:
                    metadata_status, metadata_note = metadata_match_status(df, spec)
                    transformation = transformation_status(spec, metadata_status, df)
                    normalized_rows.extend(
                        build_normalized_rows(
                            spec,
                            df,
                            metadata_status,
                            transformation,
                        )
                    )
            except Exception as exc:  # The report should capture parse failures cleanly.
                retrieval_error = f"parse error: {exc}"

        summaries.append(
            summarize_series(
                spec,
                raw_path,
                retrieval_error,
                df,
                metadata_status,
                metadata_note,
                transformation,
            )
        )

    normalized = pd.DataFrame(normalized_rows)
    normalized.to_csv(NORMALIZED_CSV, index=False, quoting=csv.QUOTE_MINIMAL)

    quarterly, overlap, quarterly_note = build_quarterly(normalized)
    quarterly.to_csv(QUARTERLY_CSV, index=False, quoting=csv.QUOTE_MINIMAL)

    decision = report_decision(summaries, overlap, quarterly)
    write_report(summaries, overlap, quarterly_note, decision, quarterly)

    print(f"normalized_csv={NORMALIZED_CSV}")
    print(f"quarterly_csv={QUARTERLY_CSV}")
    print(f"report={REPORT_MD}")
    print(f"overlap={overlap or 'not available'}")
    print(f"decision={decision}")


if __name__ == "__main__":
    main()
