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

INPUT_CSV = EXPECTED_ROOT / "data" / "processed" / "enterprise_transmission_lens_chart_data.csv"
FALLBACK_CSV = (
    EXPECTED_ROOT / "data" / "processed" / "enterprise_transmission_quarterly_sample.csv"
)
OUTPUT_CSV = (
    EXPECTED_ROOT / "data" / "processed" / "euro_area_enterprise_transmission_lens.csv"
)
OUTPUT_PNG = EXPECTED_ROOT / "artifacts" / "euro_area_enterprise_transmission_lens.png"
REPORT_PATH = EXPECTED_ROOT / "analysis" / "HERO_ARTIFACT_REPORT.md"

TITLE = "Euro Area Enterprise Transmission Lens"
SUBTITLE = (
    "Selected ECB indicators, complete aligned quarters 2003Q1-2026Q1. "
    "Side-by-side view only; no causal estimate."
)
TAKEAWAY = (
    "Post-2022: higher financing costs, tighter-side standards, demand recovery "
    "from 2023 weakness, and moderated NFC loan growth."
)
FOOTER = (
    "Sources: ECB MIR, BLS and BSI via ECB Data API. BLS balances are survey measures; "
    "loan growth is annual growth rate. No forecast, score or causal estimate."
)
INTERPRETATION_BOUNDARY = (
    "Side-by-side enterprise transmission lens only. No monetary policy causality, "
    "forecast, investment signal, policy recommendation, crisis claim, score, or ranking."
)

FINAL_COLUMNS = [
    "quarter",
    "quarter_start",
    "financing_cost_pcpa_rate",
    "bls_credit_standards_wfnet_pc",
    "bls_loan_demand_wfnet_pc",
    "nfc_loan_growth_pcch_annual_growth_rate",
    "financing_cost_unit",
    "bls_unit",
    "loan_growth_unit",
    "bls_credit_standards_sign",
    "bls_loan_demand_sign",
    "included_in_hero_artifact",
    "interpretation_boundary",
]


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

    if not INPUT_CSV.exists() and not FALLBACK_CSV.exists():
        fail(f"input CSV is missing: {INPUT_CSV}")

    for directory in (OUTPUT_CSV.parent, OUTPUT_PNG.parent, REPORT_PATH.parent):
        directory.mkdir(parents=True, exist_ok=True)


def source_input_path() -> Path:
    return INPUT_CSV if INPUT_CSV.exists() else FALLBACK_CSV


def load_hero_data() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    source_path = source_input_path()
    raw = pd.read_csv(source_path)

    if source_path == INPUT_CSV:
        rename_map = {
            "survey_credit_standards_wfnet_pc": "bls_credit_standards_wfnet_pc",
            "survey_loan_demand_wfnet_pc": "bls_loan_demand_wfnet_pc",
            "loan_growth_pcch_annual_growth_rate": "nfc_loan_growth_pcch_annual_growth_rate",
        }
        working = raw.rename(columns=rename_map).copy()
    else:
        rename_map = {
            "financing_cost_value": "financing_cost_pcpa_rate",
            "survey_credit_standards_value": "bls_credit_standards_wfnet_pc",
            "survey_loan_demand_value": "bls_loan_demand_wfnet_pc",
            "loan_growth_value": "nfc_loan_growth_pcch_annual_growth_rate",
        }
        working = raw.rename(columns=rename_map).copy()
        working = working.dropna(
            subset=[
                "financing_cost_pcpa_rate",
                "bls_credit_standards_wfnet_pc",
                "bls_loan_demand_wfnet_pc",
                "nfc_loan_growth_pcch_annual_growth_rate",
            ]
        )
        working["quarter_start"] = working["quarter"].map(
            lambda value: pd.Period(str(value), freq="Q").start_time.date().isoformat()
        )

    required = [
        "quarter",
        "quarter_start",
        "financing_cost_pcpa_rate",
        "bls_credit_standards_wfnet_pc",
        "bls_loan_demand_wfnet_pc",
        "nfc_loan_growth_pcch_annual_growth_rate",
    ]
    missing = [column for column in required if column not in working.columns]
    if missing:
        fail(f"input data is missing required columns: {', '.join(missing)}")

    hero = working[required].copy()
    hero["quarter_period"] = hero["quarter"].map(lambda value: pd.Period(str(value), freq="Q"))
    hero = hero.sort_values("quarter_period")

    numeric_columns = [
        "financing_cost_pcpa_rate",
        "bls_credit_standards_wfnet_pc",
        "bls_loan_demand_wfnet_pc",
        "nfc_loan_growth_pcch_annual_growth_rate",
    ]
    for column in numeric_columns:
        hero[column] = pd.to_numeric(hero[column], errors="coerce")
    hero = hero.dropna(subset=numeric_columns)

    if hero.empty:
        fail("complete aligned quarter filtering produced no rows")

    first_quarter = str(hero["quarter"].iloc[0])
    last_quarter = str(hero["quarter"].iloc[-1])
    if first_quarter != "2003Q1" or last_quarter != "2026Q1":
        fail(
            "complete aligned quarters differ from expected 2003Q1 to 2026Q1: "
            f"{first_quarter} to {last_quarter}"
        )

    if hero["quarter"].astype(str).eq("2026Q2").any():
        fail("partial 2026Q2 is included in hero data")

    if len(hero) != 93:
        fail(f"complete aligned quarter count differs from expected 93: {len(hero)}")

    hero = hero.drop(columns=["quarter_period"])
    hero["financing_cost_unit"] = "PCPA rate"
    hero["bls_unit"] = "weighted net percentage survey balance"
    hero["loan_growth_unit"] = "PCCH annual growth rate"
    hero["bls_credit_standards_sign"] = "positive = tighter standards"
    hero["bls_loan_demand_sign"] = "positive = stronger demand"
    hero["included_in_hero_artifact"] = True
    hero["interpretation_boundary"] = INTERPRETATION_BOUNDARY
    hero = hero[FINAL_COLUMNS]

    raw_has_2026q2 = bool(raw["quarter"].astype(str).eq("2026Q2").any()) if "quarter" in raw.columns else False
    evidence = {
        "source_path": str(source_path),
        "raw_rows": len(raw),
        "raw_columns": list(raw.columns),
        "raw_first_quarter": str(raw["quarter"].iloc[0]) if "quarter" in raw.columns and not raw.empty else "",
        "raw_last_quarter": str(raw["quarter"].iloc[-1]) if "quarter" in raw.columns and not raw.empty else "",
        "hero_rows": len(hero),
        "hero_columns": list(hero.columns),
        "hero_first_quarter": first_quarter,
        "hero_last_quarter": last_quarter,
        "raw_has_2026q2": raw_has_2026q2,
        "hero_excludes_2026q2": not bool(hero["quarter"].astype(str).eq("2026Q2").any()),
    }
    return raw, hero, evidence


def latest_values(hero: pd.DataFrame) -> dict[str, float | str]:
    latest = hero.iloc[-1]
    return {
        "quarter": str(latest["quarter"]),
        "financing_cost_pcpa_rate": float(latest["financing_cost_pcpa_rate"]),
        "bls_credit_standards_wfnet_pc": float(latest["bls_credit_standards_wfnet_pc"]),
        "bls_loan_demand_wfnet_pc": float(latest["bls_loan_demand_wfnet_pc"]),
        "nfc_loan_growth_pcch_annual_growth_rate": float(
            latest["nfc_loan_growth_pcch_annual_growth_rate"]
        ),
    }


def add_direct_label(
    ax: plt.Axes,
    x_value: pd.Timestamp,
    y_value: float,
    label: str,
    color: str,
    y_offset: int = 0,
) -> None:
    ax.scatter([x_value], [y_value], s=38, color=color, zorder=6)
    ax.annotate(
        label,
        xy=(x_value, y_value),
        xytext=(12, y_offset),
        textcoords="offset points",
        ha="left",
        va="center",
        fontsize=9.5,
        color=color,
        fontweight="bold",
        bbox={
            "boxstyle": "round,pad=0.25",
            "facecolor": "white",
            "edgecolor": color,
            "linewidth": 0.9,
        },
    )


def setup_axis(ax: plt.Axes, grid_color: str, spine_color: str) -> None:
    ax.grid(axis="y", color=grid_color, linewidth=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["bottom"].set_color(spine_color)
    ax.tick_params(colors="#2f3742")
    ax.margins(x=0)


def make_hero_png(hero: pd.DataFrame) -> None:
    dates = pd.to_datetime(hero["quarter_start"])
    latest_x = dates.iloc[-1]
    latest = latest_values(hero)

    colors = {
        "financing": "#1f6f8b",
        "standards": "#b2572d",
        "demand": "#247c5c",
        "loan_growth": "#535e6b",
        "zero": "#7f8790",
        "grid": "#d6dce2",
        "spine": "#9aa5b1",
        "title": "#111827",
        "body": "#4b5563",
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
        figsize=(15.5, 9.4),
        sharex=True,
        gridspec_kw={"height_ratios": [1.0, 1.18, 1.0]},
    )
    fig.patch.set_facecolor("white")

    fig.text(0.055, 0.972, TITLE, fontsize=23, fontweight="bold", color=colors["title"], ha="left")
    fig.text(0.055, 0.943, SUBTITLE, fontsize=11.2, color=colors["body"], ha="left")
    fig.text(0.055, 0.914, TAKEAWAY, fontsize=11.0, color="#26323f", ha="left", fontweight="bold")

    ax = axes[0]
    ax.plot(
        dates,
        hero["financing_cost_pcpa_rate"],
        color=colors["financing"],
        linewidth=2.35,
    )
    ax.set_title("1. Financing cost / rate", loc="left", fontweight="bold")
    ax.set_ylabel("PCPA rate")
    setup_axis(ax, colors["grid"], colors["spine"])
    add_direct_label(
        ax,
        latest_x,
        latest["financing_cost_pcpa_rate"],
        "2026Q1: 3.56",
        colors["financing"],
    )

    ax = axes[1]
    ax.axhline(0, color=colors["zero"], linewidth=1.05)
    ax.plot(
        dates,
        hero["bls_credit_standards_wfnet_pc"],
        color=colors["standards"],
        linewidth=2.05,
        label="Credit standards: positive = tighter",
    )
    ax.plot(
        dates,
        hero["bls_loan_demand_wfnet_pc"],
        color=colors["demand"],
        linewidth=2.05,
        label="Loan demand: positive = stronger",
    )
    ax.set_title("2. BLS enterprise survey balances", loc="left", fontweight="bold")
    ax.set_ylabel("Weighted net %")
    setup_axis(ax, colors["grid"], colors["spine"])
    ax.legend(loc="upper left", frameon=False, fontsize=9.5)
    add_direct_label(
        ax,
        latest_x,
        latest["bls_credit_standards_wfnet_pc"],
        "Standards 6.59",
        colors["standards"],
        y_offset=14,
    )
    add_direct_label(
        ax,
        latest_x,
        latest["bls_loan_demand_wfnet_pc"],
        "Demand 2.57",
        colors["demand"],
        y_offset=-16,
    )

    ax = axes[2]
    ax.axhline(0, color=colors["zero"], linewidth=1.05)
    ax.plot(
        dates,
        hero["nfc_loan_growth_pcch_annual_growth_rate"],
        color=colors["loan_growth"],
        linewidth=2.35,
    )
    ax.set_title("3. NFC loan growth", loc="left", fontweight="bold")
    ax.set_ylabel("PCCH annual growth rate")
    setup_axis(ax, colors["grid"], colors["spine"])
    add_direct_label(
        ax,
        latest_x,
        latest["nfc_loan_growth_pcch_annual_growth_rate"],
        "2026Q1: 3.18",
        colors["loan_growth"],
    )

    for ax in axes:
        ax.set_xlim(pd.Timestamp("2003-01-01"), pd.Timestamp("2026-10-01"))
        ax.yaxis.label.set_color("#111827")

    axes[-1].xaxis.set_major_locator(mdates.YearLocator(3))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[-1].set_xlabel("Complete aligned quarters")

    fig.text(0.055, 0.035, FOOTER, fontsize=8.8, color=colors["body"], ha="left")
    fig.subplots_adjust(left=0.115, right=0.90, top=0.875, bottom=0.105, hspace=0.38)
    fig.savefig(OUTPUT_PNG, dpi=190, facecolor="white")
    plt.close(fig)


def bounded_insight(hero: pd.DataFrame) -> tuple[str, str]:
    recent = hero[hero["quarter"] >= "2022Q1"].copy()
    latest = latest_values(hero)
    standards_peak = recent.loc[recent["bls_credit_standards_wfnet_pc"].idxmax()]
    demand_low = recent.loc[recent["bls_loan_demand_wfnet_pc"].idxmin()]
    loan_growth_peak = recent.loc[recent["nfc_loan_growth_pcch_annual_growth_rate"].idxmax()]

    insight = (
        "Post-2022, the selected ECB indicators show a bounded side-by-side "
        "configuration: financing costs sit well above the pre-2022 lows, BLS "
        "standards are on the tighter side, enterprise demand has recovered from "
        "the 2023 trough, and NFC loan growth is positive but below its 2022 peak."
    )
    evidence = (
        f"Within 2022Q1-2026Q1, standards peaked at {standards_peak['quarter']} "
        f"({standards_peak['bls_credit_standards_wfnet_pc']:.2f}), demand reached "
        f"its low at {demand_low['quarter']} ({demand_low['bls_loan_demand_wfnet_pc']:.2f}), "
        f"and NFC loan growth peaked at {loan_growth_peak['quarter']} "
        f"({loan_growth_peak['nfc_loan_growth_pcch_annual_growth_rate']:.2f}). "
        f"Latest complete-quarter values at {latest['quarter']}: financing cost "
        f"{latest['financing_cost_pcpa_rate']:.2f}, standards "
        f"{latest['bls_credit_standards_wfnet_pc']:.2f}, demand "
        f"{latest['bls_loan_demand_wfnet_pc']:.2f}, loan growth "
        f"{latest['nfc_loan_growth_pcch_annual_growth_rate']:.2f}."
    )
    return insight, evidence


def write_report(hero: pd.DataFrame, evidence: dict[str, object]) -> None:
    latest = latest_values(hero)
    insight, insight_evidence = bounded_insight(hero)

    lines = [
        "# Hero Artifact Report",
        "",
        "## Files Created",
        "",
        f"- Hero PNG: `{OUTPUT_PNG}`",
        f"- Supporting CSV: `{OUTPUT_CSV}`",
        f"- Builder script: `{EXPECTED_ROOT / 'scripts' / 'build_hero_artifact_enterprise_transmission_lens.py'}`",
        "",
        "## Data Used",
        "",
        f"- Input CSV: `{evidence['source_path']}`",
        f"- Input rows: {evidence['raw_rows']}",
        f"- Input columns: {', '.join(evidence['raw_columns'])}",
        f"- Input first quarter: {evidence['raw_first_quarter']}",
        f"- Input last quarter: {evidence['raw_last_quarter']}",
        f"- Complete aligned quarter count: {evidence['hero_rows']}",
        f"- Hero window: {evidence['hero_first_quarter']} to {evidence['hero_last_quarter']}",
        f"- 2026Q2 present in input: {'yes' if evidence['raw_has_2026q2'] else 'no'}",
        f"- 2026Q2 excluded from Hero CSV and PNG: {'yes' if evidence['hero_excludes_2026q2'] else 'no'}",
        "",
        "## Chart Design",
        "",
        (
            "Polished three-panel PNG with separated units: financing cost as PCPA "
            "rate, BLS standards and demand as weighted net percentage survey "
            "balances, and NFC loan growth as PCCH annual growth rate. Zero lines "
            "are shown for BLS balances and loan growth. BLS sign labels are kept "
            "visible, and direct 2026Q1 labels show financing cost 3.56, standards "
            "6.59, demand 2.57, and loan growth 3.18."
        ),
        "",
        "## Latest Complete-Quarter Values",
        "",
        f"- Quarter: {latest['quarter']}",
        f"- Financing cost: {latest['financing_cost_pcpa_rate']:.2f} PCPA rate",
        f"- BLS credit standards: {latest['bls_credit_standards_wfnet_pc']:.2f} weighted net percentage; positive = tighter",
        f"- BLS loan demand: {latest['bls_loan_demand_wfnet_pc']:.2f} weighted net percentage; positive = stronger",
        f"- NFC loan growth: {latest['nfc_loan_growth_pcch_annual_growth_rate']:.2f} PCCH annual growth rate",
        "",
        "## Strongest Bounded Insight",
        "",
        insight,
        "",
        "Supporting evidence: " + insight_evidence,
        "",
        "## Claim Boundaries",
        "",
        "- Side-by-side enterprise transmission lens only.",
        "- No monetary policy causality claim.",
        "- No forecast or investment signal.",
        "- No policy recommendation.",
        "- No credit-crisis diagnosis.",
        "- No transmission score, stress score, bank ranking, or country ranking.",
        "- BLS balances are survey measures, not hard lending quantities.",
        "- NFC loan growth is an annual growth rate, not a loan-stock level.",
        "",
        "## Completion Status",
        "",
        "Hero Artifact is complete.",
        "",
        "## Exact Next Supervisor Decision Needed",
        "",
        (
            "Approve the Hero Artifact for portfolio packaging, or request a visual "
            "revision before any public README, GitHub packaging, or release work."
        ),
        "",
        "## Forbidden Actions Check",
        "",
        "- Git was not initialized, committed, or pushed.",
        "- No README, license, release notes, public packaging, portfolio text, or GitHub files were created.",
        "- No new data were retrieved.",
        "- No housing, consumer, optional, or alternative series were added or tested.",
        "- No prior project files were merged.",
        "- No non-official analytical sources were used.",
        "- No environment files were opened or created.",
        "- No causality, forecast, investment, policy, crisis, score, ranking, or advice claim was made.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    assert_guardrails()
    _raw, hero, evidence = load_hero_data()
    hero.to_csv(OUTPUT_CSV, index=False)
    make_hero_png(hero)
    write_report(hero, evidence)

    latest = latest_values(hero)
    print(f"hero_png={OUTPUT_PNG}")
    print(f"supporting_csv={OUTPUT_CSV}")
    print(f"report={REPORT_PATH}")
    print(f"rows={len(hero)}")
    print(f"window={hero['quarter'].iloc[0]} to {hero['quarter'].iloc[-1]}")
    print(f"has_2026Q2={bool(hero['quarter'].astype(str).eq('2026Q2').any())}")
    print(f"latest={latest}")
    print("decision=HERO ARTIFACT COMPLETE")


if __name__ == "__main__":
    main()
