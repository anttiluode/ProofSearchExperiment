"""Build a small offline view from a completed Lean run."""
import json
from pathlib import Path

from benchmark import statement
from corpus import generate
from router import search


def build(folder):
    receipt = json.loads((folder / "results.json").read_text())
    checked = (folder / "Certificates.lean").read_text(encoding="utf-8")
    cases = {}
    def tree(term):
        return [term.head, *(tree(arg) for arg in term.args)]
    for row in receipt["rows"]:
        label = row["case"]
        family, seed, variant = label.split("_")
        if seed != "101":
            continue
        problem = generate(family, int(seed), variant == "reversed")
        case = cases.setdefault(label, dict(facts=problem.facts, goal=problem.goal,
                                           size=problem.size, arms={}))
        key = f'{row["mode"]}_{row["budget"]}'
        data = dict(status=row["status"])
        if row["mode"] != "aesop":
            term, stats = search(problem, row["mode"], row["budget"])
            assert bool(term) == (row["status"] == "checked")
            assert row["attempts"] == stats["attempts"]
            data["attempts"] = stats["attempts"]
            if term:
                assert statement(problem) + "exact " + term.lean() in checked
                data.update(tree=tree(term), lean=term.lean())
        case["arms"][key] = data
    js = "const cases = " + json.dumps(cases, separators=(",", ":")) + ";\n"
    (folder / "routes.js").write_text(js, encoding="utf-8")


if __name__ == "__main__":
    build(Path("run"))
