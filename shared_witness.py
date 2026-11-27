"""Can independently promising rule premises be filled by the same witness?"""

from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
import random

from benchmark import PRELUDE, lean
from router import Term

RULES = 8
DOMAIN = 16


@dataclass(frozen=True)
class Instance:
    arity: int
    facts: tuple  # ordered (predicate, source, target) triples; guard uses its first slot


def generate(arity, seed, negative):
    rng = random.Random(seed * 7 + arity)
    # Per-block shuffled permutation balances winner position without informing readers.
    order = list(range(RULES))
    random.Random((seed - 201) // RULES + arity * 1000).shuffle(order)
    winner = order[(seed - 201) % RULES]
    facts = []
    for rule in range(RULES):
        a, b, c, d = rng.sample(range(DOMAIN), 4)
        common = rule == winner and not negative
        if arity == 2:
            ports = [(a, b), (a, c) if common else (c, d)]
        else:
            ports = [(a, b), (a, c), (a, d) if common else (b, c)]
        for port, witnesses in enumerate(ports):
            for w in witnesses:
                x, y = arguments(port, w)
                facts.append((arity * rule + port, x, y))
    rng.shuffle(facts)
    return Instance(arity, tuple(facts))


def arguments(port, w):
    if port == 0:
        return DOMAIN, w
    if port == 1:
        return w, DOMAIN + 1
    return w, w  # guard is a unary predicate represented by a diagonal fact


def port_index(p):
    masks = [[0] * p.arity for _ in range(RULES)]
    for pred, x, y in p.facts:
        rule, port = divmod(pred, p.arity)
        w = y if port == 0 else x
        if arguments(port, w) == (x, y):
            masks[rule][port] |= 1 << w
    return masks


def model(p):
    """Exhaustively interpret the supplied facts; Goal may be false iff no rule fires."""
    facts = set(p.facts)
    return [
        (r, w)
        for r in range(RULES)
        for w in range(DOMAIN)
        if all((p.arity * r + k, *arguments(k, w)) in facts for k in range(p.arity))
    ]


def rank(masks, mode):
    """Rank all rules with stable input-order ties; return intersection cost."""
    if mode == "indexed":
        return range(len(masks)), 0
    score_ands = 0
    scored = []
    for rule, ports in enumerate(masks):
        if mode == "marginal":
            score = min(port.bit_count() for port in ports)
        elif mode == "pairwise":
            pairs = list(combinations(ports, 2))
            score = min((a & b).bit_count() for a, b in pairs)
            score_ands += len(pairs)
        elif mode == "joint":
            common = ports[0]
            for m in ports[1:]:
                common &= m
                score_ands += 1
            score = common.bit_count()
        else:
            raise ValueError(mode)
        scored.append((rule, score))
    scored.sort(key=lambda entry: -entry[1])
    return [rule for rule, _ in scored], score_ands


def select(masks, mode, limit):
    """Count scoring and discharge intersections separately."""
    order, score_ands = rank(masks, mode)
    verify_ands = 0
    for attempt, rule in enumerate(order[:limit], 1):
        ports = masks[rule]
        common = ports[0]
        for m in ports[1:]:
            common &= m
            verify_ands += 1
            if not common:
                break
        if common:
            w = (common & -common).bit_length() - 1
            return (rule, w), attempt, score_ands, verify_ands
    return None, limit, score_ands, verify_ands


def decl(p, solution, *, wrong=False):
    r, w = solution

    def var(i):
        return f"x{i}"

    def proposition(pred, x, y):
        if pred % p.arity == 2:
            return f"P{pred} {var(x)}"
        return f"P{pred} {var(x)} {var(y)}"

    lines = [
        "example (A : Type) (Goal : Prop)",
        "    (" + " ".join(map(var, range(DOMAIN + 2))) + " : A)",
    ]
    for pred in range(RULES * p.arity):
        sort = "A → Prop" if pred % p.arity == 2 else "A → A → Prop"
        lines.append(f"    (P{pred} : {sort})")
    for rule in range(RULES):
        i = p.arity * rule
        parts = [f"P{i} x{DOMAIN} m", f"P{i+1} m x{DOMAIN+1}"]
        if p.arity == 3:
            parts.append(f"P{i+2} m")
        lines.append(f"    (rule{rule} : ∀ {{m : A}}, " + " → ".join(parts + ["Goal"]) + ")")
    names = {}
    for i, fact in enumerate(p.facts):
        lines.append(f"    (h{i} : {proposition(*fact)})")
        names[fact] = f"h{i}"
    args = []
    for k in range(p.arity):
        pred = p.arity * r + k
        target = (pred, *arguments(k, w))
        if wrong and k == 1:
            target = next(f for f in p.facts if f[0] == pred and f != target)
        args.append(Term(names[target]))
    proof = Term(f"rule{r}", tuple(args))
    return "\n".join(lines) + " : Goal := by\n  exact " + proof.lean()


def run():
    out = Path("run")
    out.mkdir(exist_ok=True)
    rows, certs = [], []
    for arity in (2, 3):
        for seed in range(201, 233):
            for negative in (False, True):
                p = generate(arity, seed, negative)
                truth = model(p)
                assert len(truth) == (0 if negative else 1)
                masks = port_index(p)
                assert all(m.bit_count() == 2 for ports in masks for m in ports)
                if arity == 3:
                    assert all(
                        (a & b).bit_count() == 1
                        for ports in masks
                        for a, b in combinations(ports, 2)
                    )
                if truth:
                    certs.append(f"-- arity {arity}, seed {seed}\n" + decl(p, truth[0]))
                for mode in ("marginal", "pairwise", "joint", "indexed"):
                    for limit in (1, 8):
                        found, n, scoring, checks = select(masks, mode, limit)
                        assert found is None or found in truth
                        if limit == RULES:
                            assert bool(found) == bool(truth)
                        rows.append(
                            dict(
                                arity=arity,
                                seed=seed,
                                negative=negative,
                                arm=mode,
                                rule_budget=limit,
                                certificate=found,
                                tried=n,
                                score_ands=scoring,
                                verify_ands=checks,
                            )
                        )
    src = out / "SharedWitness.lean"
    src.write_text(PRELUDE + "\n\n".join(certs) + "\n", encoding="utf-8")
    code, messages, _ = lean(src)
    if code or messages:
        raise RuntimeError(messages[:2])
    p = generate(3, 201, False)
    bad = out / "WrongWitness.lean"
    bad.write_text(PRELUDE + decl(p, model(p)[0], wrong=True) + "\n", encoding="utf-8")
    code, messages, _ = lean(bad)
    if not code or not any("type mismatch" in m["data"].lower() for m in messages):
        raise RuntimeError(("wrong-witness control", messages))
    receipt = dict(
        checked_certificates=len(certs), negative_models=64, wrong_witness_rejected=True, rows=rows
    )
    (out / "shared_witness.json").write_text(json.dumps(receipt, separators=(",", ":")) + "\n")
    for arity in (2, 3):
        for mode in ("marginal", "pairwise", "joint", "indexed"):
            pos = [
                r for r in rows if r["arity"] == arity and r["arm"] == mode and not r["negative"]
            ]
            print(
                arity,
                mode,
                "first choice",
                sum(bool(r["certificate"]) for r in pos if r["rule_budget"] == 1),
                "mean ANDs at 8",
                sum(r["score_ands"] + r["verify_ands"] for r in pos if r["rule_budget"] == 8) / 32,
            )


if __name__ == "__main__":
    run()
