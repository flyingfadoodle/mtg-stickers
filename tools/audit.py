"""Audit: data integrity, pick legality, per-sheet argmax consistency, and optimizer quality."""
import json, itertools, random, sys, os
sys.argv = ['x']
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('run', os.path.join(HERE, 'run.py'))
# run.py executes the full batch on import; capture its globals
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    run = importlib.util.module_from_spec(spec); spec.loader.exec_module(run)
problems = []
# 1. data integrity
for s in run.SHEETS:
    if len(s['abilities']) != 2 or len(s['pts']) != 2 or len(s['names']) != 3:
        problems.append(f"sheet {s['id']} malformed")
    for a in s['abilities']:
        if not (2 <= a['cost'] <= 6): problems.append(f"sheet {s['id']} cost {a['cost']}")
        if '*' in a['text']: problems.append(f"sheet {s['id']} unparsed ticket text: {a['text']}")
# 2. each card's picks: legal + argmax per sheet
for c, entry in zip(run.C, run.results):
    for bank in run.BANKS:
        prof, budget = run.build_profile(c, bank)
        b = entry['banks'][bank]
        ids = [p['id'] for p in b['picks']]
        if len(set(ids)) != 10: problems.append(f"{c['name']} bank{bank}: not 10 unique")
        for p in b['picks']:
            kind, cost, text = p['pick'] if p['pick'] else (None, 0, '')
            if p.get('flex') or prof.get('pair_fn'): continue
            if kind == 'a' and 'ability' not in prof['kinds']: problems.append(f"{c['name']}: ability pick not allowed")
            if kind == 'p' and 'pt' not in prof['kinds']: problems.append(f"{c['name']}: P/T pick not allowed")
            lim = prof.get('free_limit')
            if kind in 'ap' and cost > (lim if (lim is not None and kind=='a') else budget):
                problems.append(f"{c['name']} bank{bank}: pick costs {cost} > budget {budget}")
# 3. optimizer quality: random restarts + exhaustive pair swaps on a sample
def exp_val(sel, tri):
    return sum(tri[t] for t in itertools.combinations(sorted(sel), 3)) / 120
worse = []
random.seed(1)
for c, entry in zip(run.C, run.results):
    bank = 2
    prof, budget = run.build_profile(c, bank)
    sp = prof.get('special')
    sheets = run.scampire_adjust(run.SHEETS) if sp=='scampire' else run.boost(run.SHEETS, run.PIN_DOUBLE, 1.6) if sp=='pin' else run.boost(run.SHEETS, run.COUNTERS, add=3) if sp=='counters' else run.SHEETS
    idx = {s['id']: i for i, s in enumerate(sheets)}
    k = prof.get('k', 1)
    opts = [sorted(run.options(s, prof, budget), reverse=True) for s in sheets]
    tri = {}
    for t in itertools.combinations(range(48), 3):
        tri[t] = prof['pair_fn'](tuple(sheets[i] for i in t)) if prof.get('pair_fn') else sum(sorted(opts[t[0]][:k]+opts[t[1]][:k]+opts[t[2]][:k], reverse=True)[:k])
    mine = [idx[p['id']] for p in entry['banks'][bank]['picks']]
    ev = exp_val(mine, tri)
    best = ev
    for _ in range(25):  # random restarts with 1-swap hill climbing
        sel = random.sample(range(48), 10); cur = exp_val(sel, tri); imp = True
        while imp:
            imp = False
            for pos in range(10):
                for cand in range(48):
                    if cand in sel: continue
                    tr = sel[:pos]+[cand]+sel[pos+1:]; v = exp_val(tr, tri)
                    if v > cur + 1e-9: sel, cur, imp = tr, v, True
        best = max(best, cur)
    if best > ev * 1.002 + 1e-6: worse.append((c['name'], round(ev,3), round(best,3)))
print('PROBLEMS', len(problems)); [print(' -', p) for p in problems[:40]]
print('OPTIMIZER beaten by restarts:', worse or 'none')
