# Euro Area Monetary Transmission Lens

A compact side-by-side ECB lens comparing euro area enterprise financing costs, BLS survey balances, and NFC loan growth.

This is the third project in a small Euro Area Credit series. The first project compared selected loan-stock and financing-cost indicators; the second used ECB BLS data to separate demand and supply signals. This project adds a bounded enterprise transmission view.

![Euro Area Enterprise Transmission Lens](artifacts/euro_area_enterprise_transmission_lens.png)

## Bounded Insight

Post-2022, selected ECB indicators show a bounded side-by-side enterprise transmission configuration: financing costs sit well above pre-2022 lows, BLS standards are on the tighter side, enterprise demand has recovered from the 2023 trough, and NFC loan growth is positive but below its 2022 peak.

## Data Boundary

Data source: ECB MIR, BLS and BSI series via ECB Data API. The chart uses complete aligned quarters from 2003Q1 to 2026Q1.

## Interpretation Boundary

This is a side-by-side visual comparison only. It is not a causal estimate, forecast, investment signal, policy recommendation, credit-crisis diagnosis, transmission score, or stress score. BLS balances are survey measures; NFC loan growth is an annual growth rate.

## Files

- `artifacts/euro_area_enterprise_transmission_lens.png`
- `data/processed/euro_area_enterprise_transmission_lens.csv`
- `scripts/build_hero_artifact_enterprise_transmission_lens.py`

## Limitations

Only the four proven candidate ECB series are used. No alternative series keys, housing series, consumer series, or country/bank comparisons are included.
