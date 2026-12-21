from __future__ import annotations

import json
import re
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from urllib.request import urlopen

import pytest
from playwright.sync_api import Page, expect

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BUILD_SCRIPT = PROJECT_ROOT / "scripts" / "build_web.py"
WEB_BUILD_ROOT = PROJECT_ROOT / ".build" / "web"

pytestmark = pytest.mark.e2e


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_for_server(url: str, timeout_seconds: float = 20.0) -> None:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urlopen(url, timeout=2):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Timed out waiting for local Explorer server at {url}.")


@pytest.fixture(scope="module")
def explorer_url() -> Iterator[str]:
    completed = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        cwd=PROJECT_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert WEB_BUILD_ROOT.is_dir()

    port = _free_port()
    # The worker fetches package files concurrently; the default backlog of 5 resets connections.
    server_code = """
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer, test

ThreadingHTTPServer.request_queue_size = 128
test(
    HandlerClass=partial(SimpleHTTPRequestHandler, directory=sys.argv[2]),
    ServerClass=ThreadingHTTPServer,
    port=int(sys.argv[1]),
    bind="127.0.0.1",
)
"""
    process = subprocess.Popen(
        [
            sys.executable,
            "-c",
            server_code,
            str(port),
            str(WEB_BUILD_ROOT),
        ],
        cwd=PROJECT_ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.STDOUT,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_for_server(url)
        yield url
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


MOCK_WORKER = r"""
(() => {
  class ExplorerWorker {
    constructor() {
      this.listeners = { error: [], message: [] };
      window.__explorerWorker = this;
      window.__explorerWorkerMessages = [];
    }

    addEventListener(type, listener) {
      this.listeners[type].push(listener);
    }

    postMessage(message) {
      window.__explorerWorkerMessages.push(structuredClone(message));
      if (message.type === "initialize") {
        queueMicrotask(() => {
          this.emit({ id: message.id, type: "ready", payload: { ready: true } });
        });
      }
    }

    terminate() {}

    emit(data) {
      for (const listener of this.listeners.message) {
        listener({ data });
      }
    }
  }

  window.Worker = ExplorerWorker;
  window.__resolveExplorerRequest = (index, payload) => {
    const messages = window.__explorerWorkerMessages.filter(
      (message) => message.type === "interpret",
    );
    const request = messages[index];
    if (!request) {
      throw new Error("No matching Explorer request.");
    }
    window.__explorerWorker.emit({
      id: request.id,
      type: "interpretation",
      payload,
    });
  };
})();
"""


def _open_mocked_explorer(page: Page, explorer_url: str) -> None:
    page.add_init_script(MOCK_WORKER)
    page.goto(explorer_url)
    expect(page.locator("#runtime-status")).to_contain_text("Ready")


def _result():
    from vbg_interpreter import interpret_vbg
    from vbg_interpreter.models import CurrentVbg, VbgExplorerRequest
    from vbg_interpreter.serialization import to_primitive

    return {"result": to_primitive(interpret_vbg(VbgExplorerRequest(CurrentVbg(ph=7.32))))}


def _ready(page, url):
    page.goto(url)
    expect(page.locator("#runtime-status")).to_contain_text("Ready", timeout=60000)


def _submit(page):
    page.locator("#interpret-button").click()
    expect(page.locator("#results-panel")).to_be_visible(timeout=30000)


def test_live_pyodide_singletons_progressive_chemistry_and_sbe(page, explorer_url):
    requests = []
    page.on("request", lambda req: requests.append(req))
    _ready(page, explorer_url)
    for field, value, text in [
        ("current-ph", "7.32", "7.32"),
        ("current-pco2", "55", "55"),
        ("current-hco3", "27", "27"),
        ("base-excess", "-2", "-2"),
        ("venous-saturation", "75", "75"),
    ]:
        page.locator("#reset-button").click()
        page.locator("#" + field).fill(value)
        _submit(page)
        # Each singleton reveals its conditional unit/basis controls; check their actual names.
        for control in page.locator(
            "#explorer-form input:visible, #explorer-form select:visible"
        ).all():
            expect(control).to_have_accessible_name(re.compile(r"\S"))
        expect(page.locator("#venous-content")).to_contain_text(text)
        # A lone observation cannot supply missing gas coordinates or a paired estimate.
        expect(page.locator("#venous-content .metric")).to_have_count(1)
        expect(page.locator("#arterial-content .metric")).to_have_count(
            1 if field in {"current-ph", "current-pco2"} else 0
        )
        expect(page.locator("#estimated-plot .coordinate-point")).to_have_count(0)
        expect(page.locator("#results-panel")).not_to_contain_text("outside the numerical domain")
        expect(page.locator("#chemistry-card")).to_be_hidden()
    page.locator("#reset-button").click()
    page.locator("#current-ph").fill("7.32")
    page.locator("#current-pco2").fill("55")
    _submit(page)
    expect(page.locator("#venous-content")).to_contain_text("28.3")
    expect(page.locator("#venous-content")).to_contain_text("2.6")
    for field, value in [("sodium", "140"), ("chloride", "105"), ("serum-total-co2", "24")]:
        page.locator("#" + field).fill(value)
    _submit(page)
    expect(page.locator("#chemistry-content")).to_contain_text("11.0 mmol/L")
    expect(page.locator("#chemistry-content")).to_contain_text("requires Albumin")
    page.locator("#albumin").fill("40")
    page.select_option("#chemistry-relationship", "SAME_CLINICAL_TIMEPOINT")
    _submit(page)
    expect(page.locator("#chemistry-content")).to_contain_text("These components reconstruct")
    expect(page.locator("#chemistry-content")).to_contain_text("37°C")
    assert page.evaluate("[localStorage.length,sessionStorage.length]") == [0, 0]
    assert all(req.method == "GET" and req.post_data is None for req in requests)
    assert all(req.url.startswith(explorer_url) for req in requests)
    assert page.url.rstrip("/") == explorer_url.rstrip("/")
    assert page.locator("#next-inputs li").count() <= 3


def test_live_fixed_estimates_farkas_and_matching_coordinate_plots(page, explorer_url):
    _ready(page, explorer_url)
    page.locator("#current-ph").fill("7.32")
    page.locator("#current-pco2").fill("55")
    _submit(page)
    expect(page.locator("#arterial-content")).to_contain_text("7.36")
    expect(page.locator("#arterial-content")).to_contain_text("50.0 mmHg")
    expect(page.locator("#arterial-content")).to_contain_text("Provisional gas-only interpretation")
    expect(page.locator("#known-plot figcaption")).to_contain_text("pH 7.32, CO₂ 55")
    expect(page.locator("#estimated-plot figcaption")).to_contain_text("pH 7.36, CO₂ 50")
    assert page.locator("#estimated-plot .agreement-whisker").count() == 0
    for attr in ("data-x-min", "data-x-max", "data-y-min", "data-y-max"):
        assert page.locator("#known-plot svg").get_attribute(attr) == page.locator(
            "#estimated-plot svg"
        ).get_attribute(attr)
    # Reference-cross coordinate mapping: [7,7.8] x [20,80], plot x=65..370/y=40..290.
    known = page.locator("#known-plot .coordinate-point")
    assert float(known.get_attribute("cx")) == pytest.approx(187)
    assert float(known.get_attribute("cy")) == pytest.approx(144.1666667)
    page.select_option("#sample-type", "PERIPHERAL")
    page.locator("#venous-saturation").fill("75")
    expect(page.locator("#results-panel")).to_be_hidden()
    _submit(page)
    expect(page.locator("#arterial-content")).to_contain_text("51.0")
    expect(page.locator("#arterial-content")).to_contain_text("41.8–59.8")
    expect(page.locator("#narrative-content")).to_contain_text("Applicability is unassessed")
    assert page.locator("#estimated-plot .agreement-whisker").count() == 3
    assert page.locator("#known-plot .agreement-whisker").count() == 0
    page.locator("#methods-card summary").first.click()
    expect(page.locator("#methods-content")).to_contain_text("0.22")
    expect(page.locator("#methods-content")).to_contain_text("+ 0.04")
    expect(page.locator("label[for=venous-saturation]")).to_contain_text(
        "Same-sample venous O₂ saturation — optional"
    )
    expect(page.locator("#methods-content")).not_to_contain_text("fixed paco2 offset")
    assert page.locator("#context-details").count() == 0
    assert page.locator(".notice").count() == 0
    assert (
        page.get_by_text(
            "Research and education only. Use synthetic values only.", exact=False
        ).count()
        == 1
    )
    page.locator("#venous-saturation").fill("")
    _submit(page)
    expect(page.locator("#estimated-plot figcaption")).to_contain_text("CO₂ 50")
    assert page.locator("#estimated-plot .agreement-whisker").count() == 0
    # kPa changes neither the measured plot coordinates nor the estimate.
    page.locator("#current-pco2").fill("7.332730262565")
    page.select_option("#current-pco2-unit", "kPa")
    _submit(page)
    expect(page.locator("#known-plot figcaption")).to_contain_text("CO₂ 55")
    expect(page.locator("#venous-content")).to_contain_text("7.3 kPa")
    # Rounding a tie differently could make the card and plot straddle a reference bound.
    page.select_option("#current-pco2-unit", "mmHg")
    page.locator("#current-ph").fill("7.345")
    page.locator("#current-pco2").fill("55.25")
    _submit(page)
    expect(page.locator("#known-plot figcaption")).to_contain_text("pH 7.34, CO₂ 55.2")
    expect(page.locator("#venous-content")).to_contain_text("7.34 pH units")
    expect(page.locator("#venous-content")).to_contain_text("55.2 mmHg")
    page.locator("#venous-saturation").fill("101")
    page.locator("#interpret-button").click()
    expect(page.locator("#form-errors")).to_contain_text("range")
    expect(page.locator("#results-panel")).to_be_hidden()


def test_reset_and_edit_invalidate_pending_response_and_keep_decimals(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    page.locator("#current-ph").fill("7.3200")
    page.locator("#interpret-button").click()
    assert page.evaluate("window.__explorerWorkerMessages.at(-1).input.current_vbg.ph") == "7.3200"
    page.locator("#reset-button").click()
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", _result())
    expect(page.locator("#results-panel")).to_be_hidden()
    expect(page.locator("#current-ph")).to_be_focused()
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    page.locator("#current-ph").fill("7.33")
    page.evaluate("payload => window.__resolveExplorerRequest(1,payload)", _result())
    expect(page.locator("#results-panel")).to_be_hidden()


def test_keyboard_conditional_controls_mobile_zoom_and_safe_renderer(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    expect(page.locator("#current-pco2-unit")).to_be_hidden()
    page.keyboard.press("Tab")
    expect(page.locator(".skip-link")).to_be_focused()
    page.keyboard.press("Enter")
    expect(page.locator("#main-content")).to_be_focused()
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    payload = _result()
    payload["result"]["unresolved_questions"].append(
        '<img src=x onerror="window.compromised=true">'
    )
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", payload)
    expect(page.locator("#uncertainty-content")).to_contain_text("<img")
    assert page.locator("#results-panel img").count() == 0
    assert page.evaluate("window.compromised === undefined")
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.evaluate("document.documentElement.style.fontSize = '200%'")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    expect(page.locator("#methods-card")).not_to_have_attribute("open", "")
    page.locator("#reset-button").click()
    expect(page.locator("#results-panel")).to_be_hidden()


def test_empty_form_invalid_input_and_unversioned_result(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    page.locator("#interpret-button").click()
    expect(page.locator("#form-errors")).to_contain_text("at least one")
    page.locator("#current-ph").fill("NaN")
    page.locator("#interpret-button").click()
    expect(page.locator("#form-errors")).to_contain_text("finite decimal")
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    page.evaluate("window.__resolveExplorerRequest(0,{result:{}})")
    expect(page.locator("#form-errors")).to_contain_text("could not be displayed safely")
    expect(page.locator("#results-panel")).to_be_hidden()


def test_complete_keyboard_cycle_and_runtime_retry(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    order = page.evaluate("""() => Array.from(document.querySelectorAll(
        'a[href],button,input,select,summary,[tabindex]')).filter(el =>
        !el.disabled && el.tabIndex >= 0 && el.getClientRects().length &&
        (!el.closest('details:not([open])') || el.tagName === 'SUMMARY')).map((el,i) => {
            el.dataset.tabOrder = String(i); return String(i);
        })""")
    page.locator(".skip-link").focus()
    for expected in order[1:]:
        page.keyboard.press("Tab")
        expect(page.locator(":focus")).to_have_attribute("data-tab-order", expected)
        assert (
            page.locator(":focus").evaluate("el => parseFloat(getComputedStyle(el).outlineWidth)")
            >= 2
        )
    page.evaluate(
        "window.__explorerWorker.listeners.error[0]({message:'Synthetic runtime failure'})"
    )
    expect(page.locator("#retry-engine")).to_be_visible()
    expect(page.locator("#assistive-status")).to_contain_text("unavailable")
    page.locator("#retry-engine").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#runtime-status")).to_contain_text("Ready")
    expect(page.locator("#retry-engine")).to_be_hidden()


def test_named_landmarks_targets_forced_colors_and_400_percent_text(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    from vbg_interpreter import interpret_vbg
    from vbg_interpreter.models import CurrentVbg, Pco2Unit, VbgExplorerRequest

    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    payload = {
        "result": interpret_vbg(
            VbgExplorerRequest(CurrentVbg(ph=7.32, pco2=55, pco2_unit=Pco2Unit.MMHG))
        ).to_dict()
    }
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", payload)
    page.emulate_media(reduced_motion="reduce", forced_colors="active")
    for element in page.locator(
        "input:visible,select:visible,button:visible,summary:visible"
    ).all():
        box = element.bounding_box()
        assert box["height"] >= 44
    assert page.evaluate(r"""() =>
        Array.from(document.querySelectorAll('[aria-labelledby]')).every(el =>
            el.getAttribute('aria-labelledby').split(/\s+/).every(id =>
                document.getElementById(id)?.textContent.trim()))""")
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("document.documentElement.style.fontSize = '400%'")
    for font in ("system-ui", "Verdana, sans-serif"):
        page.evaluate("font => document.documentElement.style.fontFamily = font", font)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


@pytest.mark.parametrize("ph,co2", [(7.0, 20), (7.8, 80), (6.8, 120), (8.2, 10)])
def test_coordinate_extents_reference_cross_and_no_clipped_points(page, explorer_url, ph, co2):
    from vbg_interpreter import interpret_vbg
    from vbg_interpreter.models import CurrentVbg, Pco2Unit, VbgExplorerRequest

    _open_mocked_explorer(page, explorer_url)
    page.locator("#current-ph").fill(str(ph))
    page.locator("#interpret-button").click()
    result = interpret_vbg(VbgExplorerRequest(CurrentVbg(ph=ph, pco2=co2, pco2_unit=Pco2Unit.MMHG)))
    page.evaluate(
        "payload => window.__resolveExplorerRequest(0,payload)", {"result": result.to_dict()}
    )
    for id in ("known-plot", "estimated-plot"):
        svg = page.locator(f"#{id} svg")
        assert float(svg.get_attribute("data-x-min")) <= min(ph, 7)
        assert float(svg.get_attribute("data-x-max")) >= max(ph + 0.04, 7.8)
        assert float(svg.get_attribute("data-y-min")) <= min(co2 - 5, 20)
        assert float(svg.get_attribute("data-y-max")) >= max(co2, 80)
        assert page.locator(f"#{id} .reference-line").count() == 2
        shape = page.locator(f"#{id} .coordinate-point")
        if id == "known-plot":
            x, y = float(shape.get_attribute("cx")), float(shape.get_attribute("cy"))
        else:
            x, y = float(shape.get_attribute("x")) + 6, float(shape.get_attribute("y")) + 6
        assert 65 <= x <= 370 and 40 <= y <= 290
    for width in (390, 320):
        page.set_viewport_size({"width": width, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_linked_compensation_uses_each_scenarios_own_range(page, explorer_url, output_path):
    _ready(page, explorer_url)
    page.select_option("#sample-type", "PERIPHERAL")
    page.locator("#current-ph").fill("7.21")
    page.locator("#current-pco2").fill("29")
    page.locator("#venous-saturation").fill("75")
    _submit(page)

    panel = page.locator("#co2-scenarios")
    radios = panel.get_by_role("radio")
    readout = panel.get_by_role("status")
    expect(radios).to_have_count(3)
    expect(radios.nth(1)).to_be_checked()
    expect(readout).to_contain_text("22.5–26.5 mmHg")
    fixed = page.locator("#known-plot, #estimated-plot figcaption, #narrative-content")
    original = fixed.all_inner_texts()
    square = page.locator("#estimated-plot .coordinate-point")
    point_y = square.get_attribute("y")
    marker = page.locator("#estimated-plot .scenario-highlight")
    # Clicking and moving focus can scroll the page. Compare in the plot's own coordinates.
    origin = marker.get_attribute("cx")
    start = float(marker.get_attribute("cy"))
    assert start == pytest.approx(float(point_y) + 6)
    # Independent reference values from the synthetic case in INTERPRETATION_SPEC.
    for i, co2, bicarbonate, interval, comparison in (
        (0, "15.8", "6.9", "16.4–20.4", "below"),
        (1, "25.0", "11.0", "22.5–26.5", "within"),
        (2, "33.8", "14.8", "28.2–32.2", "above"),
    ):
        if i == 0:
            radios.first.click()
        else:
            page.keyboard.press("ArrowDown")
        expect(radios.nth(i)).to_be_checked()
        expect(radios.nth(i)).to_be_focused()
        for value in (f"{co2} mmHg", f"{bicarbonate} mmol/L", f"{interval} mmHg", comparison):
            expect(readout).to_contain_text(value)
        assert marker.get_attribute("cx") == origin
        current = float(marker.get_attribute("cy"))
        assert (current > start, current < start) == (i == 0, i == 2)
        assert fixed.all_inner_texts() == original
        assert square.get_attribute("y") == point_y
        expect(page.locator("#arterial-content")).to_contain_text("25.0 mmHg")
        # The rendered mark must agree with the text even when the two are very close.
        bar = panel.locator(".expected-range").nth(i).bounding_box()
        dot = panel.locator(".scenario-point").nth(i).bounding_box()
        center = dot["x"] + dot["width"] / 2
        assert (center < bar["x"], center > bar["x"] + bar["width"]) == (i == 0, i == 2)

    for width in (1280, 390, 320):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        page.locator("#arterial-card").screenshot(path=Path(output_path) / f"linked-{width}.png")
    page.emulate_media(forced_colors="active", reduced_motion="reduce")
    radios.nth(1).press("Space")
    expect(readout).to_contain_text("within")
    page.evaluate("document.documentElement.style.fontSize = '200%'")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.keyboard.press("ArrowDown")
    expect(radios.last).to_be_in_viewport()
    expect(radios.last).to_have_css("outline-style", "solid")
    expect(readout).to_contain_text("above")
    panel.screenshot(path=Path(output_path) / "linked-large-text.png")
    page.evaluate("document.documentElement.style.fontSize = ''")
    page.locator("#current-ph").fill("7.10")
    expect(radios).to_have_count(0)
    page.locator("#current-pco2").fill("100")
    _submit(page)
    expect(radios.nth(1)).to_be_checked()
    expect(panel).to_contain_text("No change in the tested")
    expect(panel).to_contain_text("full robustness remain unassessed")
    page.locator("#reset-button").click()
    expect(panel).to_have_count(0)
    expect(marker).to_have_count(0)


def test_compensation_rounding_and_changes_of_compared_quantity(page, explorer_url):
    _ready(page, explorer_url)
    page.select_option("#sample-type", "PERIPHERAL")
    page.locator("#venous-saturation").fill("75")
    panel = page.locator("#co2-scenarios")
    readout = panel.get_by_role("status")

    # At one decimal place both the estimate and the lower limit display as 17.5.
    page.locator("#current-ph").fill("7.21")
    page.locator("#current-pco2").fill("21.5")
    _submit(page)
    for fragment in ("17.54 mmHg", "below", "17.5414", "full precision"):
        expect(readout).to_contain_text(fragment)
    for details in ("#narrative-content details", "#arterial-content", "#co2-scenarios details"):
        expect(page.locator(details)).to_contain_text("17.5414")
        expect(page.locator(details)).not_to_contain_text("17.5 vs expected 17.5")

    # All three are within range, but the last row compares a different quantity.
    page.locator("#current-ph").fill("7.28")
    page.locator("#current-pco2").fill("46")
    _submit(page)
    expect(panel.locator(".expected-range")).to_have_count(2)
    expect(readout).to_contain_text("metabolic acidosis")
    panel.get_by_role("radio").last.click()
    expect(readout).to_contain_text("respiratory acidosis")
    expect(readout).to_contain_text("HCO₃⁻")
    expect(readout).to_contain_text("within")
    expect(readout).not_to_contain_text("Winter")

    page.locator("#current-ph").fill("7.30")
    page.locator("#current-pco2").fill("45")
    _submit(page)
    expect(readout).to_contain_text("acidemia with unclear dominant process")
    expect(readout).to_contain_text("No single dominant Boston process")
    expect(page.locator("#results-panel")).not_to_contain_text("Near-normal pH does not exclude")


def test_incomplete_scenario_keeps_usable_text_without_full_comparison(page, explorer_url):
    _open_mocked_explorer(page, explorer_url)
    result = json.loads((PROJECT_ROOT / "docs/examples/result-v6.json").read_text())
    sensitivity = result["interpretation_sensitivity"]
    sensitivity.update(status="INCOMPLETE", summary="CO2 scenario sensitivity is incomplete.")
    sensitivity["scenarios"][0].update(status="MODEL_DOMAIN_REFUSAL", hco3=None, assessment={})
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", {"result": result})
    expect(page.locator("#estimated-plot .coordinate-point")).to_be_visible()
    expect(page.locator("#co2-scenarios")).to_have_count(0)
    fallback = page.locator("#arterial-content")
    expect(fallback).to_contain_text("sensitivity is incomplete")
    expect(fallback).to_contain_text("28.8 mmol/L")
    expect(fallback).not_to_contain_text("null")
    expect(fallback).not_to_contain_text("undefined")


@pytest.mark.parametrize("asset", ["figures.js", "figures.css"])
def test_unavailable_figures_leave_results_readable(page, explorer_url, asset):
    page.route(f"**/assets/figures/{asset}", lambda route: route.abort())
    _ready(page, explorer_url)
    page.locator("#current-ph").fill("7.21")
    page.locator("#current-pco2").fill("29")
    page.locator("#venous-saturation").fill("75")
    _submit(page)
    expect(page.locator("#arterial-content")).to_contain_text("25.0 mmHg")
    expect(page.locator("#estimated-plot")).to_contain_text("unavailable")
    expect(page.locator("#arterial-content")).to_contain_text("33.8 mmHg")
    expect(page.locator("#co2-scenarios")).to_have_count(0)
    page.get_by_text("Tested CO₂ scenarios", exact=True).click()
    expect(page.locator("#arterial-content section details")).to_contain_text("Winter")
    expect(page.locator("#form-errors")).to_be_hidden()


def test_late_figure_load_cannot_restore_an_edited_result(page, explorer_url):
    held = []
    page.route("**/assets/figures/figures.js", lambda route: held.append(route))
    _open_mocked_explorer(page, explorer_url)
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    result = json.loads((PROJECT_ROOT / "docs/examples/result-v6.json").read_text())
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", {"result": result})
    expect(page.locator("#arterial-content")).to_contain_text("51.0 mmHg")
    page.locator("#current-ph").fill("7.34")
    with page.expect_response("**/assets/figures/figures.js"):
        held[0].continue_()
    page.locator("#interpret-button").click()
    page.evaluate("payload => window.__resolveExplorerRequest(1,payload)", _result())
    expect(page.locator("#known-plot .direction-region")).to_be_visible()
    expect(page.locator("#co2-scenarios")).to_have_count(0)
    expect(page.locator("#estimated-plot .coordinate-point")).to_have_count(0)


def test_live_sample_policy_sensitivity_albumin_and_bmp_discrepancy(page, explorer_url):
    _ready(page, explorer_url)
    expect(page.locator("#sample-type")).to_have_value("UNKNOWN")
    page.locator("#current-ph").fill("7.21")
    page.locator("#current-pco2").fill("29")
    page.locator("#venous-saturation").fill("75")
    for sample in ("UNKNOWN", "CENTRAL", "PERIPHERAL"):
        page.select_option("#sample-type", sample)
        _submit(page)
        expect(page.locator("#narrative-content")).to_contain_text("sample " + sample.lower())
        if sample != "CENTRAL":
            expect(page.locator("#narrative-content")).to_contain_text("not robust")
            expect(page.locator("#arterial-content")).to_contain_text("25.0 mmHg")
            assert page.locator("#estimated-plot .agreement-whisker").count() == 3
            expect(page.locator("#co2-scenarios").get_by_role("radio")).to_have_count(3)
        else:
            expect(page.locator("#co2-scenarios")).to_have_count(0)
            expect(page.locator("#narrative-content")).to_contain_text("Central sample:")
            expect(page.locator("#arterial-content")).to_contain_text("24.0 mmHg")
            assert page.locator("#estimated-plot .agreement-whisker").count() == 0
    for field, value in [
        ("current-ph", "7.36"),
        ("current-pco2", "45"),
        ("sodium", "140"),
        ("chloride", "100"),
        ("serum-total-co2", "12"),
        ("albumin", "4"),
    ]:
        page.locator("#" + field).fill(value)
    page.select_option("#albumin-unit", "g/dL")
    _submit(page)
    expect(page.locator("#chemistry-content")).to_contain_text("-13.4 mmol/L")
    expect(page.locator("#chemistry-content")).to_contain_text("HH from measured venous pH")
    expect(page.locator("#chemistry-content")).to_contain_text("4.0 g/dL")
    expect(page.locator("#narrative-content")).to_contain_text("Large discrepancy")
    page.select_option("#albumin-unit", "g/L")
    expect(page.locator("#results-panel")).to_be_hidden()
    assert page.locator("#narrative-content").text_content() == ""
    assert page.locator(".direction-region").count() == 0


@pytest.mark.parametrize(
    "ph,co2,axis",
    [
        ("7.46", "", "ph"),
        ("", "30", "pco2"),
        ("7.80", "", "ph"),
        ("", "20", "pco2"),
        ("732", "55", "pco2"),
        ("7.32", "1000", "ph"),
    ],
)
def test_partial_shading_uses_only_usable_measured_axes(page, explorer_url, ph, co2, axis):
    from vbg_interpreter import interpret_vbg
    from vbg_interpreter.models import CurrentVbg, Pco2Unit, VbgExplorerRequest

    _open_mocked_explorer(page, explorer_url)
    page.locator("#current-ph").fill(ph)
    page.locator("#current-pco2").fill(co2)
    page.locator("#interpret-button").click()
    r = interpret_vbg(
        VbgExplorerRequest(
            CurrentVbg(
                ph=float(ph) if ph else None,
                pco2=float(co2) if co2 else None,
                pco2_unit=Pco2Unit.MMHG if co2 else None,
            )
        )
    )
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", {"result": r.to_dict()})
    assert page.locator("#known-plot .coordinate-point").count() == 0
    assert page.locator("#known-plot .direction-region").count() == 1
    assert page.locator("#known-plot .direction-guide").count() == 1
    region = page.locator("#known-plot .direction-region")
    assert float(region.get_attribute("width" if axis == "ph" else "height")) > 0
    assert float(region.get_attribute("height" if axis == "ph" else "width")) == (
        250 if axis == "ph" else 305
    )
    expect(page.locator("#known-plot")).to_contain_text(
        "not a guaranteed bound or probability region"
    )
    assert page.locator("#estimated-plot .coordinate-point").count() == 0
    original = page.locator("#narrative-content").text_content()
    for width in (320, 390, 1400):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.locator("#narrative-content").text_content() == original
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    if r.input_observations:
        expect(page.locator("#input-observations")).to_contain_text("finite arithmetic is retained")
    page.locator("#reset-button").click()
    assert page.locator("#input-observations").text_content() == ""
    assert page.locator("#known-plot").text_content() == ""


def test_shading_geometry_equality_whisker_and_positive_co2_viewport(page, explorer_url):
    from vbg_interpreter import interpret_vbg
    from vbg_interpreter.models import (
        CurrentVbg,
        Pco2Unit,
        SampleType,
        SaturationInput,
        SaturationUnit,
        VbgExplorerRequest,
    )

    _open_mocked_explorer(page, explorer_url)
    page.locator("#current-ph").fill("7.32")
    page.locator("#interpret-button").click()
    r = interpret_vbg(
        VbgExplorerRequest(
            CurrentVbg(
                ph=7.32,
                pco2=55,
                pco2_unit=Pco2Unit.MMHG,
                sample_type=SampleType.PERIPHERAL,
                venous_o2_saturation=SaturationInput(100, SaturationUnit.PERCENTAGE_POINTS),
            )
        )
    )
    page.evaluate("payload => window.__resolveExplorerRequest(0,payload)", {"result": r.to_dict()})
    marker = page.locator("#known-plot .coordinate-point")
    region = page.locator("#known-plot .direction-region")
    assert float(region.get_attribute("x")) == float(marker.get_attribute("cx"))
    assert float(region.get_attribute("y")) == float(marker.get_attribute("cy"))
    assert page.locator("#known-plot .direction-guide").count() == 2
    assert page.locator("#known-plot .direction-arrow").count() == 2
    assert page.locator("#estimated-plot .agreement-whisker").count() == 3
    expect(page.locator("#narrative-content")).to_contain_text("Farkas point lies above")
    expect(page.locator("#estimated-plot")).to_contain_text("pH uncertainty is not quantified")
    page.emulate_media(forced_colors="active")
    assert page.locator(".direction-hatch").evaluate("el => getComputedStyle(el).stroke") != "none"
    page.locator("#current-pco2").fill("5")
    page.locator("#interpret-button").click()
    low = interpret_vbg(VbgExplorerRequest(CurrentVbg(ph=7.32, pco2=5, pco2_unit=Pco2Unit.MMHG)))
    page.evaluate(
        "payload => window.__resolveExplorerRequest(1,payload)", {"result": low.to_dict()}
    )
    assert float(page.locator("#known-plot svg").get_attribute("data-y-min")) == 0
    assert page.locator("[data-direction=lower-co2]").count() == 0
