from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd


EXPECTED_ROOT = Path(
    r"C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens"
)

INPUT_CSV = EXPECTED_ROOT / "data" / "processed" / "enterprise_transmission_quarterly_sample.csv"
CHART_DATA_CSV = (
    EXPECTED_ROOT / "data" / "processed" / "enterprise_transmission_lens_chart_data.csv"
)
PNG_PATH = EXPECTED_ROOT / "artifacts" / "insight_proof_enterprise_transmission_lens.png"
REPORT_PATH = EXPECTED_ROOT / "analysis" / "INSIGHT_PROOF_REPORT.md"

VALUE_COLUMNS = [
    "financing_cost_value",
    "survey_credit_standards_value",
    "survey_loan_demand_value",
    "loan_growth_value",
]

TITLE = "Euro Area Enterprise Transmission Lens - Insight Proof"
SUBTITLE = (
    "Selected ECB indicators, complete aligned quarters 2003Q1-2026Q1. "
    "Side-by-side view only; no causal estimate."
)
INTERPRETATION_BOUNDARY = (
    "This proof is a side-by-side visual comparison of selected ECB indicators. "
    "It does not estimate causality, forecast credit growth, diagnose a credit "
    "crisis, create a transmission or stress score, or imply investment or "
    "policy advice."
)


def fail(message: str) -> None:
    print(f"STOP: {message}", file=sys.stderr)
    sys.exit(1)


def assert_guardrails() -> None:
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

    if not INPUT_CSV.exists():
        fail(f"input CSV is missing: {INPUT_CSV}")

    for directory in (CHART_DATA_CSV.parent, PNG_PATH.parent, REPORT_PATH.parent):
        directory.mkdir(parents=True, exist_ok=True)


def quarter_to_timestamp(quarter: str) -> pd.Timestamp:
    return pd.Period(str(quarter), freq="Q").start_time


def load_complete_chart_data() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    raw = pd.read_csv(INPUT_CSV)
    missing = [column for column in ["quarter", *VALUE_COLUMNS] if column not in raw.columns]
    if missing:
        fail(f"input CSV is missing required columns: {', '.join(missing)}")

    complete = raw.dropna(subset=VALUE_COLUMNS).copy()
    complete["quarter_period"] = complete["quarter"].map(lambda value: pd.Period(str(value), freq="Q"))
    complete = complete.sort_values("quarter_period")

    if complete.empty:
        fail("no complete aligned quarters are available")

    first_complete = str(complete["quarter"].iloc[0])
    last_complete = str(complete["quarter"].iloc[-1])
    if first_complete != "2003Q1" or last_complete != "2026Q1":
        fail(
            "complete aligned quarters differ from expected 2003Q1 to 2026Q1: "
            f"{first_complete} to {last_complete}"
        )

    if (complete["quarter"] == "2026Q2").any():
        fail("partial 2026Q2 is included in complete chart data")

    if len(complete) < 90:
        fail(f"aligned quarters are fewer than expected: {len(complete)}")

    chart = pd.DataFrame(
        {
            "quarter": complete["quarter"].astype(str),
            "quarter_start": complete["quarter_period"].map(lambda period: period.start_time.date().isoformat()),
            "financing_cost_pcpa_rate": complete["financing_cost_value"].astype(float),
            "survey_credit_standards_wfnet_pc": complete["survey_credit_standards_value"].astype(float),
            "survey_loan_demand_wfnet_pc": complete["survey_loan_demand_value"].astype(float),
            "loan_growth_pcch_annual_growth_rate": complete["loan_growth_value"].astype(float),
            "is_latest_complete_quarter": complete["quarter"].astype(str).eq("2026Q1"),
            "interpretation_boundary": INTERPRETATION_BOUNDARY,
        }
    )

    input_has_2026q2 = bool(raw["quarter"].astype(str).eq("2026Q2").any())
    chart_excludes_2026q2 = not bool(chart["quarter"].eq("2026Q2").any())
    if input_has_2026q2 and not chart_excludes_2026q2:
        fail("2026Q2 partial data was not excluded")

    evidence = {
        "input_rows": len(raw),
        "input_columns": list(raw.columns),
        "input_first_quarter": str(raw["quarter"].iloc[0]),
        "input_last_quarter": str(raw["quarter"].iloc[-1]),
        "complete_rows": len(chart),
        "complete_first_quarter": first_complete,
        "complete_last_quarter": last_complete,
        "input_has_2026q2": input_has_2026q2,
        "chart_excludes_2026q2": chart_excludes_2026q2,
    }
    return raw, chart, evidence


def latest_values(chart: pd.DataFrame) -> dict[str, float | str]:
    latest = chart.iloc[-1]
    return {
        "quarter": str(latest["quarter"]),
        "financing_cost_pcpa_rate": float(latest["financing_cost_pcpa_rate"]),
        "survey_credit_standards_wfnet_pc": float(latest["survey_credit_standards_wfnet_pc"]),
        "survey_loan_demand_wfnet_pc": float(latest["survey_loan_demand_wfnet_pc"]),
        "loan_growth_pcch_annual_growth_rate": float(
            latest["loan_growth_pcch_annual_growth_rate"]
        ),
    }


def format_value(value: float, suffix: str = "") -> str:
    return f"{value:.2f}{suffix}"


def add_latest_label(
    ax: plt.Axes,
    x_value: pd.Timestamp,
    y_value: float,
    label: str,
    color: str,
    y_offset: int = 0,
) -> None:
    ax.scatter([x_value], [y_value], s=32, color=color, zorder=5)
    ax.annotate(
        label,
        xy=(x_value, y_value),
        xytext=(10, y_offset),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9,
        color=color,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "edgecolor": color, "linewidth": 0.8},
    )


def make_chart(chart: pd.DataFrame) -> None:
    dates = pd.to_datetime(chart["quarter_start"])
    latest_x = dates.iloc[-1]
    latest = latest_values(chart)

    colors = {
        "financing": "#2f6f8f",
        "standards": "#b85c38",
        "demand": "#2f7f5f",
        "loan_growth": "#5b6470",
        "zero": "#7a7f86",
        "grid": "#d9dde2",
    }

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.titlesize": 12,
            "axes.labelsize": 10,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
        }
    )

    fig, axes = plt.subplots(
        3,
        1,
        figsize=(13.5, 9.2),
        sharex=True,
        gridspec_kw={"height_ratios": [1.0, 1.15, 1.0], "hspace": 0.22},
    )
    fig.patch.set_facecolor("white")

    fig.suptitle(TITLE, fontsize=18, x=0.06, y=0.985, ha="left", fontweight="bold")
    fig.text(0.06, 0.952, SUBTITLE, fontsize=10.5, ha="left", color="#4f5965")

    ax = axes[0]
    ax.plot(
        dates,
        chart["financing_cost_pcpa_rate"],
        color=colors["financing"],
        linewidth=2.1,
    )
    ax.set_title("Panel 1 - Financing cost / rate", loc="left", fontweight="bold")
    ax.set_ylabel("PCPA rate")
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    add_latest_label(
        ax,
        latest_x,
        latest["financing_cost_pcpa_rate"],
        f"2026Q1: {format_value(latest['financing_cost_pcpa_rate'])}",
        colors["financing"],
    )

    ax = axes[1]
    ax.axhline(0, color=colors["zero"], linewidth=1.0)
    ax.plot(
        dates,
        chart["survey_credit_standards_wfnet_pc"],
        color=colors["standards"],
        linewidth=1.9,
        label="Credit standards: positive = tighter",
    )
    ax.plot(
        dates,
        chart["survey_loan_demand_wfnet_pc"],
        color=colors["demand"],
        linewidth=1.9,
        label="Loan demand: positive = stronger",
    )
    ax.set_title("Panel 2 - BLS enterprise survey balances", loc="left", fontweight="bold")
    ax.set_ylabel("Weighted net %")
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    ax.legend(loc="upper left", frameon=False, ncols=1, fontsize=9)
    add_latest_label(
        ax,
        latest_x,
        latest["survey_credit_standards_wfnet_pc"],
        f"Standards {format_value(latest['survey_credit_standards_wfnet_pc'])}",
        colors["standards"],
        y_offset=12,
    )
    add_latest_label(
        ax,
        latest_x,
        latest["survey_loan_demand_wfnet_pc"],
        f"Demand {format_value(latest['survey_loan_demand_wfnet_pc'])}",
        colors["demand"],
        y_offset=-14,
    )

    ax = axes[2]
    ax.axhline(0, color=colors["zero"], linewidth=1.0)
    ax.plot(
        dates,
        chart["loan_growth_pcch_annual_growth_rate"],
        color=colors["loan_growth"],
        linewidth=2.1,
    )
    ax.set_title("Panel 3 - NFC loan growth", loc="left", fontweight="bold")
    ax.set_ylabel("PCCH annual growth")
    ax.grid(axis="y", color=colors["grid"], linewidth=0.8)
    add_latest_label(
        ax,
        latest_x,
        latest["loan_growth_pcch_annual_growth_rate"],
        f"2026Q1: {format_value(latest['loan_growth_pcch_annual_growth_rate'])}",
        colors["loan_growth"],
    )

    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#9aa2ad")
        ax.spines["bottom"].set_color("#9aa2ad")
        ax.tick_params(colors="#30363d")
        ax.margins(x=0)

    x_min = pd.Timestamp("2003-01-01")
    x_max = pd.Timestamp("2026-10-01")
    axes[-1].set_xlim(x_min, x_max)
    axes[-1].xaxis.set_major_locator(mdates.YearLocator(3))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].set_xlabel("Complete aligned quarters")

    fig.text(
        0.06,
        0.025,
        "Sources: ECB Data API candidate series from Data Proof. BLS balances are survey measures, not lending quantities. "
        "No arrows, score, forecast, investment signal, or causal estimate.",
        fontsize=8.5,
        color="#59636f",
    )
    fig.subplots_adjust(left=0.12, right=0.90, top=0.88, bottom=0.10, hspace=0.34)
    fig.savefig(PNG_PATH, dpi=180, facecolor="white")
    plt.close(fig)


def build_bounded_insight(chart: pd.DataFrame) -> dict[str, str]:
    recent = chart[chart["quarter"] >= "2022Q1"].copy()
    latest = latest_values(chart)
    demand_min = recent.loc[recent["survey_loan_demand_wfnet_pc"].idxmin()]
    standards_peak = recent.loc[recent["survey_credit_standards_wfnet_pc"].idxmax()]
    loan_growth_peak = recent.loc[recent["loan_growth_pcch_annual_growth_rate"].idxmax()]

    strongest = (
        "The separated panels show a readable post-2022 configuration: financing "
        "costs moved into a much higher range, BLS standards remained mostly on "
        "the tightening side, loan demand weakened sharply in 2023 before turning "
        "modestly positive, and NFC loan growth moderated after its 2022 peak. "
        "That is useful as a bounded visual comparison, not as evidence of a "
        "causal chain."
    )
    evidence = (
        f"Within 2022Q1-2026Q1, BLS demand reached its low at {demand_min['quarter']} "
        f"({demand_min['survey_loan_demand_wfnet_pc']:.2f}), BLS standards peaked "
        f"at {standards_peak['quarter']} ({standards_peak['survey_credit_standards_wfnet_pc']:.2f}), "
        f"and NFC loan growth peaked at {loan_growth_peak['quarter']} "
        f"({loan_growth_peak['loan_growth_pcch_annual_growth_rate']:.2f}). "
        f"Latest complete-quarter values at {latest['quarter']}: financing cost "
        f"{latest['financing_cost_pcpa_rate']:.2f}, standards "
        f"{latest['survey_credit_standards_wfnet_pc']:.2f}, demand "
        f"{latest['survey_loan_demand_wfnet_pc']:.2f}, loan growth "
        f"{latest['loan_growth_pcch_annual_growth_rate']:.2f}."
    )
    return {"strongest": strongest, "evidence": evidence}


def write_report(
    raw: pd.DataFrame,
    chart: pd.DataFrame,
    evidence: dict[str, object],
) -> str:
    latest = latest_values(chart)
    insight = build_bounded_insight(chart)
    decision = "PROCEED TO HERO ARTIFACT"

    lines = [
        "# Insight Proof Report",
        "",
        "## Scope",
        "",
        (
            "Enterprise-only Insight Proof using the completed official ECB Data "
            "Proof sample. This is not a final Hero Artifact or public release."
        ),
        "",
        "## Command Run",
        "",
        "- `python scripts\\insight_proof_enterprise_transmission_lens.py`",
        "",
        "## Data Loaded Evidence",
        "",
        f"- Input CSV: `{INPUT_CSV}`",
        f"- Input rows: {evidence['input_rows']}",
        f"- Input columns: {', '.join(evidence['input_columns'])}",
        f"- Input first quarter: {evidence['input_first_quarter']}",
        f"- Input last quarter: {evidence['input_last_quarter']}",
        f"- Complete aligned quarters: {evidence['complete_rows']}",
        f"- Complete aligned window: {evidence['complete_first_quarter']} to {evidence['complete_last_quarter']}",
        f"- 2026Q2 present in input: {'yes' if evidence['input_has_2026q2'] else 'no'}",
        f"- 2026Q2 excluded from chart data: {'yes' if evidence['chart_excludes_2026q2'] else 'no'}",
        "",
        "## Latest Complete-Quarter Values",
        "",
        f"- Quarter: {latest['quarter']}",
        f"- Financing cost / rate: {latest['financing_cost_pcpa_rate']:.2f} PCPA",
        f"- BLS credit standards: {latest['survey_credit_standards_wfnet_pc']:.2f} weighted net percentage; positive = tighter standards",
        f"- BLS loan demand: {latest['survey_loan_demand_wfnet_pc']:.2f} weighted net percentage; positive = stronger demand",
        f"- NFC loan growth: {latest['loan_growth_pcch_annual_growth_rate']:.2f} PCCH annual growth rate",
        "",
        "## Outputs",
        "",
        f"- Chart-ready CSV: `{CHART_DATA_CSV}`",
        f"- Exploratory PNG: `{PNG_PATH}`",
        "",
        "## Chart Design",
        "",
        (
            "Three vertically separated panels: financing cost/rate, BLS survey "
            "balances for standards and demand, and NFC loan growth. Units are "
            "kept separate. Zero lines are shown for BLS balances and loan growth. "
            "Latest 2026Q1 labels are shown directly on each panel. No arrows, "
            "combined index, score, or causal language are used."
        ),
        "",
        "## Insight Questions",
        "",
        "### Does the separated-panel chart show a meaningful pattern beyond a low-value table?",
        "",
        (
            "Yes. The panels make the timing and contrast across rates, survey "
            "balances, and loan growth readable without forcing the units into a "
            "single index."
        ),
        "",
        "### Is the side-by-side pattern strong enough for a Hero Artifact?",
        "",
        (
            "Yes, with careful language. The visual has enough structure to support "
            "a compact Hero Artifact, provided the final version remains separated "
            "by layer and avoids causal arrows or scoring."
        ),
        "",
        "### What is the strongest bounded insight?",
        "",
        insight["strongest"],
        "",
        "Supporting evidence: " + insight["evidence"],
        "",
        "### What wording is safe and still useful?",
        "",
        (
            "Safe wording: Selected ECB indicators form a side-by-side enterprise "
            "transmission lens. The post-2022 panels are consistent with "
            "transmission pressure, while preserving rates, survey balances, and "
            "loan growth as separate measures."
        ),
        "",
        "### What must not be claimed?",
        "",
        (
            "Do not claim monetary policy causality, forecast credit growth, "
            "diagnose a credit crisis, create a transmission or stress score, "
            "rank countries or banks, or imply investment or policy advice."
        ),
        "",
        "### What visual design should become the Hero Artifact?",
        "",
        (
            "Use a compact three-band design with the same separated structure, "
            "clear unit labels, direct 2026Q1 labels, restrained source notes, and "
            "a short bounded takeaway. Keep 2026Q2 out unless monthly MIR and BSI "
            "data complete the quarter."
        ),
        "",
        "## Decision",
        "",
        decision,
        "",
        "## Risks and Uncertainties",
        "",
        "- This chart uses only the four Data Proof candidate series; no alternative ECB keys were tested.",
        "- 2026Q2 is excluded because it is partial for the monthly-transformed layers in the current sample.",
        "- BLS survey balances are not hard lending quantities and remain in their reported weighted net percentage units.",
        "- The BSI quantity layer is annual growth rate, not a loan-stock level.",
        "",
        "## Forbidden Actions Check",
        "",
        "- Git was not initialized, committed, or pushed.",
        "- No README, license, release notes, public packaging, portfolio text, or final Hero Artifact file name was created.",
        "- No new data were retrieved.",
        "- No housing, consumer, alternative series, non-official sources, prior project files, or environment files were used.",
        "- No causality claim, forecast, investment signal, policy recommendation, crisis claim, score, ranking, or country/bank comparison was created.",
        "",
        "## Interpretation Boundary",
        "",
        INTERPRETATION_BOUNDARY,
    ]

    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return decision


def main() -> None:
    assert_guardrails()
    raw, chart, evidence = load_complete_chart_data()
    chart.to_csv(CHART_DATA_CSV, index=False)
    make_chart(chart)
    decision = write_report(raw, chart, evidence)

    latest = latest_values(chart)
    print(f"chart_data={CHART_DATA_CSV}")
    print(f"png={PNG_PATH}")
    print(f"report={REPORT_PATH}")
    print(f"complete_rows={len(chart)}")
    print(f"complete_window={chart['quarter'].iloc[0]} to {chart['quarter'].iloc[-1]}")
    print(f"latest={latest}")
    print(f"decision={decision}")


if __name__ == "__main__":
    main()
