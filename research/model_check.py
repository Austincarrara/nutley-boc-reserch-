#!/usr/bin/env python3
"""Robustness checks on the evidence-weight scoring model that ranks the findings.

Usage: python3 research/model_check.py

Reads research/data/findings_index.csv and repeats the scoring in build_research.py
(same formula, same weights, same random seed). It first checks that it reproduces the
committed rank, priority and steadiness of every finding, then runs the checks written up
in WEIGHTS_AND_DATA_FIXES.md under "Continued research on the scoring model".
It writes research/model_check_results.csv. It does not change any other file.
Standard library only.
"""
import csv, math, os, random, statistics as S, collections

HERE = os.path.dirname(os.path.abspath(__file__))
KB = os.path.dirname(HERE)
IX = list(csv.DictReader(open(os.path.join(HERE, 'data', 'findings_index.csv'))))
KINDS = ['printed', 'math', 'not found', 'match', 'outside', 'law reading', 'recording']
has = lambda r, k: k in r['rests_on'].lower()
CNT = {k: sum(has(r, k) for r in IX) for k in KINDS}
TAGS = list(csv.DictReader(open(os.path.join(KB, 'research/data/mistake_evidence.csv'))))
WRONG = {k: sum(t['evidence_that_failed'] == k for t in TAGS) for k in ('printed', 'math', 'not found', 'match')}   # as in build_research.py
UNCLEAR = sum(t['evidence_that_failed'] == 'unclear' for t in TAGS)
JUDGED = {'outside': .90, 'law reading': .70, 'recording': .95}
MAT = {'High': 1.0, 'Medium': .6, 'Low': .3}
ORD = {'Weak': .9, 'Possible': .6, 'Likely': .3}
CAP = {'High': 1.0, 'Medium': .79, 'Low': .54}
PRE = [(r['label'], [k for k in KINDS if has(r, k)], float(r['records_posted'] or 1), r['matters'],
        r['ordinary_explanation'], CAP[r['my_first_grade']]) for r in IX]
OUT = []


def note(check, result, value=''):
    OUT.append((check, result, value))


def weight(k, wrong, rule='plus_half'):
    n = CNT[k]
    if rule == 'plus_half': return round(1 - (wrong + .5) / (n + 1), 2)
    if rule == 'raw': return round(1 - wrong / n, 2)
    if rule == 'laplace': return round(1 - (wrong + 1) / (n + 2), 2)


def weights(wrong=WRONG, rule='plus_half'):
    wt = {k: weight(k, n, rule) for k, n in wrong.items()}
    wt.update(JUDGED)
    return wt


WT = weights()


def facts(ks, cov, cap, wt, use_cap=True, combine='product'):
    if combine == 'product':
        x = cov
        for k in ks: x *= wt[k]
    elif combine == 'weakest':
        x = cov * min([wt[k] for k in ks] or [1])
    elif combine == 'mean':
        x = cov * (sum(wt[k] for k in ks) / len(ks) if ks else 1)
    return min(x, cap) if use_cap else x


def rank(wt=WT, mat=MAT, ordi=ORD, use_cap=True, combine='product', use_cov=True):
    top = max(ordi.values())
    sc = {l: 100 * facts(ks, cov if use_cov else 1, cap, wt, use_cap, combine) * mat[m] * ordi[o] / top
          for l, ks, cov, m, o, cap in PRE}
    return sc, sorted(sc, key=lambda k: (-sc[k], k))


band = lambda p: 'High' if p >= .8 else 'Medium' if p >= .55 else 'Low'


def high_both(wt, use_cap=True):
    return [l for l, ks, cov, m, o, cap in PRE if band(facts(ks, cov, cap, wt, use_cap)) == 'High' and m == 'High']


def steadiness(N=2000, seed=26):
    rng = random.Random(seed); top = {}
    for _ in range(N):
        u = rng.uniform
        wt = {'printed': u(.97, 1), 'math': u(.75, .93), 'not found': u(.7, .92), 'match': u(.75, .95),
              'outside': u(.8, .98), 'law reading': u(.5, .9), 'recording': u(.85, .99)}
        lo = u(.15, .45); mi = u(max(lo + .05, .4), .8); l2 = u(.15, .45); m2 = u(max(l2 + .05, .4), .8)
        _, order = rank(wt, {'High': 1.0, 'Medium': mi, 'Low': lo}, {'Weak': u(.82, .98), 'Possible': m2, 'Likely': l2})
        for k in order[:30]: top[k] = top.get(k, 0) + 1
    return {k: 100 * v / N for k, v in top.items()}


def midranks(d):
    s = sorted(d, key=lambda k: d[k]); r = {}; i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and d[s[j + 1]] == d[s[i]]: j += 1
        for k in s[i:j + 1]: r[k] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = midranks(a), midranks(b); L = list(a)
    ma, mb = S.mean(ra.values()), S.mean(rb.values())
    return sum((ra[l] - ma) * (rb[l] - mb) for l in L) / math.sqrt(
        sum((ra[l] - ma) ** 2 for l in L) * sum((rb[l] - mb) ** 2 for l in L))


def topset(s, n):
    """Findings scoring at least as much as the n-th, ties kept, so tie-break order doesn't matter."""
    cut = sorted(s.values(), reverse=True)[n - 1] - 1e-9
    return {k for k, v in s.items() if v >= cut}


def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d, (c + m) / d


SC, RK = rank()

# 1. reproduce the committed scores
bad = [r['label'] for r in IX
       if int(r['rank']) != RK.index(r['label']) + 1 or int(r['priority']) != round(SC[r['label']])]
note('Reproduce committed rank and priority', f'{len(IX) - len(bad)} of {len(IX)} findings match')
ST = steadiness()
bad_st = [r['label'] for r in IX if int(r['how_steady'].rstrip('%')) != round(ST.get(r['label'], 0))]
note('Reproduce committed steadiness (seed 26, 2,000 draws)', f'{len(IX) - len(bad_st)} of {len(IX)} findings match')
note('Weights', ', '.join(f'{k} {WT[k]:.2f}' for k in KINDS))
note('Findings', len(IX))
HB = high_both(WT)
note('High on both scales', f'{len(HB)} of {len(IX)}')
note('Top 10', ', '.join(RK[:10]))
note('Top 14 stay in top 30, least steady', f"{min(ST[k] for k in RK[:14]):.2f}%")
note('Top 20 stay in top 30, least steady', f"{min(ST[k] for k in RK[:20]):.2f}%")
for seed in (1, 2, 3, 7, 99):
    st = steadiness(seed=seed)
    note(f'Steadiness with seed {seed}', f"top 14 min {min(st[k] for k in RK[:14]):.1f}%, top 20 min {min(st[k] for k in RK[:20]):.1f}%")

# 2. the backtest, as build_research.py runs it
allf = [facts(ks, cov, cap, WT) for l, ks, cov, m, o, cap in PRE]
med = S.median(allf)
loo = [weight(k, n - 1) for k, n in WRONG.items() for _ in range(n)]
loo[0] = round(loo[0] * WT['law reading'], 2)   # TT also leaned on a reading of a law
note('Backtest: median chance it holds', round(med, 2))
note('Backtest: mistakes scored below the median', f'{sum(x < med for x in loo)} of {len(loo)}')
for v in sorted(set(loo)):
    note(f'Backtest: leave-one-out score {v}', f'{loo.count(v)} mistakes; {sum(f <= v + 1e-9 for f in allf)} of {len(allf)} findings score at or below it')

# 3. uncertainty of the measured weights
for k, n in WRONG.items():
    lo, hi = wilson(CNT[k] - n, CNT[k])
    note(f'Weight {k}: 95% Wilson interval', f'{WT[k]:.2f} (from {n} corrected of {CNT[k]} findings)', f'{lo:.3f} to {hi:.3f}')

# 4. the High line
P = {l: facts(ks, cov, cap, WT) for l, ks, cov, m, o, cap in PRE}
note('Findings with chance it holds between 0.78 and 0.82', sum(0.78 <= v <= 0.82 for v in P.values()))
note('Findings with chance it holds exactly 0.81', sum(abs(v - 0.81) < 1e-9 for v in P.values()))
for mw in (0.78, 0.79, 0.80, 0.81, 0.82):
    wt = dict(WT); wt['math'] = mw
    note(f'Math weight {mw:.2f}', f'High on both: {len(high_both(wt))}')

# 5. the mistakes tagged 'unclear': what if they all belonged to one measured kind?
for name, extra in (('all unclear counted as math', {'math': UNCLEAR}), ('all unclear counted as not found', {'not found': UNCLEAR}),
                    ('all unclear counted as match', {'match': UNCLEAR})):
    wr = dict(WRONG); wr.update({k: wr[k] + v for k, v in extra.items()})
    wt = weights(wr); s_, order = rank(wt); hb = high_both(wt)
    note(f'Unclear mistakes ({UNCLEAR}): {name}', ', '.join(f'{k} {wt[k]:.2f}' for k in WRONG) + f'; High on both {len(hb)}; '
         f'top 10 shared {len(set(order[:10]) & set(RK[:10]))}; Spearman {spearman(SC, s_):.3f}')
OLD = {'printed': 1.0, 'math': 0.81, 'not found': 0.86, 'match': 0.88, 'outside': .90, 'law reading': .70, 'recording': .95}
s_old, o_old = rank(OLD)
note('Old hand-set counts (printed 0, math 14, not found 9, match 2)', f'High on both {len(high_both(OLD))}; top 10 shared {len(set(o_old[:10]) & set(RK[:10]))}; Spearman {spearman(SC, s_old):.3f}')
note('Old top 10', ', '.join(o_old[:10]))
note('Current top 10', ', '.join(RK[:10]))

# 6. other ways to turn error counts into weights
for rule in ('raw', 'laplace'):
    wt = weights(rule=rule)
    note(f'Weight rule {rule}', ', '.join(f'{k} {wt[k]:.2f}' for k in WRONG) + f'; High on both {len(high_both(wt))}')
wl = {k: round(wilson(CNT[k] - n, CNT[k])[0], 2) for k, n in WRONG.items()}; wl.update(JUDGED)
s, order = rank(wl)
note('Weights at the 95% lower bound', ', '.join(f'{k} {wl[k]:.2f}' for k in WRONG) + f'; High on both {len(high_both(wl))}; '
     f'top 10 shared {len(topset(s, 10) & topset(SC, 10))}')

# 7. ablations and alternative combinations
variants = {
    'Without the hand-grade cap': dict(use_cap=False),
    'Without the records-on-file multiplier': dict(use_cov=False),
    'Weakest evidence only, instead of the product': dict(combine='weakest'),
    'Average evidence weight, instead of the product': dict(combine='mean'),
    'Evidence weights all 1 (judged inputs, coverage and cap only)': dict(wt={k: 1.0 for k in WT}),
    'Judged inputs only (no evidence, coverage or cap)': dict(wt={k: 1.0 for k in WT}, use_cov=False, use_cap=False),
    'Evidence only (no matters or ordinary-explanation factor)': dict(mat={'High': 1, 'Medium': 1, 'Low': 1}, ordi={'Weak': 1, 'Possible': 1, 'Likely': 1}),
    'Without the ordinary-explanation factor': dict(ordi={'Weak': 1, 'Possible': 1, 'Likely': 1}),
    'Without the matters factor': dict(mat={'High': 1, 'Medium': 1, 'Low': 1}),
}
for name, kw in variants.items():
    s, order = rank(**kw)
    A10, B10, A20, B20 = topset(SC, 10), topset(s, 10), topset(SC, 20), topset(s, 20)
    note(name, f'Spearman {spearman(SC, s):.3f}; top 10 shared {len(A10 & B10)} of {len(A10)} (other set {len(B10)}); '
         f'top 20 shared {len(A20 & B20)} of {len(A20)} (other set {len(B20)})')
note('Without the hand-grade cap: High on both', len(high_both(WT, use_cap=False)))
note('Hand-grade cap lowers the score of', sum(1 for l, ks, cov, m, o, cap in PRE if cap < facts(ks, cov, 1, WT, use_cap=False)))

# 8. how much of the ranking comes from judgment
lg = math.log
F = {l: lg(facts(ks, cov, cap, WT)) for l, ks, cov, m, o, cap in PRE}
M = {l: lg(MAT[m]) for l, ks, cov, m, o, cap in PRE}
O = {l: lg(ORD[o]) for l, ks, cov, m, o, cap in PRE}
Y = {l: lg(SC[l]) for l in SC}
def covar(a, b):
    ma, mb = S.mean(a.values()), S.mean(b.values())
    return sum((a[l] - ma) * (b[l] - mb) for l in a) / len(a)
for name, X in (('evidence (chance it holds)', F), ('matters (judged)', M), ('ordinary explanation (judged)', O)):
    note(f'Share of priority variance: {name}', f'{covar(X, Y) / covar(Y, Y):.3f}')

# 9. ties
prs = collections.Counter(round(v) for v in SC.values())
note('Findings that share their rounded priority with another finding', sum(v for v in prs.values() if v > 1))
note('Distinct priority scores', len(prs))
order_ix = {r['label']: i for i, r in enumerate(IX)}
rk_idx = sorted(SC, key=lambda k: (-SC[k], order_ix[k]))
note('Positions that change if ties are broken by index order instead of label', sum(a != b for a, b in zip(RK, rk_idx)))

# 10. finding-level backtest: findings later corrected, scored as they stood just before the correction,
#     under the weights in use then and under the tagged weights now
import subprocess, io
def idx_at(c):
    txt = subprocess.run(['git', 'show', f'{c}:research/data/findings_index.csv'], cwd=KB, capture_output=True, text=True).stdout
    return list(csv.DictReader(io.StringIO(txt)))
CASES = [('32fa7c5', '10'), ('32fa7c5', 'SSS'), ('32fa7c5', 'TTT'), ('9e8c2d7', 'TT'), ('5c361f7', 'AAAAAA'), ('443ddcd', 'NNNNNN'), ('e81edaf', 'EEEEE')]
FIRST = {r['label']: r['my_first_grade'] for r in IX}   # the hand grade, from the current index
def score_rows(rows, wt):
    out = {}
    for r in rows:
        ks = [k for k in KINDS if has(r, k)]
        out[r['label']] = facts(ks, float(r['records_posted'] or 1), CAP[FIRST.get(r['label'], r.get('my_first_grade') or r['facts_sure'])], wt)
    return out
below_then = below_now = 0
for c, l in CASES:
    rows = idx_at(c); by = {r['label']: r for r in rows}
    wt_then = None
    p_then = float(by[l]['chance_it_holds'].rstrip('%')) / 100
    all_then = sorted(float(r['chance_it_holds'].rstrip('%')) / 100 for r in rows)
    med_then = S.median(all_then)
    p_now = score_rows([by[l]], WT)[l]
    all_now = sorted(score_rows(rows, WT).values()); med_now = S.median(all_now)
    below_then += p_then < med_then; below_now += p_now < med_now
    note(f'Finding-level backtest: {l} before correction (index at {c})',
         f'rank then {by[l]["rank"]} of {len(rows)}; chance then {p_then:.2f} (median then {med_then:.2f}); '
         f'chance with tagged weights {p_now:.2f} (median {med_now:.2f}); rests on {by[l]["rests_on"]}')
note('Finding-level backtest: corrected findings below the median chance', f'{below_then} of {len(CASES)} as scored then; {below_now} of {len(CASES)} with the tagged weights')
# AUC: chance that a corrected finding has a lower chance-it-holds than a random finding in the same index
def auc(pairs):
    wins = 0; n = 0
    for vals, v in pairs:
        for x in vals:
            n += 1; wins += (v < x) + 0.5 * (v == x)
    return wins / n
pa_then = []; pa_now = []
for c, l in CASES:
    rows = idx_at(c); by = {r['label']: r for r in rows}
    others = [float(r['chance_it_holds'].rstrip('%')) for r in rows if r['label'] != l]
    pa_then.append((others, float(by[l]['chance_it_holds'].rstrip('%'))))
    now = score_rows(rows, WT)
    pa_now.append(([now[r['label']] for r in rows if r['label'] != l], now[l]))
note('Finding-level backtest: AUC for lower chance-it-holds marking a later correction', f'{auc(pa_then):.3f} as scored then; {auc(pa_now):.3f} with tagged weights (0.5 = no better than chance)')

with open(os.path.join(HERE, 'model_check_results.csv'), 'w', newline='') as f:
    wr = csv.writer(f); wr.writerow(['check', 'result', 'value']); wr.writerows(OUT)
for row in OUT: print(' | '.join(str(x) for x in row))
