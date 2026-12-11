# Group066 experimental evaluation
Copy the experiments directory into the repository root. Run from that root on Linux/WSL/Docker using the existing engine dependencies. No core agent or engine files are modified.

```bash
python -m experiments.run --a RAVERandom --b UCTRandom --size 3 --budget 0.5 --pairs 1 --out results/smoke
python -m experiments.analyse results/smoke
python -m experiments.run --a RAVERandom --b UCTRandom --pairs 20 --budget 15 --out results/rave
python -m experiments.analyse results/rave
python -m experiments.run --a RAVECurrent --b Naive --pairs 20 --budget 15 --out results/naive
python -m experiments.analyse results/naive
```
After the heuristic rollout is merged, compare RAVECurrent vs RAVERandom, UCTCurrent vs UCTRandom, and RAVECurrent vs UCTCurrent with the same board size, budget and seeds. Current rollout in the supplied snapshot is random, so those comparisons do not yet test heuristics. UCTRandom disables RAVE in selection only: AMAF bookkeeping remains, as do tactical checks, tree reuse and early stopping. This isolates selection but is not a pure minimal MCTS or a measurement of the full computational overhead of RAVE. `--c` and `--rave-bias` apply to both experimental variants; repeat separate runs to compare configurations against Naive. Group066 uses the original 280 s budget and ignores experimental parameters. Default board is 11x11. A pair is two games with starting positions reversed; swap rule remains enabled. Seeds are assigned to starting slots; wall-clock search is not strictly deterministic. Budget is per player per game, not per move. Full-budget runs can take up to roughly ten minutes per game. Run sequentially on the same machine. Output directory must be new.

Each run writes config.json, games.csv, per-game engine logs and summary.csv (after analysis). Mean move time is total engine move time divided by total attempted turns, excluding failed loads; crash time may be omitted by the engine. Agent faults count as losses; harness errors are excluded and must be investigated. Rule warnings are counted, not adjudicated. Starting red/blue is not final colour after swap. Report sample sizes, budgets, and hardware; do not infer superiority from smoke tests. Official reference opponents are not included in the supplied archive.

## Parameter screening

The tournament defaults are now C=0.3, RAVE bias=0.01 and visit ratio=2.5. These are provisional candidates, not a validated combined improvement. The parameter sweep retains the original defaults as its reference and includes identical-configuration and combined-configuration controls.

Run `python -m experiments.parameter_sweep --size 5 --iterations 1500 --pairs 20 --out sweep.csv` for internal screening. This uses fixed iteration limits and does not implement the swap rule; use official-engine matches for final validation.
