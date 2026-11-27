"""Finite directed Horn problems. The searcher never sees the generator or labels."""
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Problem:
    size: int
    facts: tuple  # (predicate, source, target); 0 = R, 1 = Raw
    goal: tuple


FAMILIES = ("chain", "wrapped", "fork", "cycle")


def generate(family, seed, reverse=False):
    rng = random.Random(seed)
    length = {"chain": 3, "wrapped": 4, "fork": 4, "cycle": 5}[family]
    size = length + 6
    labels = rng.sample(range(size), size)
    edges = [(int(family == "wrapped" or (family == "cycle" and i % 2)),
              i, i + 1) for i in range(length)]
    if reverse:
        kind, x, y = edges[length // 2]
        edges[length // 2] = kind, y, x
    for side in range(length + 1, size):
        origin = rng.randrange(length // 2 + 1)
        edges.append((rng.randrange(2), origin, side))
        if family == "cycle":
            edges.append((0, side, origin))
        if family == "fork" and side < size - 1:
            edges.append((0, side, side + 1))
    facts = [(p, labels[x], labels[y]) for p, x, y in edges]
    rng.shuffle(facts)
    return Problem(size, tuple(facts), (0, labels[0], labels[length]))


def reachable(problem):
    """Independent finite countermodel for negatives: interpret R as reachability."""
    _, start, target = problem.goal
    seen = set()
    work = [start]
    while work:
        node = work.pop()
        for _, x, y in problem.facts:
            if x == node and y not in seen:
                seen.add(y)
                work.append(y)
    return target in seen
