# First proof-routing experiment

Use a finite directed relation R and a second relation Raw. Supply exactly two rules, Raw(x,y) implies R(x,y), and transitivity of R. Problems have local facts and an endpoint goal. A path gives a constructive proof. For an unreachable pair, interpreting R as reachability supplies a finite countermodel.

Use four generator families (chain, wrapped edges, dead-end forks, cycles), seeds 101–106, and a paired copy with one central edge reversed. Shuffle facts and vertex IDs. Check emitted terms under a consistent binder renaming. These are held-out generator seeds for a pilot, not independent samples of all mathematics.

Compare backward best-first and bidirectional search, each with and without witness debt. Include ground forward chaining. For the internal arms use 256 and 1024 attempted indexed attachments and a maximum certificate tree size of 24. The clock adds the accumulated number of distinct unbound witnesses remaining after each backward move to the branch cost. Ground forward proposals still pay the global attempt cap and proof-size limit. Predict that debt may help among distractors and can suppress a necessary long route. Keep parameters fixed if it loses.

Run Aesop in Lean with the same local facts and the two explicit apply rules. Use a separate native Aesop rule-application cap of 256. The two kinds of counters measure different operations. Compare checked coverage; do not interpret them as equal work. Check every reported successful router proof in Lean. Report both exact solves and false positives, plus paired gains and losses for the clock. A policy log can record the outcome; learning a transferable policy is a separate experiment.
