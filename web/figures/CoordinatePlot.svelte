<script lang="ts">
  import { scaleLinear } from "d3-scale";
  import { formatNumber } from "../js/format.js";
  import type { Plot } from "./types";

  let { plot, selectedCo2 = null }: { plot: Plot; selectedCo2?: number | null } = $props();

  const measured = $derived(plot.id === "known-plot");
  const point = $derived(plot.point);
  const direction = $derived(plot.direction);
  const ph = $derived(direction?.axes.ph.bound ?? null);
  const co2 = $derived(direction?.axes.pco2.bound ?? null);
  const x = $derived(scaleLinear().domain(plot.xr).range([65, 370]));
  const y = $derived(scaleLinear().domain(plot.yr).range([290, 40]));

  // The Python display bounds retain extra precision near a comparison boundary.
  const phLabel = $derived(direction?.axes.ph.display_bound ?? (point && formatNumber(point.ph, "ph")));
  const co2Label = $derived(direction?.axes.pco2.display_bound ?? (point && formatNumber(point.co2)));
  const interval = $derived(
    point && finite(point.lower) && finite(point.upper) ? [point.lower, point.upper] : null,
  );
  const highlight = $derived(!measured && interval && finite(selectedCo2) ? selectedCo2 : null);

  function finite(value: number | null | undefined): value is number {
    return typeof value === "number" && Number.isFinite(value);
  }
</script>

{#if plot.withheld}
  <p>Estimated paired plot withheld because a required source or HH-reconstructed coordinate has a sanity warning. Finite estimates remain below.</p>
{:else if !point && ph === null && co2 === null}
  <p>
    {measured
      ? "No usable measured coordinate is available for a physiology display."
      : "Coordinate display requires both available arterial estimates."}
    Available values remain below.
  </p>
{:else}
  <figure class="coordinate-figure">
    <figcaption id="{plot.id}-caption">
      {measured ? "Measured venous coordinates" : "Estimated arterial coordinates"}
      <strong>
        {#if point}
          pH {phLabel}, CO₂ {co2Label} mmHg
        {:else if ph !== null}
          pH {phLabel} only
        {:else}
          CO₂ {co2Label} mmHg only
        {/if}
      </strong>
    </figcaption>
    <svg
      viewBox="0 0 400 350"
      role="img"
      aria-labelledby="{plot.id}-caption"
      aria-describedby="{plot.id}-description"
      data-x-min={plot.xr[0]}
      data-x-max={plot.xr[1]}
      data-y-min={plot.yr[0]}
      data-y-max={plot.yr[1]}
    >
      <rect class="plot-frame" x="65" y="40" width="305" height="250" />
      {#each x.ticks(4) as value}
        <line class="grid" x1={x(value)} x2={x(value)} y1="40" y2="290" />
        <text x={x(value)} y="318" text-anchor="middle">{formatNumber(value, "ph")}</text>
      {/each}
      {#each y.ticks(5) as value}
        <line class="grid" y1={y(value)} y2={y(value)} x1="65" x2="370" />
        <text x="54" y={y(value) + 6} text-anchor="end">{value}</text>
      {/each}
      <text class="axis" x="65" y="24">CO₂ (mmHg)</text>
      <text class="axis" x="218" y="345" text-anchor="middle">pH</text>

      {#if direction}
        {const left = $derived(ph === null ? 65 : x(ph))}
        {const top = $derived(co2 === null ? 40 : y(co2))}
        <defs>
          <pattern id="{plot.id}-hatch" width="12" height="12" patternUnits="userSpaceOnUse">
            <rect class="direction-fill" width="12" height="12" />
            <path class="direction-hatch" d="M-3,3 L3,-3 M0,12 L12,0 M9,15 L15,9" />
          </pattern>
        </defs>
        <rect class="direction-region" x={left} y={top} width={370 - left} height={290 - top}
          fill="url(#{plot.id}-hatch)" />
        {#if ph !== null}
          <line class="direction-guide" x1={left} x2={left} y1="40" y2="290" />
          <path class="direction-arrow" data-direction="higher-ph"
            transform="translate(370 {(top + 290) / 2})" d="M-14,0 H9 M3,-5 L9,0 L3,5" />
        {/if}
        {#if co2 !== null}
          <line class="direction-guide" y1={top} y2={top} x1="65" x2="370" />
          {#if plot.yr[0] > 0}
            <path class="direction-arrow" data-direction="lower-co2"
              transform="translate({(left + 370) / 2} 290)" d="M0,-14 V9 M-5,3 L0,9 L5,3" />
          {/if}
        {/if}
      {/if}
      <line class="reference-line" x1={x(7.4)} x2={x(7.4)} y1="40" y2="290" />
      <line class="reference-line" x1="65" x2="370" y1={y(40)} y2={y(40)} />

      {#if point}
        {const cx = $derived(x(point.ph))}
        {const cy = $derived(y(point.co2))}
        {const label = $derived(`${phLabel}, ${co2Label}`)}
        {#if interval}
          <line class="agreement-whisker" x1={cx} x2={cx} y1={y(interval[0])} y2={y(interval[1])} />
          {#each interval as endpoint}
            <line class="agreement-whisker" x1={cx - 7} x2={cx + 7} y1={y(endpoint)} y2={y(endpoint)} />
          {/each}
        {/if}
        {#if measured}
          <circle class="coordinate-point" cx={cx} cy={cy} r="6" />
        {:else}
          <rect class="coordinate-point" x={cx - 6} y={cy - 6} width="12" height="12" />
        {/if}
        {#if highlight !== null}
          <circle class="scenario-highlight" cx={cx} cy={y(highlight)} r="11" />
        {/if}
        <!-- Long precision notes belong in the wrapping caption above. -->
        {#if label.length <= 13}
          <text class="point-label" x={cx + (cx > 218 ? -17 : 17)} y={cy + 6}
            text-anchor={cx > 218 ? "end" : "start"}>{label}</text>
        {/if}
      {/if}
    </svg>

    <div id="{plot.id}-description">
      <p class="plot-legend">
        {#if direction}
          {point ? "The filled circle marks the measured pair." : "No paired point is inferred."}
          Hatching shows the conditional arterial direction under usual tissue transit.
          This is not a guaranteed bound or probability region. Unshaded values remain possible.
        {:else}
          The square marks the arterial estimate.
          {#if interval}
            The whisker shows the Farkas CO₂ agreement range of
            {formatNumber(interval[0])}–{formatNumber(interval[1])} mmHg.
            It gives no individual probability and pH uncertainty is not quantified.
          {/if}
          {#if highlight !== null}
            The ring marks the selected CO₂ example <span class="visually-hidden">at {formatNumber(highlight)} mmHg</span>.
          {/if}
        {/if}
      </p>
      <p class="limitation">The dashed cross at pH 7.40 and CO₂ 40 mmHg serves as a reference only.</p>
      {#if direction}
        <p class="visually-hidden">{direction.assumption} {direction.summary} {direction.limitations.join(" ")}</p>
      {/if}
      {#each plot.qualifications as text}
        <p class="limitation">{text}</p>
      {/each}
    </div>
  </figure>
{/if}

<style>
  .coordinate-figure {
    margin: 0 0 24px;
    color: #162c32;
    font-variant-numeric: tabular-nums;
  }
  figcaption {
    color: #455f64;
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  figcaption strong {
    display: block;
    color: #162c32;
    font-size: 1.14rem;
  }
  svg {
    width: 100%;
    max-width: 510px;
    display: block;
    margin: 12px auto;
  }
  text {
    fill: currentColor;
    font-size: 19px;
  }
  .axis, .point-label {
    font-weight: 650;
  }
  .point-label {
    stroke: white;
    stroke-width: 4;
    stroke-linejoin: round;
    paint-order: stroke;
    font-size: 18px;
  }
  .plot-frame {
    fill: #f8fbfa;
    stroke: #9ab4af;
  }
  .grid {
    stroke: #d6e4e1;
  }
  .reference-line {
    stroke: #536a70;
    stroke-width: 1.5;
    stroke-dasharray: 7 5;
  }
  .direction-fill {
    fill: #e0f2ec;
  }
  .direction-hatch {
    stroke: #8bbab0;
    fill: none;
  }
  .direction-guide, .direction-arrow {
    fill: none;
    stroke: #075f5a;
    stroke-width: 2;
  }
  .direction-guide {
    stroke-dasharray: 2 3;
  }
  .agreement-whisker, rect.coordinate-point {
    stroke: currentColor;
    stroke-width: 2.5;
    fill: white;
  }
  circle.coordinate-point {
    fill: #075f5a;
    stroke: white;
    stroke-width: 1.5;
  }
  .scenario-highlight {
    fill: none;
    stroke: #075f5a;
    stroke-width: 3;
  }
  .plot-legend {
    font-size: 0.95rem;
  }
  @media (forced-colors: active) {
    .plot-frame, .direction-fill, rect.coordinate-point {
      fill: Canvas;
    }
    .point-label, circle.coordinate-point {
      stroke: Canvas;
    }
    circle.coordinate-point {
      fill: CanvasText;
    }
    .direction-hatch, .direction-guide, .direction-arrow, .scenario-highlight, .reference-line {
      stroke: CanvasText;
    }
    .grid {
      opacity: 0.15;
    }
  }
</style>
