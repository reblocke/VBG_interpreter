// Display fields from the v6.1 worker result. Assessment and availability belong to Python.
type Axis = { bound: number | null; display_bound?: string | null };

export type Plot = {
  id: "known-plot" | "estimated-plot";
  point: { ph: number; co2: number; lower?: number | null; upper?: number | null } | null;
  xr: [number, number];
  yr: [number, number];
  direction: {
    axes: { ph: Axis; pco2: Axis };
    assumption: string;
    summary: string;
    caption: string;
    limitations: string[];
  } | null;
  qualifications: string[];
  withheld: boolean;
};

export type Scenario = {
  name: "lower" | "point" | "upper";
  ph: number;
  pco2: number;
  hco3: number;
  assessment: {
    acid_base_state: string;
    primary_process_guess: string;
    compensation_category: "BELOW" | "WITHIN" | "ABOVE" | "NOT_APPLIED";
    modeled_vs_expected: string;
    expected_compensation:
      | { process: string; lower_mmhg: number; upper_mmhg: number }
      | { process: string; acute_hco3_mmol_l: number; chronic_hco3_mmol_l: number }
      | { not_applied: string };
  };
};

export type Sensitivity = {
  scenarios: Scenario[];
  summary: string;
  status: "CHANGES" | "NO_CHANGE_TESTED";
};
