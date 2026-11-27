# Proof Search Experiment

Can a mathematical node expose a useful socket before a proof is complete? This desktop experiment tries it on a directed relation. A transitivity node offers two sockets, `R x ?m` and `R ?m z`. Filling the first binds the same middle term in the second. The router chooses which attachments to try. Lean checks the assembled term.

**Follow-up:** Neon identified stale queue entries that consumed the attempt budget. Repairing the scheduler restored **24/24**. On the new three-premise corpus, pairwise overlap chose the right lemma first **4/32** times and joint overlap chose it **32/32** times. A direct indexed join used fewer intersections to find the proof. [Clock audit and competing lemmas](FOLLOWUP.md)

**Original pilot:** ordinary bidirectional search proved all 24 positive problems within 256 attachment attempts. Charging open witnesses reduced coverage to 21/24. A diagnostic reproduced all three losses with the clock cutoff disabled. The extra cost had changed which partial routes the searcher kept.

Open **[index.html](index.html)** from a downloaded checkout to replay the proofs as connected nodes. It works offline. Select a graph, change the router or its budget, and scrub through the completed proof. The default case is one where the clock lost. The viewer replays certificates, so the attachment slider counts proof nodes. The status line counts all search attempts, including unsuccessful ones.

## Pilot results

There are 24 reachable goals across four graph families, each paired with a reversed-edge countermodel. Parameters and seeds are recorded in the [protocol](PROTOCOL.md), committed before the corpus run. Each count below is the number of positive goals with a Lean-accepted proof.

| Search | 256 attempts | 1,024 attempts |
|---|---:|---:|
| Backward best-first | 24/24 | 24/24 |
| Backward with witness debt | 24/24 | 24/24 |
| Forward chaining | 22/24 | 24/24 |
| Bidirectional | 24/24 | 24/24 |
| Bidirectional with witness debt | 21/24 | 24/24 |

Aesop with the two local rules registered for unsafe backward application solved **6/24** at its native cap of 256 rule applications. It closed all six plain chains. Each remaining positive reached the rule limit. The router has specialized indexes and a known two-rule grammar. An Aesop application and a router attachment have different costs. These counts describe this configuration, and cannot establish a speed advantage over Aesop.

Every arm returned **zero proofs on the 24 reversed cases**. A separate reachability check constructs a countermodel for each. Lean checked 52 distinct case/certificate pairs from the Python routers, then checked all 52 again with renamed vertex binders. We also handed Lean a deliberately backwards certificate and required a type-mismatch error. A search timeout by itself establishes nothing about provability.

A graph-specific breadth-first traversal, added after the pilot, constructed Lean proofs for **24/24** positives while examining at most **20 outgoing edges per positive**. This family reduces exactly to reachability. It lets us debug gluing, but gives no evidence that a learned or oscillatory router is needed.

## Why the clock lost

The clock accumulates one unit per distinct unresolved witness after each backward attachment. The total branch cost is the number of proof nodes already spent plus this accumulated debt. The ceiling is 24 in both clocked and ordinary runs. Ground forward facts carry their full proof-tree size. A separate shared attempt cap also charges forward work and stale queue pops.

The implementation uses cost a second way. If two paths leave the same ordered goals up to renaming of their open witnesses, the router retains the cheaper arrival. Charging for unresolved witnesses can reopen a state under a different history and change the order of later work. All three lost cases were cyclic. None hit the debt ceiling before the attempt budget expired.

| Cycle seed | Ordinary bidirectional attempts to proof | Full clock attempts to proof | Outcome at 256 with debt only in duplicate handling |
|---:|---:|---:|---|
| 101 | 255 | 325 | Miss |
| 103 | 253 | 257 | Miss |
| 105 | 237 | 319 | Miss |

The diagnostic disables the debt cutoff while retaining debt in the comparison of duplicate states. Across the positives it reproduced both the success flags and attempt counts of the clocked arm at 256. This isolates the scheduling effect on these cases. It leaves open how a clock behaves on larger search spaces where the cutoff itself binds.

## What the nodes do

- Facts are ordered triples of predicate, source and target, with vertices represented by binder position. Surface variable names never reach the router. Predicate identity and argument order survive. Canonicalizing repeated open witnesses preserves the difference between two independent holes and two uses of the same hole. This is a small formal language with a Lean emitter.
- Backward search tries a matching fact, lifts a raw edge, or opens a transitivity node with a fresh shared witness. Forward search lifts supplied edges and joins derived edges at matching endpoints. Bidirectional search alternates attempts while both queues have work. A new fact can wake a previously opened socket.
- The rank uses proof size already spent plus the number of pending goals, with exact available discharges preferred in ties. A route can grow temporarily. The main experiment isolates the direction of growth and witness debt. It does not separately test a learned similarity score.
- A Lean proof is built only from the stated hypotheses, `liftR`, and `joinR`. Its inputs include the same local rules and facts as Aesop's. The router has no model, phase oscillator or mutable verifier.

## Reproduce

Install Python 3.10+ and Lean's elan toolchain manager. Run these commands from the checkout. The first build downloads Lean 4.19.0 and the pinned Aesop and Batteries dependencies. The benchmark then runs locally on CPU.

```sh
lake update
lake build Aesop
python benchmark.py
python diagnose.py
python viewer_data.py
```

The run writes case-level measurements, generated Lean files, and optional replay data to `run/`. The [pilot receipt](results/pilot.json) contains all 528 arm/budget/case rows, including failures. The [Lean declarations](results/Certificates.lean) contain the actual proof terms, with case labels and renamed replays. Recheck them directly with `lake env lean results/Certificates.lean`. The [diagnostic receipt](results/diagnostics.json) records the post-pilot comparisons. Copy `run/routes.js` over `results/routes.js` to display a reproduced run in the viewer. Process times include startup and depend on concurrency. The attempt counts are deterministic.

## Research lineage

P-KAS suggested local constraint feedback. Deerskin suggested adapting exploration when a configuration stalls. Here the relaxation is an engineering analogy. The exact rule ports and the discrete witness charge are independently testable choices. Chandrasekaran's 4D argument for bounded gravitational states does not derive a search heuristic or guarantee that the preferred route leads to a proof. [P-KAS solver](https://github.com/anttiluode/PkasPCL3satSolver) · [Deerskin](https://github.com/anttiluode/PkasDeerskin) · [Kartiokello](https://github.com/anttiluode/Kartiokello) · [Gravity preprint](https://arxiv.org/abs/2611.34924)

The [first policy record](results/policy_record.json) links the original prediction to its measured outcome and the diagnostic intervention. Google's Self-Improvement Memory motivates keeping that history for a future optimizer. This pilot uses fixed policies throughout. A stronger follow-up would give a router several applicable lemmas with similar conclusions, only one of which leaves jointly satisfiable premises, and test whether its experience transfers to unseen rule compositions. [SIM preprint](https://arxiv.org/abs/2611.18856) · [Aesop](https://github.com/leanprover-community/aesop)
