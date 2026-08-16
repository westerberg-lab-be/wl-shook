"""Collect the strategy benchmark results and rank them honestly.

    python3 hardware/gen/router_compare.py [results_dir]

RANKING RULE, stated before the numbers so it cannot be fitted to them:

  1. **Electrical DRC violations first.** A method with clearance violations or shorts has not
     routed the board, it has drawn on it. Unrouted-net count is meaningless until this is
     zero, and any method that trades legality for completeness ranks last regardless of how
     good its other numbers look.
  2. **Then unrouted nets** -- the actual objective.
  3. **Then vias**, as the tiebreak. On a two-layer analog board every via is a hole in the
     ground plane, so fewer is genuinely better and not merely tidier.

Wall-clock is reported but deliberately does NOT rank: these runs were executed in parallel on
a shared machine, so the times are indicative rather than controlled.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ELECTRICAL = {"clearance", "shorting_items", "via_dangling", "hole_clearance",
              "copper_edge_clearance", "hole_to_hole", "solder_mask_bridge"}


def main(d: Path) -> int:
    rows = []
    for f in sorted(d.glob("*.json")):
        if f.name.endswith(".drc.json"):
            continue
        rows.append(json.loads(f.read_text()))
    if not rows:
        print(f"no results in {d}")
        return 1

    rows.sort(key=lambda r: (r["electrical_violations"], r["unrouted_nets"], r["vias"]))

    w = max(len(r["method"]) for r in rows)
    print(f"{'method':<{w}}  {'unrouted':>8}  {'elec':>5}  {'unconn':>6}  "
          f"{'vias':>5}  {'track mm':>8}  {'sec':>6}  converged")
    print("-" * (w + 60))
    for r in rows:
        conv = "" if r["pf_converged"] is None else (
            f"yes, {r['pf_iters']} iters" if r["pf_converged"] else f"NO ({r['pf_iters']} iters)")
        flag = "" if r["electrical_violations"] == 0 else "  <-- ILLEGAL"
        print(f"{r['method']:<{w}}  {r['unrouted_nets']:>8}  {r['electrical_violations']:>5}  "
              f"{r['unconnected_items']:>6}  {r['vias']:>5}  {r['track_mm']:>8.0f}  "
              f"{r['seconds']:>6.0f}  {conv}{flag}")

    print("\nnon-electrical violations (cosmetic or by-design), for completeness:")
    for r in rows:
        other = {k: v for k, v in r["violations"].items() if k not in ELECTRICAL}
        print(f"   {r['method']:<{w}}  {other}")

    legal = [r for r in rows if r["electrical_violations"] == 0]
    print()
    if not legal:
        print("NO METHOD PRODUCED A LEGAL BOARD -- every one has electrical violations, so the")
        print("unrouted-net column above ranks nothing. Fix legality before reading it.")
        return 0
    best = legal[0]
    print(f"BEST LEGAL: {best['method']} -- {best['unrouted_nets']} unrouted, "
          f"{best['vias']} vias, {best['track_mm']:.0f} mm")

    # what each individual technique bought, isolated against the baseline
    base = next((r for r in rows if r["method"] == "greedy"), None)
    if base:
        print(f"\nagainst the `greedy` baseline ({base['unrouted_nets']} unrouted, "
              f"{base['electrical_violations']} electrical):")
        for r in rows:
            if r["method"] == "greedy":
                continue
            d_un = r["unrouted_nets"] - base["unrouted_nets"]
            d_el = r["electrical_violations"] - base["electrical_violations"]
            print(f"   {r['method']:<{w}}  unrouted {d_un:+3d}   electrical {d_el:+3d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/tmp/routerbench")))
