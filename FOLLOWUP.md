# Which unfinished proof gets the next turn?

## Replaying the clock losses

Neon identified two separate uses of the witness clock. The pilot used debt for duplicate selection and branch clipping. Its heap ranked by proof steps and open goals. When a cheaper arrival superseded an old one, the old waiting subscription stayed active and its stale heap moves consumed the attachment budget. Superseded work can now be counted without being charged. The default clocked router includes debt in its priority. The historical entry point preserves the original scheduler for replication.

We reproduced the outcomes and original deterministic counters for all **480 Python-router rows** in the pilot. Then we ran six bidirectional configurations on the same 48 cases and two budgets. Below are attempts to the first Lean certificate. A limit of 1,024 lets us see how far beyond 256 the original scheduler went.

| Cyclic seed | Pilot clock | Stale pops to proof | Same event trace, subtract stale pops | Live budget, old priority | Live budget, full clock |
|---|---:|---:|---:|---:|---:|
| 101 | 325 | 16 | 309 | 225 | 177 |
| 103 | 257 | 4 | 253 | 249 | 145 |
| 105 | 319 | 22 | 297 | 213 | 151 |

Stale pops alone account for the margin on seed 103. For 101 and 105, subtracting them from the bill would still miss. The repaired scheduler removes superseded subscriptions, skips stale pops for free, and gives forward and backward search turns based on live attempts. That changes the sequence of useful work. With the old priority, the repair already restored all three misses. The table identifies the effect of that repair as a whole.

In the clean **priority-only A/B**, both arms used shortest-proof dominance, the same proof-size ceiling and live accounting. Changing just the heap score to include accumulated witness debt reduced the total attempts to solve the 24 positives from **1,656 to 1,276**. Both solved **24/24** at 256. The full clock took **1,304**, with no debt-ceiling prunes on positives. These numbers measure internal operations on the original small corpus. The cutoff's utility remains open. The run kernel-checked 53 distinct case/certificate pairs and all 53 renamed copies. [Audit rows](results/queue_audit.json)

## Eight lemmas with the same conclusion

The two-premise family offers eight rules of the form `Lᵢ start m → Rᵢ m end → Goal`. The three-premise family also requires `Guardᵢ m`. Exactly one rule on each positive admits a common middle term. Each of its paired negatives has none. Each socket supports two witnesses. In the three-premise family every pair of sockets intersects in one witness, even for losing candidates. The run balances the winning position and shuffles facts and witness identities.

Seed 201 shows what the router has to read. Both rules below lead to the requested goal and look identical to a reader that counts matches separately or in pairs.

| Three-premise rule | Left witnesses | Right witnesses | Guard witnesses | Shared by all |
|---|---|---|---|---|
| Rule 0 | 9, 14 | 5, 9 | 5, 14 | None |
| Rule 3 | 13, 14 | 1, 13 | 4, 13 | **13** |

| Reader | First choice, 2 premises | First choice, 3 premises | Mean intersections to proof, 2 / 3 premises |
|---|---:|---:|---:|
| Independent socket counts | 4/32 | 4/32 | 4.5 / 9 |
| Pairwise intersection | 32/32 | 4/32 | 9 / 33 |
| Full intersection | 32/32 | 32/32 | 9 / 18 |
| Direct indexed join in input order | 4/32 | 4/32 | **4.5 / 9** |

The last column allows eight candidate rules and includes scoring and certificate lookup. All four readers then solved every positive. Costs count bitset intersections on a 16-witness domain, excluding common index construction, sorting, scalar operations and Lean checking. The full ranker scores all eight rules before opening one. Reusing its winning witness would save the final verification intersections, leaving 8 / 16 scoring intersections. The direct join gets to stop at the first success. Accessible facts make exact relational joins a strong control here.

Lean checked the **64** distinct positive case/certificate pairs. Independent exhaustive evaluation over the finite domain supplied **64 negative countermodels**, with zero false positives from the readers. Lean also rejected a deliberately mismatched middle witness. The rule language permits only the supplied facts as premises, so evaluating their common witnesses is enough to decide provability here. These results isolate the information lost by pairwise matching. Learning, recursive premise discovery and solver performance on unrestricted Lean remain open. [All runs](results/shared_witness.json) · [Lean certificates](results/SharedWitness.lean)

## Reproduce

With the pinned Lake dependencies built, run from the project root:

```sh
python queue_audit.py
python shared_witness.py
```

The scripts write full measurements and generated Lean checks to `run/`. The audit also checks the historical counters against `results/pilot.json`. The [proof reader](index.html) offers both the archived pilot and repaired schedules for its sample graphs. With the original benchmark run available locally, `python viewer_data.py` regenerates the replay data from both checked runs. [Protocol fixed before the runs](FOLLOWUP_PROTOCOL.md)
