# Euro Area Monetary Transmission Lens

Compact source-bounded ECB enterprise transmission lens comparing euro area enterprise financing costs, BLS survey balances, and NFC loan growth.

This is the third project in the Euro Area Credit Conditions mini-series. It places cost, survey-supply, survey-demand, and quantity-growth indicators side by side.

## Project question

How do selected ECB enterprise credit indicators line up after the post-2022 monetary tightening period?

## Main artifact

![Euro Area Enterprise Transmission Lens](artifacts/euro_area_enterprise_transmission_lens.png)

## Bounded insight

Post-2022, selected ECB indicators show a bounded side-by-side enterprise transmission configuration: financing costs sit well above pre-2022 lows, BLS standards are on the tighter side, enterprise demand has recovered from the 2023 trough, and NFC loan growth is positive but below its 2022 peak.

This is a descriptive side-by-side reading, not a causal estimate or transmission score.

## Data and source boundary

Data source: ECB MIR, BLS, and BSI series via ECB Data API.

The chart uses complete aligned quarters from 2003Q1 to 2026Q1.

BLS balances are survey measures. NFC loan growth is an annual growth rate. Financing costs are selected ECB interest-rate indicators.

## Series position

- Project 1: Credit Pulse Card - selected loan-stock and financing-cost indicators.
- Project 2: Demand-Supply Lens - BLS survey balances for credit standards and loan demand.
- Project 3: Monetary Transmission Lens - enterprise costs, survey balances, and NFC loan growth in one view.

## Files

- `artifacts/euro_area_enterprise_transmission_lens.png` - main visual artifact
- `data/processed/euro_area_enterprise_transmission_lens.csv` - values used in the lens
- `scripts/build_hero_artifact_enterprise_transmission_lens.py` - artifact build script

## Limitations

This artifact is not a causal estimate, forecast, investment signal, policy recommendation, credit-crisis diagnosis, transmission score, or stress score.

Only the four proven candidate ECB series are used. No alternative series keys, housing series, consumer series, or country/bank comparisons are included.