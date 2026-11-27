"""Post-pilot controls: isolate the debt ceiling and check a graph-specific BFS."""
from collections import defaultdict, deque
import json
from pathlib import Path

from benchmark import PRELUDE, lean, statement
from corpus import FAMILIES, generate, reachable
from router import Term, pilot_search as search


def bfs(problem):
    links = defaultdict(list)
    for i, (p, x, y) in enumerate(problem.facts):
        term = Term(f"h{i}")
        links[x].append((y, Term("liftR", (term,)) if p else term))
    _, start, end = problem.goal
    queue = deque([(start, None)])
    visited = set()
    attempts = 0
    while queue:
        x, prefix = queue.popleft()
        for y, edge in links[x]:
            attempts += 1
            if y in visited:
                continue
            visited.add(y)
            path = edge if prefix is None else Term("joinR", (prefix, edge))
            if y == end:
                return path, attempts
            queue.append((y, path))
    return None, attempts


def main():
    output = Path("run")
    output.mkdir(exist_ok=True)
    declarations = [PRELUDE]
    rows = []
    for family in FAMILIES:
        for seed in range(101, 107):
            for reverse in (False, True):
                problem = generate(family, seed, reverse)
                proof, scans = bfs(problem)
                assert bool(proof) == reachable(problem)
                if proof:
                    declarations.append(statement(problem) + "exact " + proof.lean())
                counts = {}
                for label, mode, ceiling in (("plain", "both", False),
                                            ("debt_key_only", "both_clock", False),
                                            ("full_clock", "both_clock", True)):
                    term, stats = search(problem, mode, 256, apply_debt_ceiling=ceiling)
                    if term:
                        declarations.append(statement(problem) + "exact " + term.lean())
                    counts[label] = [bool(term), stats["attempts"], stats["clock_prunes"]]
                rows.append(dict(family=family, seed=seed, reversed=reverse,
                                 bfs=bool(proof), bfs_edges_examined=scans, **counts))
    source = output / "Diagnostics.lean"
    source.write_text("\n\n".join(declarations), encoding="utf-8")
    code, messages, _ = lean(source)
    if code or messages:
        raise RuntimeError(messages[:2])
    (output / "diagnostics.json").write_text(json.dumps(rows, separators=(",", ":"))+"\n")
    for row in rows:
        if row["plain"][0] != row["full_clock"][0]:
            print(row)


if __name__ == "__main__":
    main()
