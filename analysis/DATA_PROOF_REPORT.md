# Data Proof Report

## Scope

Enterprise-only official ECB Data Proof for a bounded Monetary Transmission Lens. This report only tests whether selected ECB indicators can be arranged side by side.

## Source Routes Tested

- `MIR.M.U2.B.A2I.AM.R.A.2240.EUR.N`: https://data-api.ecb.europa.eu/service/data/MIR/M.U2.B.A2I.AM.R.A.2240.EUR.N?format=csvdata
- `BLS.Q.U2.ALL.O.E.Z.B3.ST.S.WFNET`: https://data-api.ecb.europa.eu/service/data/BLS/Q.U2.ALL.O.E.Z.B3.ST.S.WFNET?format=csvdata
- `BLS.Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET`: https://data-api.ecb.europa.eu/service/data/BLS/Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET?format=csvdata
- `BSI.M.U2.N.A.A20.A.I.U2.2240.Z01.A`: https://data-api.ecb.europa.eu/service/data/BSI/M.U2.N.A.A20.A.I.U2.2240.Z01.A?format=csvdata

## Command Run

- `python scripts\data_proof_enterprise_transmission_sample.py`

## Series Checks

| Series | Retrieved | Obs. | First | Last | Freq. | Unit / measure | Metadata match | Usable | Transformation |
| --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| MIR.M.U2.B.A2I.AM.R.A.2240.EUR.N | yes | 281 | 2003-01 | 2026-05 | M | UNIT: PCPA; UNIT_MULT: 0; DECIMALS: 4 | matches_expected_concept | yes | quarterly_average_bounded_for_proof |
| BLS.Q.U2.ALL.O.E.Z.B3.ST.S.WFNET | yes | 94 | 2003-Q1 | 2026-Q2 | Q | UNIT: PC; UNIT_MULT: 0; DECIMALS: 0 | matches_expected_concept | yes | unchanged_quarterly |
| BLS.Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET | yes | 94 | 2003-Q1 | 2026-Q2 | Q | UNIT: PC; UNIT_MULT: 0; DECIMALS: 0 | matches_expected_concept | yes | unchanged_quarterly |
| BSI.M.U2.N.A.A20.A.I.U2.2240.Z01.A | yes | 333 | 1998-09 | 2026-05 | M | UNIT: PCCH; UNIT_MULT: 0; DECIMALS: 1 | matches_expected_concept | yes | quarter_end_month_selected_bounded_for_proof |

## Metadata Evidence

### MIR.M.U2.B.A2I.AM.R.A.2240.EUR.N

- Raw file: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\raw\MIR_M_U2_B_A2I_AM_R_A_2240_EUR_N.csv`
- Title / title complement: Cost of borrowing for corporations | Euro area (changing composition), Annualised agreed rate (AAR) / Narrowly defined effective rate (NDER), Credit and other institutions (MFI except MMFs and central banks) reporting sector - Loans (defined for cost of borrowing purposes, sum of A2A and A2Z (both related to non-financial corporations)), Total calculated by weighting the volumes with a moving average (defined for cost of borrowing purposes), New business coverage, Non-Financial corporations (S.11) sector, denominated in Euro
- Metadata note: Frequency and expected concept tokens present: corporations, borrowing.

### BLS.Q.U2.ALL.O.E.Z.B3.ST.S.WFNET

- Raw file: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\raw\BLS_Q_U2_ALL_O_E_Z_B3_ST_S_WFNET.csv`
- Title / title complement: Credit standards-Overall-Enterprise | Euro area (changing composition) - All banks - Question on Overall - contract counterpart Enterprise - Backward looking three months - domain of Credit standards Loan supply Weighted net percentage (tightened minus eased or reverse) based on the share of each country in the total loan outstanding amounts of the area aggregate
- Metadata note: Frequency and expected concept tokens present: standards, enterprise.

### BLS.Q.U2.ALL.O.E.Z.B3.ZZ.D.WFNET

- Raw file: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\raw\BLS_Q_U2_ALL_O_E_Z_B3_ZZ_D_WFNET.csv`
- Title / title complement: Loan demand-Overall-Enterprise | Euro area (changing composition) - All banks - Question on Overall - contract counterpart Enterprise - Backward looking three months Loan demand Weighted net percentage (tightened minus eased or reverse) based on the share of each country in the total loan outstanding amounts of the area aggregate
- Metadata note: Frequency and expected concept tokens present: demand, enterprise.

### BSI.M.U2.N.A.A20.A.I.U2.2240.Z01.A

- Raw file: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\raw\BSI_M_U2_N_A_A20_A_I_U2_2240_Z01_A.csv`
- Title / title complement: Loans to euro area NFCs granted by MFIs excluding Eurosystem, Annual growth rate | Euro area (changing composition), Index of Notional Stocks, MFIs excluding ESCB reporting sector - Loans, Total maturity, All currencies combined - Euro area (changing composition) counterpart, Non-Financial corporations (S.11) sector, Annual growth rate, data Neither seasonally nor working day adjusted
- Metadata note: Frequency and expected concept tokens present: loans, corporations, growth.

## Quarterly Harmonization

- Normalized CSV: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\processed\enterprise_transmission_data_proof_sample.csv`
- Quarterly proof CSV: `C:\Users\joshu\AI_WORKSPACE\projects\euro_area_monetary_transmission_lens\data\processed\enterprise_transmission_quarterly_sample.csv`
- Overlap window across all layers: 2003Q1 to 2026Q1
- Harmonization note: completed
- Latest partial monthly quarters are not treated as fully harmonized quarterly observations.

## Unit and Sign Notes

- MIR financing cost uses ECB unit `PCPA` with unit multiplier `0`; the proof treats it as a rate and averages only complete three-month quarters.
- BLS credit standards and loan demand use ECB unit `PC` and aggregation method `WFNET`; the proof preserves the reported weighted net percentages without sign transformation.
- BSI loan growth uses ECB unit `PCCH` with unit multiplier `0`; the proof uses only quarter-end monthly observations.

## Visualization Feasibility

A separated three-layer chart is feasible for an Insight Proof if it uses distinct panels or bands, preserves units, and avoids arrows, scores, forecasts, or causal language.

## Strongest Preliminary Bounded Observation

The selected ECB candidates can be aligned side by side from 2003Q1 through 2026Q1 while preserving separate units for rates, BLS balances, and loan growth.

## Decision

PROCEED TO INSIGHT PROOF

## Worth Continuing

Yes. The four candidate official ECB series are retrievable, concept metadata matches the expected enterprise-only proof segment, and the complete-quarter overlap is long enough for a bounded Insight Proof.

## Recommended Next Step

Build a non-final Insight Proof chart using separated panels for financing cost, BLS credit standards/demand, and loan growth, limited to complete aligned quarters through 2026Q1 unless later monthly data complete 2026Q2.

## Risks and Uncertainties

- 2026Q2 is partial for the monthly MIR and BSI layers in this pull, so it is not part of the complete aligned overlap.
- BLS signs are preserved exactly as reported; any Insight Proof chart should label the weighted net percentage conventions directly and avoid sign inversions unless separately documented.
- The BSI quantity layer is an annual growth-rate concept, not a hard loan-stock level.
- The proof does not test alternative enterprise series keys, seasonal adjustments, or revisions.

## Interpretation Boundary

Side-by-side official ECB proof only; no causality, forecast, investment signal, policy recommendation, crisis claim, score, or ranking.

## Forbidden Actions Check

- Git was not initialized, committed, or pushed.
- No README, license, release notes, public packaging, portfolio text, or final hero artifact was created.
- No non-official analytical sources were used.
- No full ECB datasets were retrieved; only the four candidate series routes were requested.
