"""Run from the repository root after 'lake build Aesop'. Python 3.10+."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import time

from corpus import FAMILIES, generate, reachable
from router import pilot_search as search

MODES = ("back", "back_clock", "forward", "both", "both_clock")
BUDGETS = (256, 1024)
PRELUDE = "import Aesop\nset_option autoImplicit false\nset_option linter.unusedVariables false\nset_option maxHeartbeats 400000\n"
AESOP = ("aesop (config := { maxRuleApplications := 256, terminal := true }) "
         "(add unsafe 50% apply joinR) (add unsafe 50% apply liftR)")


def statement(problem, renamed=False):
    names = [f"v{problem.size-i}" if renamed else f"x{i}" for i in range(problem.size)]
    rel = ("R", "Raw")
    def atom(a):
        p, x, y = a
        return f"{rel[p]} {names[x]} {names[y]}"
    lines = [f"example (A : Type) (R Raw : A → A → Prop) ({' '.join(names)} : A)",
             "    (joinR : ∀ {x y z : A}, R x y → R y z → R x z)",
             "    (liftR : ∀ {x y : A}, Raw x y → R x y)"]
    lines.extend(f"    (h{i} : {atom(a)})" for i, a in enumerate(problem.facts))
    return "\n".join(lines) + f" : {atom(problem.goal)} := by\n  "


def lean(path):
    start = time.perf_counter()
    proc = subprocess.run(["lake", "env", "lean", "--json", str(path)],
                          capture_output=True, text=True, encoding="utf-8", timeout=180)
    diagnostics = [json.loads(s) for s in proc.stdout.splitlines() if s.strip()]
    if proc.stderr.strip():
        raise RuntimeError(f"{path}: {proc.stderr}")
    return proc.returncode, diagnostics, time.perf_counter() - start


def aesop_case(item):
    label, problem, folder = item
    path = folder / f"{label}.lean"
    decl = PRELUDE + statement(problem)
    path.write_text(decl + AESOP + "\n", encoding="utf-8")
    code, diagnostics, elapsed = lean(path)
    errors = [d for d in diagnostics if d["severity"] in ("warning", "error")]
    status = "checked"
    if code or errors:
        if not code or len(errors) != 1 or errors[0]["severity"] != "error":
            raise RuntimeError((path, diagnostics))
        msg = errors[0]["data"]
        if errors[0]["pos"]["line"] != len(decl.splitlines()):
            raise RuntimeError((path, msg))
        if "maximum number of rule applications" in msg:
            status = "rule_limit"
        elif "maximum number of heartbeats" in msg or "deterministic timeout" in msg:
            status = "heartbeat_limit"
        elif "tactic 'aesop' failed" in msg:
            status = "search_failed"
        else:
            raise RuntimeError((path, msg))
    return dict(case=label, mode="aesop", budget=256, status=status,
                process_seconds=round(elapsed, 3))


def run(folder, jobs):
    folder.mkdir(parents=True, exist_ok=True)
    cases = {}
    labels = {}
    for family in FAMILIES:
        for seed in range(101, 107):
            for reverse in (False, True):
                label = f"{family}_{seed}_{'reversed' if reverse else 'positive'}"
                problem = generate(family, seed, reverse)
                assert reachable(problem) == (not reverse), label
                cases[label] = problem
                labels[label] = not reverse
    rows = []
    declarations = [PRELUDE]
    certificates = set()
    for label, problem in cases.items():
        for budget in BUDGETS:
            for mode in MODES:
                start = time.perf_counter()
                term, stats = search(problem, mode, budget)
                elapsed = time.perf_counter() - start
                status = "no_certificate"
                if term is not None:
                    assert labels[label] and term.size() <= 24
                    expression = term.lean()
                    if (label, expression) not in certificates:
                        certificates.add((label, expression))
                        for renamed in (False, True):
                            variant = "renamed" if renamed else "original"
                            declarations.append(f"-- {label}, {mode}, {budget}, {variant}\n"
                                                + statement(problem, renamed) + "exact " + expression)
                    status = "checked"  # emitted only after the whole Lean batch passes
                rows.append(dict(case=label, mode=mode, budget=budget, status=status,
                                 proof_size=term.size() if term else None,
                                 search_seconds=round(elapsed, 6), **stats))

    proofs = folder / "Certificates.lean"
    proofs.write_text("\n\n".join(declarations) + "\n", encoding="utf-8")
    code, messages, _ = lean(proofs)
    if code or any(m["severity"] in ("error", "warning") for m in messages):
        raise RuntimeError((proofs, messages[:3]))

    # Deliberately invalid term for Raw b a |- R a b, independently of router behavior.
    check = folder / "WrongDirection.lean"
    check.write_text(PRELUDE + "example (A : Type) (R Raw : A → A → Prop) (a b : A) "
                     "(liftR : ∀ {x y}, Raw x y → R x y) (h : Raw b a) : R a b := by\n"
                     "  exact liftR h\n", encoding="utf-8")
    code, messages, _ = lean(check)
    if not code or not any("type mismatch" in m["data"].lower() for m in messages):
        raise RuntimeError("Negative certificate control did not fail by type mismatch")

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = [(label, problem, folder) for label, problem in cases.items()]
        rows.extend(pool.map(aesop_case, tasks))
    if any(r["status"] == "checked" and not labels[r["case"]] for r in rows):
        raise RuntimeError("A reversed countermodel received a proof")
    totals = Counter((r["mode"], r["budget"]) for r in rows if r["status"] == "checked")
    receipt = dict(lean=subprocess.check_output(["lake", "env", "lean", "--version"],
                                               encoding="utf-8").strip(),
                   positive=sum(labels.values()), negative=len(labels)-sum(labels.values()),
                   unique_certificates=len(certificates), renamed_replays=len(certificates),
                   wrong_direction_control="type_mismatch", rows=rows)
    (folder / "results.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    for mode in (*MODES, "aesop"):
        print(mode, {n: totals[mode, n] for n in ((256,) if mode == "aesop" else BUDGETS)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("run"))
    parser.add_argument("--jobs", type=int, default=2, help="concurrent isolated Lean processes")
    args = parser.parse_args()
    run(args.output, args.jobs)
