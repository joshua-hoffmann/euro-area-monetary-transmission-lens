# Data Proof Plan

## Scope

This plan is for a narrow first Data Proof only. It should test whether a three-layer official ECB lens is feasible before any larger pipeline, public write-up, or analytical claim is built.

Recommended first segment: enterprise-only, unless housing data access is clearly easier during proof.

## Likely ECB Source Routes

### Financing-Cost Layer

Likely source family:

- ECB MIR or other official ECB financing-cost or lending-rate route.

First candidate data concepts:

- Lending rate or financing cost for loans to non-financial corporations.
- If enterprise access is not reproducible, consider the closest official ECB household housing-lending-rate concept only as a fallback.

Primary proof question:

- Can a segment-matched financing-cost or lending-rate concept be accessed reproducibly with clear units and frequency?

### Survey Layer

Likely source family:

- ECB Bank Lending Survey standards and demand balances.

First candidate data concepts:

- Credit standards for loans or credit lines to enterprises.
- Loan demand for loans or credit lines to enterprises.

Primary proof question:

- Can the BLS standards and demand concepts be accessed with clear sign conventions and labels?

### Quantity Layer

Likely source family:

- ECB BSI/MFI loan-stock or loan-growth indicators.

First candidate data concepts:

- Loan stock index, outstanding amount, or growth indicator for loans to non-financial corporations.
- Prefer the concept that can be harmonized cleanly to the proof frequency with minimal transformation.

Primary proof question:

- Can a matching official ECB quantity indicator be accessed reproducibly with clear units, sector, and transformation requirements?

## First Data Proof Checks

- Can each layer be accessed reproducibly?
- Can the candidate series be harmonized to quarterly frequency?
- Are units clear?
- Are signs clear, especially for BLS standards and demand balances?
- Can the visual keep rates, survey balances, and quantities separate without implying causality?
- Does a three-layer chart have visible reader value before adding any larger system?

## Stop Conditions

Stop or narrow the proof if:

- Any layer cannot be accessed from an official ECB route in a reproducible way.
- Segment matching becomes too ambiguous for an enterprise-only proof.
- Unit or sign interpretation is unclear.
- Quarterly harmonization requires transformations that would dominate the artifact.
- The three-layer visual encourages a causal, forecast, investment, policy, crisis, or stress-score reading.
- The work would require retrieving full ECB datasets instead of narrow candidate series.

## Expected First Output

If the proof passes, produce only a compact local artifact candidate:

- One supporting CSV containing the narrow candidate series and metadata needed to understand units, signs, and source routes.
- One compact PNG showing the three layers as separated panels or bands.

No public README, release notes, investment framing, forecast, or final analytical conclusion should be added at this phase.
