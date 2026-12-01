"""E1 runner: nested admission windows in parallel. Usage: python e1_run_admission.py <tasks-spec> [n_jobs]
tasks-spec: 'equiv' (canonical-equivalence check), 'primary' (T=2021..2026, inner start 2018), 'inner2017' (T=2020..2025)."""
import json, sys, time
from pathlib import Path
from joblib import Parallel, delayed
sys.path.insert(0, str(Path(__file__).resolve().parent))

def task(sid, T, inner_start, tag):
    import lib_nested as L
    return L.admission_window(sid, T, inner_start=inner_start, tag=tag)

if __name__ == "__main__":
    import lib_nested as L
    spec = sys.argv[1]; n_jobs = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    if spec == "equiv":
        tasks = [(s, 2026, 2019, "canonequiv") for s in L.STUDIES]
    elif spec == "primary":
        tasks = [(s, T, 2018, "default") for T in (2026, 2025, 2024, 2023, 2022, 2021) for s in L.STUDIES]
    elif spec == "inner2017":
        tasks = [(s, T, 2017, "inner2017") for T in (2025, 2024, 2023, 2022, 2021, 2020) for s in L.STUDIES]
    else:
        raise SystemExit(spec)
    t = time.time()
    metas = Parallel(n_jobs=n_jobs, backend="loky", verbose=0)(delayed(task)(*a) for a in tasks)
    for m in metas:
        print(m["study_id"], m["outer_year"], m["tag"], "n_train", m["n_train"], "selected", m["n_selected"], m["selected"], f"{m['seconds']}s", flush=True)
    print("total", round(time.time() - t, 1), "s")
