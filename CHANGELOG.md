# Changelog

## Unreleased

- Allow newer uv releases to run Dependabot updates while keeping the CI and Pages pins.
  Update transitive test dependencies to certifi 2026.11.20 and urllib3 2.8.1.
- Link the three tested CO₂ scenarios to the arterial coordinate plot and a row-specific
  compensation display. Keep available text and numbers when figures or comparisons are missing.
  The calculation methods and request and result schemas are unchanged.
- Build the Svelte figures with Node.js and `npm ci` alongside the existing Python staging step.

## [0.6.1] - 2026-09-14

- Check HH-derived coordinates and propagate sanity warnings through actual dependencies; retain finite arithmetic while withholding affected classifications, sensitivity and estimated paired plots. Supersedes the v0.6 bicarbonate-warning policy.
- Shorten summaries, show route-specific qualifications and plot legends, and collapse missing optional calculations. Make the BMP subtraction basis explicit.
- Result schema 6.1; strict request schema remains 5.0. Formulas and method selection are unchanged.

## [0.6.0] - 2026-09-12

- Select Farkas conditionally for Unknown with saturation; preserve Central fixed selection.
- Allow explicitly HH-chained best guesses with source provenance and no evaluated interval for reconstructed PvCO2.
- Separate positive point validity from agreement validity; guard sensitivity and plotting.
- Compare directly supplied bicarbonates without a completed gas. Preserve warning-only HCO3 chains.
- Unify output methods/provenance, allow chained Best guess plots, and show existing build identity.
- Keep request 5.0, introduce result 6.0, and verify full availability plus factored metadata/unit products.

## [0.5.0] - 2026-09-12

- Add conditional physiology narrative and directional shading from usable measured axes.
- Restrict saturation-based Farkas to explicit peripheral samples; retain fixed estimates for central/unknown.
- Add CO2 scenario sensitivity, explicit BMP–gas bicarbonate discrepancy, albumin units, and warning-only input sanity.
- Propagate every dependency failure before reading calculation values; retain independent partial results.
- Advance strict request/result schemas to v5 with no compatibility shims.


## [0.4.0] - 2026-09-12

- Add rough arterial pH/CO2 estimates from measured venous inputs; optional same-sample saturation switches CO2 to Farkas automatically.
- Add modeled arterial bicarbonate and provisional upstream Boston assessment without requiring BE or chemistry.
- Separate “What’s known” and “Best guess” with matching accessible pH × CO2 coordinate plots.
- Remove the context questionnaire and duplicate top warning; preserve the bottom formulas box and consolidate general privacy/research wording in the footer.
- Introduce request/result schema v4 with no prerelease compatibility shim. All estimate applicability remains unassessed.

## [0.3.0] - 2026-09-12

- Accept any one current VBG value; keep all CMP/BMP fields optional and calculations independent.
- Replace broad v2 contracts with provenance-bearing capability results in schema 3.0.
- Remove generic arterial rectangles and Boston state-space inference from the live package.
- Require measured PvCO2 and explicit same-sample saturation for the PaCO2 component; enforce
  upper-extremity peripheral scope and distinguish unknown applicability from known blockers.
- Add Na−Cl and calculated venous SBE using the owner-selected Van Slyke equation at assumed
  37°C. Allow derived SBE into an otherwise eligible, explicitly venous Stewart partition.
- Replace HCO3 discordance warnings with a neutral numerical difference. Leave screening
  NOT_CONFIGURED pending a separately approved threshold.
- Defer prior-observation and longitudinal context, rather than disproving their potential value.
- Simplify to one form and five result cards; retain static privacy and self-hosted Pyodide.
- Preserve the public-main/private-archive history boundary and exact source/Pages binding.

## [0.2.0] - 2026-08-04

Second public research preview, published from the history-free repository and deployed from the
same reviewed source commit through the commit-bound Pages workflow.

### Breaking contract update

- Replaced `vbg_explorer_request/1.0` and `vbg_explorer_result/1.0` with the sole v2 schemas;
  no migration or compatibility shim is provided.
- Replaced the mandatory pH/PvCO₂-plus-chemistry workflow with a minimum of any two pH, PvCO₂,
  and blood-gas HCO₃ values. Chemistry is now field-by-field optional.

### Changed

- Added supplied-versus-Henderson–Hasselbalch-derived venous-gas origins, an all-three HCO₃
  discrepancy flag, and descriptive venous pH orientation that is not a Boston classification.
- Added the generic Bloom-derived pH/PaCO₂ published-study-level agreement-extrema scenario
  envelope. It uses source-average point orientation only and does not claim individual conversion,
  prediction, confidence, probability, or joint pH–PaCO₂ coverage.
- Retained Farkas/Jörg only as a fully gated PaCO₂-component upgrade; generic pH remains the pH
  component for every available candidate region.
- Added typed unknown-applicability warnings, derived-axis limitations, and no-clamp model-domain
  refusals so a truncated scenario envelope cannot manufacture exclusions.
- Added progressive serum chemistry: anion gap requires supplied sodium/chloride/serum total CO₂,
  and albumin/Stewart context remain independently gated.
- Added ADR 0003 and synchronized public evidence, scope, architecture, and attribution records.

## [0.1.0] - 2026-08-02

First public research preview, published from a history-free repository after the private
development history was preserved separately.

### Breaking pre-release reset

- Replaced the former ABG/VBG multi-product application with one VBG Acid–Base Explorer.
- Replaced all former request/result versions with `vbg_explorer_request/1.0` and
  `vbg_explorer_result/1.0`; no migration or compatibility shim is provided.
- Removed the local editable Stewart Light ABG application and use a pinned upstream
  `stewartlight` dependency for the specimen-neutral structured venous-basis partition helper.
- Replaced finite-grid inference with certified terminal-path enumeration for candidate state sets.
- Replaced protected-data validation, release-authorization, public-export, and historical
  milestone machinery with focused synthetic verification.
- Replaced the browser with one progressive, client-side VBG workflow and self-hosted Pyodide
  build path.

This reset and public release do not create new clinical evidence, authorize clinical use, or
support VBG–ABG interchangeability claims.
