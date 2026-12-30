# Per-run results

Every measured run behind the articles, reduced to one row each. Built by `build_package.py` from the raw run folders.

| File | One row per |
|---|---|
| `runs.csv` | run: pass or fail, latency, CPU, memory, CPU model, runtime version |
| `cells.csv` | job, candidate, endpoint and rate: median and range over valid repeats |
| `jobs.csv` | job: CPU model, run counts, GitHub Actions run id |

Raw logs and per-second samples (about 420 MB) are not included. The cloud ones were uploaded to the GitHub Actions run in `jobs.csv`, which keeps them for 90 days. A blank `cpus_used` means the per-second samples were missing or incomplete.

## Reading the data

- **Pass rule:** failure rate below 0.1%, no dropped requests, and p99 below the limit. The limit is 250 ms by default, 1,250 ms for `park`, and 2,000 ms for the CPU-heavy endpoints. It is in `criteria.json`, committed before the cloud runs. `criteria_sha256` shows two values for that same file because of Windows and Linux line endings, and a third for three early laptop runs made before the `park` limit was added.
- **`valid`** is about the measurement, not the result. Medians use valid runs only.
- **`cpu_ms_per_success`** is blank when nothing succeeded and not meaningful when most requests failed.
- **`cpus_used`** is the container's CPU use in the measured window, and works for failed runs.
- **Latency of 5,000 ms** is the client timeout. A p99 of 0 on a failed run also means requests timed out without a response.

## Limits

- **CPU model varies by job.** Cloud jobs landed on seven models. Compare candidates within a job.
- **aiohttp builds at 30 and 40 RPS ran on different CPU models** (`aiohttp` and `gil-ceiling` jobs), so they cannot rank the builds. `final-fastapi-gil` and `fine-fastapi` each have all three FastAPI builds on one machine, and `fine-aiohttp` has all three aiohttp builds on one.
- **Two CPUs may be one core.** The service was pinned to 2 of 4 virtual CPUs on runners that report 2 threads per core.
- **Repeats:** cloud cells have 3, or 10 in the `rep-*` jobs. Most laptop cells have 1.
- **Django's waiting-call failures** are included but not explained.
