import { mount, unmount } from "svelte";
import CoordinatePlot from "./CoordinatePlot.svelte";
import ArterialPlot from "./ArterialPlot.svelte";
import type { Plot, Sensitivity } from "./types";

export function mountFigures(known: Plot, estimated: Plot, sensitivity: Sensitivity | null) {
  const venous = mount(CoordinatePlot, {
    target: document.getElementById(known.id)!,
    props: { plot: known },
  });
  try {
    const arterial = mount(ArterialPlot, {
      target: document.getElementById(estimated.id)!,
      props: { plot: estimated, sensitivity },
    });
    return () => {
      void unmount(venous);
      void unmount(arterial);
    };
  } catch (error) {
    void unmount(venous);
    throw error;
  }
}
