"""Build the public results package from the raw run folders. Reads only; writes runs.csv, cells.csv and jobs.csv here.
  python build_package.py <path to language-benchmarking>"""
import collections, csv, json, pathlib, statistics as st, sys
SRC = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(__file__).resolve().parent

RUN_IDS = {'threads-cost': 41124061232, 'fastapi': 41145820619, 'aiohttp': 41145820619, 'django': 41145820619, 'gil-ceiling': 41172232217,
    'uv-django': 41330992920, 'uv-concurrency': 41330992920, 'uv-fastapi': 41330992920, 'uv-cpu': 41330992920,
    'uv-cpu-low-django': 41553969798, 'uv-fastapi-high': 41553969798, 'concurrency': 41553969798, 'uv-cpu-low-fastapi': 41553969798,
    'rep-memory': 41788213607, 'rep-park-virtual': 41788213607, 'rep-park-platform': 41788213607, 'fastapi-bracket': 41788213607,
    'django-signals': 41788960711, 'final-fastapi-gil': 43625427537, 'final-hashing': 43625427537, 'final-fiveway': 43625427537, 'final-hashing-high': 43650681988,
    'all-membuf': 43671856110, 'all-payload': 43671856110, 'all-memobj': 43671856110, 'all-fanout': 43671856110,
    'fine-fastapi': 52617257658, 'fine-aiohttp': 52617257658}

def cpus_used(folder):
    """CPUs used in the measured phase, from the container's cumulative CPU counter. Works for failed runs too."""
    try:
        with open(folder / 'resources.csv', encoding='utf-8') as h: rows = [x for x in csv.DictReader(h) if x['phase'] == 'measured']
        return (float(rows[-1]['usage_usec']) - float(rows[0]['usage_usec'])) / 1e6 / (float(rows[-1]['time']) - float(rows[0]['time']))
    except (OSError, IndexError, KeyError, ValueError, ZeroDivisionError): return None

def job_of(f):
    n = f.parent.parent.name
    return 'laptop' if f.parent.parent == SRC / 'results' else n.removeprefix('results-')

files = sorted(SRC.glob('rerun*/reports/data/**/report.json')) + sorted((SRC / 'results').glob('*/report.json'))
runs = []
for f in files:
    r = json.loads(f.read_text(encoding='utf-8')); m = json.loads((f.parent / 'metadata.json').read_text(encoding='utf-8'))
    a, c, lat = m.get('arguments', {}), m.get('candidate_meta') or {}, r.get('latency_ms') or {}
    if str(r.get('tag') or '').startswith('smoke') or r.get('control'): continue
    cpu = r.get('cpu_ms_per_success')
    runs.append({
        'job': job_of(f), 'run_id': f.parent.name, 'cpu_model': m.get('host', {}).get('cpu_name'), 'candidate': r['language'], 'endpoint': r['endpoint'],
        'profile': r['profile'], 'rate_rps': r['rate'], 'valid': r['valid'], 'passed': r['slo_passed'], 'successes': r.get('successes'),
        'failure_rate': r.get('failure_rate'), 'dropped': r.get('dropped_iterations'), 'p50_ms': lat.get('p(50)'), 'p95_ms': lat.get('p(95)'), 'p99_ms': lat.get('p(99)'), 'max_ms': lat.get('max'),
        'cpu_ms_per_success': cpu, 'cpus_used': cpus_used(f.parent),
        'mem_median_mib': r.get('container_memory_median_mib'), 'mem_peak_mib': r.get('container_memory_sampled_peak_mib'), 'oom_kills': r.get('oom_kills_delta'),
        'runtime_version': c.get('version'), 'gil_enabled': c.get('gil_enabled'), 'threads': c.get('threads'), 'event_loop': c.get('loop'),
        'warmup': a.get('warmup'), 'duration': a.get('duration'), 'criteria_sha256': (m.get('criteria_sha256') or '')[:12]})

def write(name, rows):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as h:
        w = csv.DictWriter(h, rows[0].keys()); w.writeheader()
        for r in rows: w.writerow({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})

write('runs.csv', runs)
cells = collections.defaultdict(list)
for r in runs: cells[(r['job'], r['cpu_model'], r['endpoint'], r['profile'], r['candidate'], r['rate_rps'], r['criteria_sha256'])].append(r)
med = lambda rs, k: st.median([r[k] for r in rs if r[k] is not None]) if any(r[k] is not None for r in rs) else None
def cell(k, rs):
    v = [r for r in rs if r['valid']]
    return dict(zip(('job', 'cpu_model', 'endpoint', 'profile', 'candidate', 'rate_rps', 'criteria_sha256'), k)) | {
        'runs': len(rs), 'valid_runs': len(v), 'passed_runs': sum(bool(r['passed']) for r in v), 'failure_rate_median': med(v, 'failure_rate'), 'p99_ms_median': med(v, 'p99_ms'),
        'p99_ms_min': min((r['p99_ms'] for r in v if r['p99_ms'] is not None), default=None), 'p99_ms_max': max((r['p99_ms'] for r in v if r['p99_ms'] is not None), default=None),
        'cpu_ms_per_success_median': med(v, 'cpu_ms_per_success'), 'cpus_used_median': med(v, 'cpus_used'), 'mem_median_mib': med(v, 'mem_median_mib')}
write('cells.csv', [cell(k, rs) for k, rs in sorted(cells.items(), key=lambda x: tuple(map(str, x[0][:5])) + (x[0][5],))])
jobs = collections.defaultdict(list)
for r in runs: jobs[(r['job'], r['cpu_model'])].append(r)
write('jobs.csv', [{'job': j, 'github_run_id': RUN_IDS.get(j), 'cpu_model': c, 'runs': len(rs), 'valid_runs': sum(r['valid'] for r in rs), 'endpoints': ' '.join(sorted({r['endpoint'] for r in rs})), 'first_run': min(r['run_id'] for r in rs)[:15], 'last_run': max(r['run_id'] for r in rs)[:15]} for (j, c), rs in sorted(jobs.items())])
print(len(runs), 'runs', len(cells), 'cells', len(jobs), 'jobs')
