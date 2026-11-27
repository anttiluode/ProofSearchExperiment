"""Replay the pilot and independently switch accounting, priority and dominance."""

import json
from pathlib import Path

from benchmark import BUDGETS, MODES, PRELUDE, lean, statement
from corpus import FAMILIES, generate
from router import pilot_search, search

ARMS = {
    "pilot_plain": ("both", dict(legacy_queue=True)),
    "pilot_clock": ("both_clock", dict(legacy_queue=True, rank_debt=False)),
    "clean_plain": ("both", {}),
    "clean_old_rank": ("both_clock", dict(rank_debt=False)),
    "rank_only": ("both_clock", dict(apply_debt_ceiling=False, dominance_debt=False)),
    "clean_full": ("both_clock", {}),
}


def main():
    folder = Path("run")
    folder.mkdir(exist_ok=True)
    pilot = json.loads(Path("results/pilot.json").read_text())
    historical = {(r["case"], r["budget"], r["mode"]): r for r in pilot["rows"]}
    certs = set()
    rows = []
    for family in FAMILIES:
        for seed in range(101, 107):
            for reversed_edge in (False, True):
                p = generate(family, seed, reversed_edge)
                case = f"{family}_{seed}_{'reversed' if reversed_edge else 'positive'}"
                for budget in BUDGETS:
                    for mode in MODES:
                        old = historical[case, budget, mode]
                        term, stats = pilot_search(p, mode, budget)
                        assert (term is not None) == (old["status"] == "checked")
                        assert all(stats[k] == old[k] for k in stats if k in old)
                        if term:
                            certs.update(
                                statement(p, renamed) + "exact " + term.lean()
                                for renamed in (False, True)
                            )
                    for name, (mode, options) in ARMS.items():
                        term, stats = search(p, mode, budget, **options)
                        if term:
                            assert not reversed_edge
                            certs.update(
                                statement(p, renamed) + "exact " + term.lean()
                                for renamed in (False, True)
                            )
                        charged_stale = stats["stale_pops"] if options.get("legacy_queue") else 0
                        assert stats["attempts"] == (
                            stats["forward_attempts"] + stats["live_backward"] + charged_stale
                        )
                        if not options.get("legacy_queue"):
                            assert stats["stale_wakeups"] == 0
                        rows.append(
                            dict(
                                case=case, budget=budget, arm=name, solved=term is not None, **stats
                            )
                        )
    source = folder / "QueueCertificates.lean"
    source.write_text(PRELUDE + "\n\n".join(sorted(certs)) + "\n", encoding="utf-8")
    code, diagnostics, _ = lean(source)
    if code or diagnostics:
        raise RuntimeError(diagnostics[:2])
    result = dict(pilot_replayed=480, checked_certificates=len(certs), rows=rows)
    (folder / "queue_audit.json").write_text(json.dumps(result, separators=(",", ":")) + "\n")
    for arm in ARMS:
        print(
            arm,
            [
                sum(r["solved"] for r in rows if r["arm"] == arm and r["budget"] == n)
                for n in BUDGETS
            ],
        )
    for r in rows:
        if r["case"] in {f"cycle_{s}_positive" for s in (101, 103, 105)} and r["budget"] == 1024:
            print(r["case"], r["arm"], r["attempts"], r["stale_pops"], r["stale_wakeups"])


if __name__ == "__main__":
    main()
