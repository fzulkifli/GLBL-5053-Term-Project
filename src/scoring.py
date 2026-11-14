"""Stage 5: transparent fit score for each option, from stage 4 rows. Deterministic; parameters in config/scoring.yaml.

Three criteria, each in [0, 1]: affordability, waiting time, region (town level). Score = weighted sum.
Must-haves (eligible at this income, affordable, within the wait limit, at or above the minimum remaining lease) decide rank first; the score orders options within each group.
"""
from src.comparables import load_config as load_comparables_config
from src.household import load_yaml


def normalised(weights: dict) -> dict:
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("weights must have a positive sum")
    return {k: v / total for k, v in weights.items()}


def affordability_score(row: dict, persona: dict, a: dict) -> float:
    if row.get("price") is None or not row.get("affordable"):
        return 0.0
    cap = a["hdb_housing_loan"]["msr_max_share_of_gross_income"]["value"]
    cash = 1 - row["upfront_required"] / persona["savings"]
    pay = 1 - row["msr_share"] / cap
    return min(1.0, max(0.0, (cash + pay) / 2))


def waiting_score(row: dict, sc: dict) -> float:
    return min(1.0, max(0.0, 1 - row["wait_months"] / sc["waiting"]["max_months"]))


def region_score(row: dict, persona: dict, sc: dict, comp_cfg: dict) -> float:
    pref, town = persona["preferred_town"], row["town"]
    if town == pref:
        return sc["region"]["same_town"]
    nb = comp_cfg["neighbours"]
    if town in nb.get(pref, []) or pref in nb.get(town, []):
        return sc["region"]["neighbour_town"]
    return sc["region"]["other"]


def score_options(rows: list[dict], persona: dict, weights: dict | None = None, sc: dict | None = None,
                  a: dict | None = None, comp_cfg: dict | None = None) -> list[dict]:
    """Return rows with criterion scores, total, must-have flag and rank (1 = best), best first."""
    sc = sc or load_yaml("scoring.yaml")
    a = a or load_yaml("assumptions.yaml")
    comp_cfg = comp_cfg or load_comparables_config()
    w = normalised(weights or sc["weights"])
    out = []
    for r in rows:
        crit = {"affordability": affordability_score(r, persona, a),
                "waiting": waiting_score(r, sc),
                "region": region_score(r, persona, sc, comp_cfg)}
        out.append({**r, **{f"score_{k}": v for k, v in crit.items()},
                    "score": sum(w[k] * crit[k] for k in w),
                    "meets_musts": bool(r.get("affordable")) and bool(r["wait_ok"]) and bool(r.get("lease_ok", True))
                                   and bool(r.get("eligible_ok", True))})
    out.sort(key=lambda x: (not x["meets_musts"], -x["score"]))
    for i, r in enumerate(out, 1):
        r["rank"] = i
    return out


def parse_weights(argv: list[str] | None = None, defaults: dict | None = None) -> dict:
    """Weights from the command line (any subset); unset criteria keep their config default. Normalised later."""
    import argparse
    base = defaults or load_yaml("scoring.yaml")["weights"]
    ap = argparse.ArgumentParser(description="Rank options for each persona with adjustable criterion weights.")
    for k, v in base.items():
        ap.add_argument(f"--{k}", type=float, default=v, help=f"weight for {k} (default {v}); weights are normalised")
    return vars(ap.parse_args(argv))


if __name__ == "__main__":
    import pandas as pd
    from src.household import evaluate_persona
    pd.set_option("display.width", 250)
    weights = parse_weights()
    print("weights (normalised):", {k: round(v, 3) for k, v in normalised(weights).items()})
    for per in load_yaml("personas.yaml")["personas"]:
        df = pd.DataFrame(score_options(evaluate_persona(per), per, weights))
        print(f"\n{per['id']} {per['name']}")
        print(df[["rank", "option", "meets_musts", "lease_ok", "remaining_lease_years", "score_affordability", "score_waiting", "score_region", "score"]]
              .round(3).to_string(index=False))
