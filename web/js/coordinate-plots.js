// Loading a figure must never block the Python results or their text equivalents.
const figures = import("../assets/figures/figures.js").catch(() => null);

function paddedRange(values, low, high) {
  const finite = values.filter(Number.isFinite);
  if (!finite.length) return [low, high];
  const min = Math.min(...finite);
  const max = Math.max(...finite);
  // Leave room for directional shading even at the default viewport edges.
  const pad = Math.max(high, max) * 0.08 - Math.min(low, min) * 0.08;
  return [
    Math.min(low, min - pad),
    Math.min(Number.MAX_VALUE, Math.max(high, max + pad)),
  ];
}

function completeScenarios(estimated, sensitivity) {
  if (
    !Number.isFinite(estimated?.lower) ||
    !Number.isFinite(estimated?.upper) ||
    !["CHANGES", "NO_CHANGE_TESTED"].includes(sensitivity.status) ||
    sensitivity.scenarios.length !== 3
  )
    return false;
  return ["lower", "point", "upper"].every((name) => {
    const row = sensitivity.scenarios.find((scenario) => scenario.name === name);
    return (
      row?.status === "AVAILABLE" &&
      row.assessment?.expected_compensation &&
      Number.isFinite(row.ph) &&
      Number.isFinite(row.pco2) &&
      Number.isFinite(row.hco3)
    );
  });
}

export function renderCoordinatePlots(result, fallback) {
  const direction = result.physiology_direction;
  const axes = direction.axes;
  const pH = result.arterial_ph_estimate,
    co2 = result.arterial_paco2_estimate;
  const phBound = axes.ph.status === "AVAILABLE" ? axes.ph.bound : null;
  const co2Bound = axes.pco2.status === "AVAILABLE" ? axes.pco2.bound : null;
  const known =
    phBound !== null && co2Bound !== null
      ? { ph: phBound, co2: co2Bound }
      : null;
  // Warned arithmetic stays in the detail cards and cannot stretch the physiology viewport.
  const estimated =
    pH.selection.interpretation_suitable &&
    co2.selection.interpretation_suitable &&
    pH.status === "AVAILABLE" &&
    co2.status === "AVAILABLE"
      ? {
          ph: pH.values.ph,
          co2: co2.values.point,
          lower: co2.agreement.status === "AVAILABLE" ? co2.agreement.lower : null,
          upper: co2.agreement.status === "AVAILABLE" ? co2.agreement.upper : null,
        }
      : null;
  const xRange = paddedRange([phBound, estimated?.ph], 7, 7.8);
  const yRange = paddedRange(
    [co2Bound, estimated?.co2, estimated?.lower, estimated?.upper],
    20,
    80,
  );
  yRange[0] = Math.max(0, yRange[0]);

  const shared = { xr: xRange, yr: yRange };
  const measured = {
    ...shared,
    id: "known-plot",
    point: known,
    direction,
    qualifications: [],
    withheld: false,
  };
  const arterial = {
    ...shared,
    id: "estimated-plot",
    point: estimated,
    direction: null,
    withheld: !estimated && pH.status === "AVAILABLE" && co2.status === "AVAILABLE",
    qualifications: [pH, co2].flatMap((c) =>
      c.limitations.filter((text) =>
        /^(Best guess using|Farkas estimate assumes|Agreement is peripheral-study)/.test(text),
      ),
    ),
  };
  const sensitivity = result.interpretation_sensitivity;
  const complete = completeScenarios(estimated, sensitivity);

  let active = true;
  let dispose;
  figures.then((module) => {
    if (!active) return;
    try {
      // A failed same-origin stylesheet request can still leave an empty CSSStyleSheet.
      if (module && document.getElementById("figure-styles")?.sheet?.cssRules.length) {
        dispose = module.mountFigures(
          measured,
          arterial,
          complete ? sensitivity : null,
        );
        if (complete) fallback.hidden = true;
        return;
      }
    } catch {
      // Preserve the same textual results as for a missing bundle.
    }
    for (const plot of [measured, arterial]) {
      document.getElementById(plot.id).textContent =
        "Figure unavailable. The numerical results and explanations follow.";
    }
  });
  return () => {
    active = false;
    dispose?.();
  };
}
