<script lang="ts">
  import { scaleLinear } from "d3-scale";
  import { formatNumber as number } from "../js/format.js";
  import CoordinatePlot from "./CoordinatePlot.svelte";
  import type { Plot, Scenario, Sensitivity } from "./types";

  let { plot, sensitivity }: { plot: Plot; sensitivity: Sensitivity | null } = $props();
  const names = { lower: "Lower", point: "Point", upper: "Upper" };
  const categories = { BELOW: "Below", WITHIN: "Within", ABOVE: "Above", NOT_APPLIED: "No rule" };

  // Acute and chronic bicarbonate references are not the limits of a PaCO₂ range.
  function displayRow(row: Scenario) {
    const expected = row.assessment.expected_compensation;
    const range = "lower_mmhg" in expected && Number.isFinite(expected.lower_mmhg)
      && Number.isFinite(expected.upper_mmhg) ? expected : null;
    // Retain the model's category when a displayed value would round onto a boundary.
    const close = range && [range.lower_mmhg, range.upper_mmhg].some(
      (bound) => bound !== row.pco2 && number(bound) === number(row.pco2),
    );
    const precision = close ? "comparison" : "other";
    const limits = range
      ? `${number(range.lower_mmhg, precision)}–${number(range.upper_mmhg, precision)}`
      : null;
    return { ...row, range, close, limits, pressure: number(row.pco2, precision) };
  }

  let choice = $state<Scenario["name"]>("point");
  const rows = $derived(sensitivity?.scenarios.map(displayRow) ?? []);
  const selected = $derived(rows.find((row) => row.name === choice));
  const values = $derived(rows.flatMap(({ range, pco2 }) =>
    range ? [pco2, range.lower_mmhg, range.upper_mmhg] : [],
  ));
  const x = $derived(values.length ? scaleLinear([Math.min(...values), Math.max(...values)], [7, 93]) : null);
</script>

<CoordinatePlot {plot} selectedCo2={selected?.pco2} />

{#if sensitivity && selected}
  {const assessment = $derived(selected.assessment)}
  {const expected = $derived(assessment.expected_compensation)}
  <fieldset id="co2-scenarios">
    <legend>CO₂ scenarios and compensation</legend>
    <p class="intro">
      Select a row to move the ring. Each scenario holds estimated arterial pH at
      <strong>{number(selected.ph, "ph")}</strong> and recalculates bicarbonate.
    </p>
    {#if x}
      <div class="key" aria-hidden="true">
        <span><i class="diamond"></i> Modeled PaCO₂</span>
        <span><i class="bar"></i> Expected PaCO₂ range</span>
      </div>
    {/if}
    <div class={["comparison", { withRanges: !!x }]}>
      <div class="row headings" aria-hidden="true">
        <span>Scenario</span>
        <span>PaCO₂<small>mmHg</small></span>
        <span>HCO₃⁻<small>mmol/L</small></span>
        {#if x}
          <div class="track">
            PaCO₂ (mmHg)
            <svg width="100%" height="21">
              {#each x.ticks(4) as tick}
                <text x={x(tick) + "%"} y="15" text-anchor="middle">{tick}</text>
              {/each}
            </svg>
          </div>
        {/if}
        <span>Result</span>
      </div>
      {#each rows as row (row.name)}
        {const bounds = $derived(row.range)}
        {const category = $derived(categories[row.assessment.compensation_category])}
        <label class={["row", { active: choice === row.name }]}>
          <span class="name">
            <input type="radio" name="co2-scenario" value={row.name} bind:group={choice} />
            {names[row.name]}
          </span>
          <span>
            <span class="visually-hidden">Modeled PaCO₂</span> {row.pressure} <span class="visually-hidden">mmHg</span>
          </span>
          <span>
            <span class="visually-hidden">Modeled HCO₃⁻</span> {number(row.hco3)} <span class="visually-hidden">mmol/L</span>
          </span>
          {#if x}
            {#if bounds}
              <svg class="track" width="100%" height="28" aria-hidden="true">
                {#each x.ticks(4) as tick}
                  <line x1={x(tick) + "%"} x2={x(tick) + "%"} y1="0" y2="28" />
                {/each}
                <rect class="expected-range" x={x(bounds.lower_mmhg) + "%"} y="9" rx="2"
                  width={x(bounds.upper_mmhg) - x(bounds.lower_mmhg) + "%"} height="10" />
                <svg x={x(row.pco2) + "%"} y="14" width="1" height="1" overflow="visible">
                  <path class="scenario-point" d="M0 -6 L6 0 0 6 -6 0 Z" />
                </svg>
              </svg>
              <span class="visually-hidden">
                Expected PaCO₂ {row.limits} mmHg
              </span>
            {:else}
              <span class="track note">
                {row.assessment.compensation_category === "NOT_APPLIED" ? "No comparison" : "HCO₃⁻ comparison"}
              </span>
            {/if}
          {/if}
          <span>
            {category}
            {#if !x && row.assessment.compensation_category !== "NOT_APPLIED"}<small>HCO₃⁻</small>{/if}
          </span>
        </label>
      {/each}
    </div>
    <output aria-live="polite" aria-atomic="true">
      <strong>{names[choice]} {choice === "point" ? "estimate" : "scenario"}</strong>
      <span>PaCO₂ {selected.pressure} mmHg · Modeled HCO₃⁻ {number(selected.hco3)} mmol/L</span>
      <span>Provisional assessment — {assessment.primary_process_guess}.</span>
      {#if selected.range}
        <span>Modeled PaCO₂ is <b>{categories[assessment.compensation_category].toLowerCase()}</b>
          {selected.range.process === "metabolic acidosis" ? "Winter’s expected range" : "the expected range for metabolic alkalosis"}
          of {selected.limits} mmHg.</span>
        {#if selected.close}
          <span class="note">Rounding masks a small difference. The model compares values at full precision.</span>
        {/if}
      {:else if "acute_hco3_mmol_l" in expected}
        <span>The acute reference is {number(expected.acute_hco3_mmol_l)} mmol/L and
          the chronic reference is {number(expected.chronic_hco3_mmol_l)} mmol/L.
          Modeled HCO₃⁻ is <b>{categories[assessment.compensation_category].toLowerCase()}</b>
          the model’s broader comparison range.</span>
      {:else if "not_applied" in expected}
        <span>{assessment.acid_base_state === "near-normal pH" ? assessment.modeled_vs_expected : expected.not_applied}</span>
      {/if}
    </output>
    <p class="note">
      {sensitivity.status === "CHANGES"
        ? "The provisional interpretation changes across the tested scenarios."
        : sensitivity.summary}
      These examples cover only three values and carry no probabilities.
    </p>
    <details>
      <summary>How the model compares this row</summary>
      <p>{"not_applied" in expected ? expected.not_applied : assessment.modeled_vs_expected}</p>
      <p class="note">A single gas cannot establish chronicity. The comparison uses modeled arterial values.</p>
    </details>
  </fieldset>
{/if}

<style>
  fieldset {
    container-type: inline-size;
    margin: 1.2rem 0;
    min-inline-size: 0;
    font-variant-numeric: tabular-nums;
  }
  legend { padding: 0; }
  .intro, .note { font-size: .9rem; color: #405d60; }
  .key, .key span, .name { display: flex; align-items: center; }
  .key { flex-wrap: wrap; gap: .3rem 1rem; margin: .9rem 0; font-size: .83rem; }
  .key span { gap: .45rem; }
  i { display: inline-block; }
  .diamond { width: 8px; height: 8px; transform: rotate(45deg); background: #173d45; margin: 0 3px; }
  .bar { width: 24px; height: 9px; background: #93b2c4; border-radius: 2px; }
  .comparison { border-bottom: 1px solid #c5d6d2; }
  .row {
    display: grid;
    grid-template-columns: minmax(0,1.45fr) repeat(3,minmax(0,1fr));
    align-items: center;
    gap: .2rem;
    padding: .55rem .45rem;
    text-align: center;
    font-size: .9rem;
    line-height: 1.35;
    overflow-wrap: anywhere;
  }
  .row > :first-child { text-align: left; }
  .row > :last-child { text-align: right; }
  .headings { font-size: .78rem; color: #405d60; align-items: end; }
  small { display: block; font-size: .75rem; }
  label { min-height: 48px; cursor: pointer; font-weight: 450; border-top: 1px solid #c5d6d2; }
  .name { gap: .4rem; font-weight: 600; }
  input { width: 1rem; min-height: 1rem; height: 1rem; flex: none; margin: 0; padding: 0; accent-color: #075f5a; }
  .active { background: #e5f4ef; box-shadow: inset 3px 0 #075f5a; font-weight: 650; color: #075f5a; }
  label:has(:focus-visible) { outline: 2px solid #005fcc; outline-offset: -2px; }
  .track { grid-area: 2 / 1 / 3 / -1; min-width: 0; }
  svg { display: block; }
  line { stroke: #c9d7d7; }
  text { fill: currentColor; }
  .expected-range { fill: #93b2c4; }
  .scenario-point { fill: currentColor; stroke: white; stroke-width: 1.6; }
  output {
    display: grid;
    gap: .3rem;
    background: #f3f7f6;
    padding: .8rem;
    margin: .8rem 0;
    border-radius: 6px;
    font-size: .93rem;
    overflow-wrap: anywhere;
  }
  output strong { color: #075f5a; }
  summary { font-size: .9rem; }
  @container (min-width: 32rem) {
    .withRanges .row { grid-template-columns: 5.3rem 3.7rem 3.7rem minmax(0,1fr) 3.7rem; gap: .45rem; }
    .track { grid-area: auto; }
  }
  @container (max-width: 20rem) {
    .row { padding-inline: .28rem; font-size: .8rem; }
    .headings, small { font-size: .71rem; }
    .name { gap: .2rem; }
  }
  @container (max-width: 14rem) {
    .key, .track, .headings { display: none; }
    .row { grid-template-columns: 1fr; text-align: left; }
    .row > :last-child { text-align: left; }
    .name { flex-wrap: wrap; }
    .visually-hidden {
      position: static;
      clip-path: none;
      white-space: normal;
      width: auto;
      height: auto;
      margin: 0;
    }
  }
  @media (forced-colors: active) {
    .active { outline: 2px solid Highlight; outline-offset: -3px; }
    .expected-range { fill: Canvas; stroke: CanvasText; }
    .scenario-point { fill: CanvasText; stroke: Canvas; }
    .bar { border: 1px solid CanvasText; }
    .diamond { background: CanvasText; }
  }
</style>
