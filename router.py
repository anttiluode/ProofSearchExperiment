"""A tiny directional proof assembler. Symbols and bound variables have integer IDs."""
from collections import defaultdict, deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count


@dataclass(frozen=True)
class Term:
    head: str
    args: tuple = ()

    def lean(self):
        if not self.args:
            return self.head
        return "(" + " ".join([self.head, *(a.lean() for a in self.args)]) + ")"

    def size(self):
        return 1 + sum(arg.size() for arg in self.args)


@dataclass(frozen=True)
class State:
    goals: tuple
    prefix: tuple = ()  # preorder instructions, with complete subtrees as leaves
    steps: int = 0
    debt: int = 0
    fresh: int = -1


def finish(prefix):
    stack = []
    for instruction in reversed(prefix):
        if isinstance(instruction, Term):
            stack.append(instruction)
        else:
            arity = {"liftR": 1, "joinR": 2}[instruction]
            stack.append(Term(instruction, tuple(stack.pop() for _ in range(arity))))
    assert len(stack) == 1
    return stack[0]


def attach(goals, fact):
    """Instantiate every occurrence of a shared hole, preserving argument order."""
    first, *tail = goals
    if first[0] != fact[0]:
        return None
    bindings = {}
    for pattern, value in zip(first[1:], fact[1:]):
        if pattern >= 0 and pattern != value:
            return None
        if pattern < 0 and bindings.setdefault(pattern, value) != value:
            return None
    return tuple((p, bindings.get(x, x), bindings.get(y, y)) for p, x, y in tail)


def signature(goals):
    names = {}
    def canon(x):
        return x if x >= 0 else names.setdefault(x, -1 - len(names))
    return tuple((p, canon(x), canon(y)) for p, x, y in goals)


def pilot_search(problem, mode, budget, horizon=24, *, apply_debt_ceiling=True):
    """Reproduce the archived scheduler, including charged stale pops."""
    return search(problem, mode, budget, horizon, legacy_queue=True, rank_debt=False,
                  dominance_debt=mode.endswith("_clock"),
                  apply_debt_ceiling=apply_debt_ceiling)


def search(problem, mode, budget, horizon=24, *, legacy_queue=False,
           rank_debt=None, dominance_debt=None, apply_debt_ceiling=True):
    forward = mode in ("forward", "both", "both_clock")
    backward = mode != "forward"
    clock = mode.endswith("_clock")
    if rank_debt is None:
        rank_debt = clock
    if dominance_debt is None:
        dominance_debt = clock and apply_debt_ceiling
    facts = {}
    agenda = deque()
    fact_index = defaultdict(list)
    wait_index = defaultdict(dict)
    frontier = []
    serial = count()
    best = {}
    answer = None
    stats = dict(attempts=0, forward_attempts=0, backward_attempts=0,
                 clock_prunes=0, size_prunes=0, derived=0, meets=0,
                 heap_pops=0, stale_pops=0, live_backward=0, stale_wakeups=0,
                 wait_removed=0, reopens=0)

    def insert(atom, term, initial=False):
        nonlocal answer
        if atom in facts and facts[atom].size() <= term.size():
            return
        if term.size() > horizon:
            stats["size_prunes"] += 1
            return
        first = atom not in facts
        facts[atom] = term
        p, x, y = atom
        if first:
            for key in ((p, x, y), (p, x, None), (p, None, y), (p, None, None)):
                fact_index[key].append(atom)
        if atom == problem.goal:
            answer = term
        if not initial:
            stats["derived"] += 1
            for key in ((p, x, y), (p, x, None), (p, None, y), (p, None, None)):
                for state in wait_index[key].values():
                    if best[signature(state.goals)] is not state:
                        stats["stale_wakeups"] += 1
                    queue_move(state, atom, term)
        if forward:
            if p == 1:
                agenda.append(((0, x, y), Term("liftR", (term,))))
            else:
                # Enqueue only indexed, type-compatible joins; charge duplicate outputs.
                for right in fact_index[(0, y, None)]:
                    agenda.append(((0, x, right[2]), Term("joinR", (term, facts[right]))))
                for left in fact_index[(0, None, x)]:
                    if left != atom:  # self-pair already covered by the first loop
                        agenda.append(((0, left[1], y), Term("joinR", (facts[left], term))))

    def key_for(goal):
        p, x, y = goal
        return (p, x if x >= 0 else None, y if y >= 0 else None)

    def queue_move(state, action, term=None):
        # Prefer short partial terms, then an available discharge over opening a rule.
        priority = (state.steps + len(state.goals) + (state.debt if rank_debt else 0),
                    int(term is None))
        heappush(frontier, (priority, next(serial), state, action, term))

    def expose(state):
        nonlocal answer
        if not state.goals:
            answer = finish(state.prefix)
            return
        # Duplicate selection is separate from queue rank and accounting.
        key = signature(state.goals)
        old = best.get(key)
        if old is not None:
            old_cost = old.steps + (old.debt if dominance_debt else 0)
            if old_cost <= state.steps + (state.debt if dominance_debt else 0):
                return
            stats["reopens"] += 1
            if forward and not legacy_queue:
                del wait_index[key_for(old.goals[0])][id(old)]
                stats["wait_removed"] += 1
        best[key] = state
        lookup = key_for(state.goals[0])
        if forward:
            wait_index[lookup][id(state)] = state
        for atom in fact_index[lookup]:
            queue_move(state, atom, facts[atom])
        if state.goals[0][0] == 0:
            for rule in ("liftR", "joinR"):
                queue_move(state, rule)

    for i, atom in enumerate(problem.facts):
        insert(atom, Term(f"h{i}"), initial=True)
    if backward and answer is None:
        expose(State((problem.goal,)))

    while answer is None and stats["attempts"] < budget and (frontier or agenda):
        turn = stats["attempts"]
        if agenda and (not frontier or turn % 2 == 1):
            stats["attempts"] += 1
            stats["forward_attempts"] += 1
            insert(*agenda.popleft())
            continue
        _, _, state, action, term = heappop(frontier)
        stats["heap_pops"] += 1
        if best[signature(state.goals)] is not state:
            stats["stale_pops"] += 1
            if legacy_queue:
                stats["attempts"] += 1
                stats["backward_attempts"] += 1
            continue
        stats["attempts"] += 1
        stats["backward_attempts"] += 1
        stats["live_backward"] += 1
        fresh = state.fresh
        if term is not None:
            goals = attach(state.goals, action)
            if goals is None:
                continue
            token = term
            steps = state.steps + term.size()
            if term.args:
                stats["meets"] += 1
        else:
            (_, x, y), *tail = state.goals
            if action == "liftR":
                goals = ((1, x, y), *tail)
            else:
                goals = ((0, x, fresh), (0, fresh, y), *tail)
                fresh -= 1
            token = action
            steps = state.steps + 1
        holes = {v for _, x, y in goals for v in (x, y) if v < 0}
        debt = state.debt + len(holes)
        if steps > horizon:
            stats["size_prunes"] += 1
        elif clock and apply_debt_ceiling and steps + debt > horizon:
            stats["clock_prunes"] += 1
        else:
            expose(State(goals, (*state.prefix, token), steps, debt, fresh))
    return answer, stats
