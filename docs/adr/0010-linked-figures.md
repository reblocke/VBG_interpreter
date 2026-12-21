# ADR 0010 — Link the Explorer figures to one Python result

Date: 2026-12-21

Status: Accepted for local implementation

## Decision

Compile the SVG figures in `web/figures/` with Svelte 5, TypeScript and Vite. Use D3 scales
for coordinates. Keep the existing form, request lifecycle, Pyodide worker and Python scientific
code. Use the three named examples from `interpretation_sensitivity` in result 6.1. Selecting a
row changes the highlight and explanation in memory until the result clears.

## Rationale

The earlier renderer built SVG elements directly. Keeping it would avoid a Node.js build step
but require manual coordination of the arterial marker, radio controls and comparison text.
One Svelte component holds that selection. A continuous slider would imply results between the
three evaluated examples. The three controls show exactly which examples Python evaluated.

## Consequences

Use the pinned Node.js version and `npm ci` before staging locally, in both CI jobs and in Pages.
Only the compiled module, CSS and license notices ship with the static app. Text remains
available if the module fails. Site loading uses relative URLs and the existing content
security policy. No selection or entered value leaves the page or persists after reset.

Run `make verify` and `make validation` with synthetic inputs. Review the browser report,
screenshots and traces under `.build/e2e/`. These checks cover software behavior.
Clinical validity and the identity of any future deployment require separate evidence.
