"""Stage 6: one-at-a-time sensitivity of each persona's top-ranked option, with rank-flip points.

For each assumption the sweep re-runs stages 3 to 5 across a grid and records which option ranks first. A flip point
is reported as the pair of adjacent grid values between which the winner changes (so it is exact to one grid step).
Nothing here changes the model; the defaults come from the config files. Run: .venv/bin/python -m src.sensitivity
"""
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.benchmark import benchmark
from src.comparables import load_config as load_comparables_config, load_resales
from src.household import ROOT, evaluate_persona, load_yaml
from src.scoring import normalised, score_options

NO_PASS = "no option meets the must-haves"
REPORT_PATH = ROOT / "agent_generated" / "outputs" / "sensitivity_report.md"


@dataclass
class Sweep:
    key: str
    label: str
    grid: list
    default: float
    fmt: str = "{:g}"


def cached_benchmark():
    """benchmark() memoised on what actually changes its answer, so sweeps that don't touch the data run fast."""
    cache = {}

    def fn(resales, town, flat_type, area, cfg, streets=None):
        key = (town, flat_type, area, tuple(streets or ()), cfg["lease_matched_min_years"])
        if key not in cache:
            cache[key] = benchmark(resales, town, flat_type, area, cfg, streets=streets)
        return cache[key]
    return fn


def winner(persona, resales, a, cfg, sc, weights, bench_fn, bto_discount=None):
    rows = evaluate_persona(persona, resales, a, cfg=cfg, bto_discount=bto_discount, bench_fn=bench_fn)
    ranked = score_options(rows, persona, weights, sc, a, cfg)
    return ranked[0]["option"], ranked[0]["meets_musts"]


def sweeps(a: dict, cfg: dict, sc: dict, persona: dict) -> list[Sweep]:
    d_disc = a["bto_price_discount"]["value"]
    d_wait = a["bto_waiting_time"]["months_launch_to_key_collection"]["value"]
    d_rate = a["hdb_housing_loan"]["interest_rate_pa"]["value"]
    out = [
        Sweep("bto_discount", "BTO price discount vs resale-equivalent", [round(x, 2) for x in np.arange(0, 0.601, 0.01)], d_disc, "{:.0%}"),
        Sweep("build_months", "BTO build time, launch to key collection (months)", list(range(24, 67)), d_wait),
        Sweep("interest_rate", "HDB loan interest rate (p.a.)", [round(x, 4) for x in np.arange(0.01, 0.0601, 0.001)], d_rate, "{:.1%}"),
        Sweep("lease_matched_min_years", "Lease-matched benchmark threshold (years)", list(range(60, 96)), cfg["lease_matched_min_years"]),
        Sweep("savings", "Household savings ($)", list(range(20000, 300001, 5000)), persona["savings"], "${:,.0f}"),
    ]
    if persona.get("min_remaining_lease_years") is not None:
        out.append(Sweep("min_lease", "Persona minimum remaining lease (years)", list(range(60, 100)), persona["min_remaining_lease_years"]))
    w = normalised(sc["weights"])
    for k in w:
        out.append(Sweep(f"weight_{k}", f"Weight on {k} (others rescaled in proportion)", [round(x, 2) for x in np.arange(0, 1.001, 0.01)], round(w[k], 2), "{:.2f}"))
    return out


def run_point(sw: Sweep, v, persona, resales, a, cfg, sc, bench_fn):
    p, a2, c2, weights, disc = persona, a, cfg, sc["weights"], None
    if sw.key == "bto_discount":
        disc = v
    elif sw.key == "build_months":
        a2 = deepcopy(a); a2["bto_waiting_time"]["months_launch_to_key_collection"]["value"] = v
    elif sw.key == "interest_rate":
        a2 = deepcopy(a); a2["hdb_housing_loan"]["interest_rate_pa"]["value"] = v
    elif sw.key == "lease_matched_min_years":
        c2 = {**cfg, "lease_matched_min_years": v}
    elif sw.key == "savings":
        p = {**persona, "savings": v}
    elif sw.key == "min_lease":
        p = {**persona, "min_remaining_lease_years": v}
    elif sw.key.startswith("weight_"):
        k = sw.key[len("weight_"):]
        base = normalised(sc["weights"])
        rest = sum(x for n, x in base.items() if n != k)
        weights = {n: (v if n == k else (1 - v) * x / rest) for n, x in base.items()}
    return winner(p, resales, a2, c2, sc, weights, bench_fn, disc)


def analyse(persona, resales, a, cfg, sc, bench_fn) -> list[dict]:
    results = []
    for sw in sweeps(a, cfg, sc, persona):
        wins = [run_point(sw, v, persona, resales, a, cfg, sc, bench_fn) for v in sw.grid]
        names = [w[0] if w[1] else NO_PASS for w in wins]   # if nothing meets the must-haves, the top option is not a recommendation
        flips = [(sw.grid[i], sw.grid[i + 1], names[i], names[i + 1]) for i in range(len(names) - 1) if names[i] != names[i + 1]]
        results.append({"sweep": sw, "winners": names, "flips": flips,
                        "default_winner": run_point(sw, sw.default, persona, resales, a, cfg, sc, bench_fn)[0]})
    return results


def short(name: str) -> str:
    return name.replace("Buy resale now, ", "Resale: ").replace(" 4 ROOM", "")


def render(personas, resales, a, cfg, sc) -> str:
    lines = ["# Sensitivity analysis (stage 6)", "",
             "> **Provenance:** AI-generated (Claude Code), first written 2026-10-21, regenerated by `python -m src.sensitivity` (discount default 0.38 with its backtest band since 2026-11-14). Derives from `config/assumptions.yaml`, `config/comparables.yaml`, `config/scoring.yaml`, `config/personas.yaml` and the frozen resale data. Regenerated on each run.", "",
             "One assumption is varied at a time; everything else stays at its default. \"Top option\" is the rank-1 option. A flip is reported between two adjacent grid values, so it is exact to one grid step. The model is unchanged by this analysis.", ""]
    for per in personas:
        bf = cached_benchmark()
        res = analyse(per, resales, a, cfg, sc, bf)
        lines += [f"## {per['id']} {per['name']}", "",
                  f"Default top option: **{short(res[0]['default_winner'])}**", "",
                  "| Assumption | Default | Top option holds across the grid? | Rank-flip points |", "|---|---|---|---|"]
        for r in res:
            sw = r["sweep"]
            holds = "yes, no flips" if not r["flips"] else "no"
            band = a["bto_price_discount"].get("band") if sw.key == "bto_discount" else None
            inside = (lambda x, y: band is not None and band[0] <= y and x <= band[1])
            flips = "; ".join(f"{sw.fmt.format(x)} to {sw.fmt.format(y)}: {short(f)} to {short(t)}"
                              + (" (**inside the calibrated band**)" if inside(x, y) else "")
                              for x, y, f, t in r["flips"]) or "none"
            default = sw.fmt.format(sw.default) + (f" (calibrated band {band[0]:.0%} to {band[1]:.0%})" if band else "")
            lines.append(f"| {sw.label} | {default} | {holds} | {flips} |")
        lines += [""]
    lines += ["## Reading this", "",
              "- A flip point near the default means the recommendation is fragile to that assumption; a flip far away, or none, means it is robust.",
              "- The weights are changed one at a time with the other two rescaled in proportion; joint changes are not explored.",
              "- Grids: discount 0 to 60% (1 pt), build time 24 to 66 months, rate 1% to 6% (0.1 pt), lease threshold 60 to 95 years, savings $20K to $300K ($5K), minimum lease 60 to 99 years, weights 0 to 1 (0.01).", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    personas = load_yaml("personas.yaml")["personas"]
    text = render(personas, load_resales(), load_yaml("assumptions.yaml"), load_comparables_config(), load_yaml("scoring.yaml"))
    REPORT_PATH.write_text(text)
    print(text)
