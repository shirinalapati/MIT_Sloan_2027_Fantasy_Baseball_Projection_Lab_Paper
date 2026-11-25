# Direct-target reproduction check (fresh Python process)

Rerun of one complete window (SB, T = 2023: admission with the original engine, then all 20 model variants) in a new process, compared with the stored outputs of the full run.

| Item | Result |
|---|---|
| Same verdict for every candidate | True |
| Max abs difference in OOS ΔRMSE across candidates | 0 |
| Selected set | sprint_speed |
| Prediction rows compared | 8340 |
| Max abs difference in predictions | 0 |

Interpretation: the pipeline is deterministic given the same inputs (seed 42; LightGBM single-threaded). Command: `python tq07_audits.py` (see `REPRODUCING_two_question.md`).
