# Architecture

The v0.6 Explorer is one static research/educational app with one public Python interpretation
entry point, `vbg_interpreter.interpret_vbg`. Python determines capability availability;
JavaScript validates input shape and renders the result without repeating scientific inference.

## Data flow

A strict `vbg_explorer_request/5.0` contains current VBG values and optional current chemistry. At least one VBG value is required. Each dependent calculation handles missing
operands, known scope exclusions, and numerical-domain refusal locally. Results use
`vbg_explorer_result/6.1` and retain supplied, HH-derived, calculated SBE, and modeled origins.

- `models.py` defines compact input/result contracts. `mapping.py` preserves the strict JSON
  boundary, including decimal strings, exact keys, explicit units, and duplicate rejection.
- `venous_gas.py` echoes source measurements, completes missing gas coordinates using HH, and
  selects reported standard base excess or calculates venous-basis SBE with the approved
  normothermic Van Slyke equation.
- `selection.py` resolves per-component supplied/HH coordinate provenance and chooses methods.
  `arterial_paco2.py` calculates those points and separately evaluates agreement availability.
  Saturation selects Farkas for Peripheral or conditionally Unknown; Central uses fixed CO2.
  Formula evidence and case applicability remain distinct; chained PvCO2 has no evaluated range.
- `best_guess.py` calculates modeled arterial bicarbonate and calls the pinned Boston helper using a four-attribute gas-only adapter. It never fabricates BE/chemistry or infers chronicity.
- `chemistry.py` computes serum AG, corrected AG, Na−Cl, and the optional venous Stewart partition.
- `observations.py` owns warning-only input sanity; `physiology.py` produces measured-axis conditional directions for both prose and shading.
- `narrative.py` assembles the two-paragraph summary from calculations, direction metadata and sensitivity; no independent classification engine.
- `screening.py` returns `NOT_CONFIGURED`; no categorical threshold is installed.
- `information.py` ranks at most three next-input descriptions with a deterministic interface
  heuristic, not a claim of measured diagnostic information gain.
- `interpret.py` composes the capabilities without a global gas-completion prerequisite.

The pinned `stewartlight@f277cac54801d85366cbadbf11804f6643f6a869` structured helper owns Stewart
partition formulas. It accepts pH, SBE, Na, Cl, albumin, and optional lactate. The Explorer supplies
measured venous pH and reported or explicitly calculated venous SBE; serum total CO2 is never an
operand. The helper documents supplied SBE; the Explorer's calculated-SBE adaptation is a
separate documented derivation, not new upstream or clinical validation.

## Static browser build

`scripts/build_web.py` replaces ignored `.build/web/`. It copies the static shell, runs the local
Vite build and stages the installed Explorer and pinned upstream Python package. Install the
locked dependencies with `uv sync --locked` and `npm ci` using the Node.js version from
`.node-version`. Vite compiles `web/figures/` to a relative ES module, a stylesheet and license
notices under `.build/web/assets/figures/`. Component source, source maps and `node_modules/`
stay outside the site. Node.js runs only during development and builds.

The staging script writes the Python package manifest and release manifest. The self-hosted Pyodide worker loads
only same-origin assets and invokes the single JSON browser adapter. It checks release-manifest
version against the loaded Python VERSION and returns build identity for the footer. This version
check does not prove asset-byte identity; staged/live asset comparisons remain verification tasks.

The form has VBG and optional chemistry sections. Results have “What’s known” and “Best guess”
sections with measured versus estimated pH × CO2 plots, followed by uncertainty and expandable
formulas/evidence. `web/js/coordinate-plots.js` prepares shared axes from eligible Python results
and loads the figure module independently of the worker. Svelte renders the SVGs and manages
one selection per result. D3 maps values to plot positions. The source units remain visible
while the pressure scale uses Python-normalized mmHg. Selecting a row does not call the worker.

`web/js/explorer-rendering.js` renders the text first. A complete selector replaces the equivalent
scenario list only after mounting succeeds. Incomplete scenarios and failed script or stylesheet
loads retain text results. Clearing a result unmounts both figures and invalidates pending renders, including
after edits, reset, retry or replacement. See [the figure decision](adr/0010-linked-figures.md).

## Privacy and publication

There is no backend, entered-value logging, storage, URL state, telemetry, or export. Ordinary
same-origin hosting requests load the code/runtime. No patient inputs are used in testing.

Public `reblocke/VBG_interpreter` main is canonical. The historical private repository has an
intentionally unrelated history and remains private and archived. Do not merge private ancestry
into public main. Pages verifies public visibility, required checks, the exact source commit,
and the current main identity; the release manifest records the same reviewed source commit.

`make verify` checks formatting, lint, Svelte and TypeScript, Pyodide integrity, Python regressions, staging, and
Chromium E2E. `make validation` runs focused numerical and provenance regressions for failures the
browser suite does not cover. E2E runs retain a JUnit report, traces, and screenshots in `.build/e2e/`.
See [the testing decision](adr/0009-e2e-first-testing.md) for the retention criteria. Neither check
is clinical validation. Required CI job names remain `verify` and `validation`.

In v0.6.1, observations identify supplied versus HH-derived origin and source fields. Calculation
warnings are selected from consumed operand provenance; arterial suitability and route labels are
resolved in Python. Browser rendering uses those results without inferring method identity from
numbers. Missing numerical prerequisites are collapsed under Additional calculations; context and
numerical refusals with completed numerical prerequisites stay visible. Formula evidence remains
in the bottom panel, separately from the particular input route's qualifications.
