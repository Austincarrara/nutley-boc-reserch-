"""Re-adds the round-3 payroll figures. Run: python3 research/tracks/payroll_round3_check.py"""
import csv, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / 'data'
bad = []
def check(label, got, want):
    if got != want: bad.append(f'{label}: got {got!r}, expected {want!r}')

# 1. union agreements approved by the Board against the PERC contract list
rows = list(csv.DictReader(open(D / 'union_agreements_vs_perc.csv')))
approved_missing = [r for r in rows if r['on_perc'] == 'no' and r['board_action'].startswith('RES')]
check('Board-approved agreements not on PERC', len(approved_missing), 9)
check('agreements cited by ordinance only, not on PERC', len([r for r in rows if r['on_perc'] == 'no' and r['board_action'].startswith('no resolution found in')]), 1)
check('on PERC', sorted(r['agreement'][:9] for r in rows if r['on_perc'] == 'yes'), ['2009-2012', '2013-2015', '2013-2016', '2017-2020', '2021-2025'])

# 2. chiefs: ordinance maximum x 1.10 (longevity) x 274/260 (14 holidays on base plus longevity)
F = 1.1 * 274 / 260
for r in csv.DictReader(open(D / 'chief_pay_contract_formula.csv')):
    m, p = int(r['ordinance_maximum']), int(r['pension_reported_salary'])
    check(f"formula {r['year']} {r['title']}", int(r['maximum_x_1.10_x_274/260']), round(m * F))
    check(f"base {r['year']} {r['title']}", int(r['base_implied_by_formula']), round(p / F))
    if r['year'] == '2025':
        check(f"2025 {r['title']} within $5", abs(p - round(m * F)) <= 5, True)
check('Fire Chief 2024 base is the 2025 maximum less 2%', round(211055 / 1.02), 206917)
check('Police Chief 2022 base is the 2020 maximum', round(207216 / F), 178753)

# 3. terminal leave at contract day counts (daily rate = annual / 260)
check('IBEW 100 days at ORD 3588 maximum', round(66300 / 260 * 100, 2), 25500.0)
check('Teamsters 110 days at ORD 3596 Carpenter maximum', round(98500 / 260 * 110, 2), 41673.08)
check('code 55 days vs 100 days per $100,000', round(100000 / 260 * 45, 2), 17307.69)

# 4. December 29, 2025 stipend payroll: each line is a third of a round figure
lines = {'Public Affairs': 10000.00, 'Revenue & Finance': 43333.33, 'Public Safety': 39166.67, 'Public Works': 34266.66, 'Parks & Public Properties': 66833.33, 'Water/Sewer': 42983.33}
check('stipend payroll total', round(sum(lines.values()), 2), 236583.32)
check('times three', {k: round(v * 3, -1) for k, v in lines.items()}, {'Public Affairs': 30000.0, 'Revenue & Finance': 130000.0, 'Public Safety': 117500.0, 'Public Works': 102800.0, 'Parks & Public Properties': 200500.0, 'Water/Sewer': 128950.0})
check('non-safety lines', round(sum(v for k, v in lines.items() if k != 'Public Safety'), 2), 197416.65)

print('\n'.join(bad) if bad else 'round 3 checks passed')
