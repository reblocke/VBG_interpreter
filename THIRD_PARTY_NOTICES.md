# Third-party notices

Repository-authored code is licensed under [MIT](LICENSE). This file records attribution and
source boundaries; it does not grant rights in third-party materials, constitute legal advice,
create clinical validation, or imply endorsement.

## Pyodide

The static browser bundle includes a self-hosted subset of Pyodide 0.29.3 under
`web/vendor/pyodide/0.29.3/`. Its component inventory and license notices are stored in that
directory and verified by `scripts/verify_pyodide_vendor.py`. The inventory is not a complete
software bill of materials or freedom-to-operate opinion.

## Browser figures

The static figure bundle includes [Svelte](https://github.com/sveltejs/svelte) 5.63.0 (MIT)
and the following [D3](https://github.com/d3) modules (ISC) as reported by Vite.

- `d3-scale` 4.0.3 and `d3-array` 3.2.5
- `d3-color` 3.1.1, `d3-format` 3.1.3 and `d3-interpolate` 3.0.2

The build places the applicable copyright and license texts in
`assets/figures/LICENSES.txt` beside the compiled module. The site footer links to that file.
See [`package-lock.json`](package-lock.json) for the resolved build dependencies.

## Upstream Stewart Light dependency

The Explorer stages the MIT-licensed `reblocke/stewart-light` Python dependency pinned at commit
`f277cac54801d85366cbadbf11804f6643f6a869`. It uses the specimen-neutral structured Stewart
partition helper and does not include a second editable copy of the upstream ABG application. See
the [upstream repository](https://github.com/reblocke/stewart-light) for its source and notices.

## Scientific sources

- Schlichtig R, Grogono AW, Severinghaus JW. Human PaCO2 and standard base excess compensation
  for acid-base imbalance. *Critical Care Medicine*. 1998;26(7):1173–1179.
  [doi:10.1097/00003246-199807000-00015](https://doi.org/10.1097/00003246-199807000-00015).
  Cited for the standardized Van Slyke SBE equation and its assumptions, selected by the owner
  on 2026-09-12. No article, figure, table, or publisher layout is distributed. Attribution does
  not transfer publication rights or establish analyzer equivalence or clinical validation.


- Bloom BM, Grundlingh J, Bestwick JP, Harris T. The role of venous blood gas in the Emergency
  Department: a systematic review and meta-analysis. *European Journal of Emergency Medicine.*
  2014;21(2):81–88. [doi:10.1097/MEJ.0b013e32836437cf](https://doi.org/10.1097/MEJ.0b013e32836437cf).
  The bibliographic record and the signed numerical constants used by the generic v2 sensitivity
  scenario were reviewed 2026-08-04. It is cited for population agreement summaries only, not for
  patient-specific conversion, joint pH–PaCO₂ coverage, or validation of the Explorer. No source
  artifact, full text, table, figure, or layout is included.
- Jörg M, Öster M, Wretborn J, Wilhelms DB. Agreement of pCO₂ in venous to arterial blood gas
  conversion models in undifferentiated emergency patients. *Intensive Care Med Exp.* 2023;11:80.
  [doi:10.1186/s40635-023-00564-w](https://doi.org/10.1186/s40635-023-00564-w). CC BY 4.0. It is
  cited for the gated Farkas PaCO₂ component and its component-specific evaluation boundary, not
  validation of generic modeled pH, a derived PaCO₂ axis, or the full Explorer.
- Krbec M, et al. Non-carbonic buffer power of whole blood is increased in experimental metabolic
  acidosis: an in-vitro study. *Front Physiol.* 2022;13:1009378.
  [doi:10.3389/fphys.2022.1009378](https://doi.org/10.3389/fphys.2022.1009378). CC BY 4.0. It is
  cited as an open verification of the retained Henderson–Hasselbalch constants.
- The retained Farkas **PaCO₂** equation has historical provenance in an unpublished/redacted 2012
  derivation manuscript shared by its author at
  `https://emcrit.org/wp-content/uploads/2017/01/ABGVBGmsREDACTED.pdf` (retrieved 2026-08-02).
  No explicit reuse license was found for that manuscript. This repository independently
  re-expresses only the equations/constants approved by the owner; it does not redistribute the
  manuscript, its prose, figures, tables, or layout. The v2 Explorer does not use a Farkas pH
  component. Its generic pH model remains `DERIVATION_ONLY`, and this source record does not claim
  peer-reviewed external pH validation.
- The Boston-style classifications are repository-authored compatibility implementations of
  common acid–base rules. They are not presented as copied source text, an adjudicated authority,
  or a clinical gold standard.

No third-party scientific-source figures, tables, full-text articles, publisher layouts,
standards text, or source artifacts are included. The self-hosted Pyodide runtime is intentionally
distributed under the component licenses and source notices inventoried in its vendor directory.
The cited authors, publishers, institutions, and licensors have not endorsed this software or any
clinical use.

## Owner release attestation

The repository owner documented the public source-and-Pages distribution decision in
[docs/PUBLIC_RELEASE_REVIEW.md](docs/PUBLIC_RELEASE_REVIEW.md). That attestation records the
owner's authority and review decision; it is not independent legal advice, a publisher license,
regulatory clearance, clinical approval, or a finding of commercial/operational clinical
suitability. The MIT license governs repository-authored code without an additional
research-purpose restriction.
