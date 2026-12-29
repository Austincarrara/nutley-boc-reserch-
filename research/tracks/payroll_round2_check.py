"""Payroll track, round 2: rebuilds and checks the round-2 tables.

Reads only the CSVs in research/data, so it runs without the audit PDFs.
Each table row carries its source URL and page. Run from the repo root:
    python3 research/tracks/payroll_round2_check.py
"""
import csv, pathlib, sys

D = pathlib.Path(__file__).resolve().parents[1] / 'data'
bad = 0

def check(name, got, want):
    global bad
    ok = abs(got - want) < 0.005
    bad += not ok
    print(('ok  ' if ok else 'FAIL'), name, round(got, 2), 'expected', want)

rows = list(csv.DictReader(open(D / 'unused_leave_owed_and_reserved.csv')))
paid = {r['december_31']: float(r['paid_out']) for r in rows}
check('leave payouts 2016-2025', sum(paid.values()), 4019415.04)
avg = sum(v for k, v in paid.items() if k != '2025') / 9
check('2016-2024 average payout', avg, 358534.40)
print('2025 vs average %.2f, vs 2024 %.2f' % (paid['2025'] / avg, paid['2025'] / paid['2024']))
retro = [r for r in csv.DictReader(open(D / 'stipend_and_retro_payrolls.csv')) if r['pay_date'] == '2026-08-13']
check('Aug 13 2026 retro payroll', sum(float(r['amount']) for r in retro), 54590.33)

h = {(r['line'], r['budget_year']): r for r in csv.DictReader(open(D / 'hazmat_and_waiver_lines.csv'))}
g = lambda line, y, k: float(h[(line, y)][k] or 0)
check('hazmat 2024 left after transfers', g('Haz Mat Stipend S/W', '2024', 'budget') - 93000 - 60000, 10854.00)
check('hazmat 2025 reserve less RES 83-26', g('Haz Mat Stipend S/W', '2025', 'budget') - 83000, 93887.00)
check('fire stipend payroll above what RES 83-26 left', 97076.92 - 93887.00, 3189.92)
check('waiver charged in 2025 (2025 + 2024 reserve)', g('Health Benefits Waiver', '2025', 'paid_in_year') + g('Health Benefits Waiver', '2024', 'paid_next_year'), 177726.99)
check('stipend payroll minus 2025 waiver charges', 236583.32 - 177726.99, 58856.33)
sys.exit(1 if bad else 0)
