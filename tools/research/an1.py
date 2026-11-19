import json, re, collections, statistics, datetime, sys
P = [json.loads(l) for l in open(sys.argv[1])]
def dt(s): return datetime.datetime.fromisoformat(s.replace('Z', '+00:00'))
def kind(b):
    b = b.lstrip()
    if b.startswith('Received as'): return 'recv'
    if b.startswith('**Accepted**'): return 'acc'
    if b.startswith('**Not accepted: final**'): return 'final'
    if b.startswith('**Not accepted**'): return 'nota'
    if "couldn’t be submitted" in b or "couldn't be submitted" in b: return 'refused'
    return 'other'
for p in P:
    p['ev'] = [(kind(c['b']), dt(c['d']), c['b']) for c in p['cm']]
    p['rev'] = [e for e in p['ev'] if e[0] in ('acc', 'final', 'nota')]
out = collections.Counter()
for p in P:
    ks = [e[0] for e in p['rev']]
    if p['s'] == 'MERGED': out['merged'] += 1
    elif ks and ks[-1] == 'final': out['final'] += 1
    elif ks and ks[-1] == 'nota': out['sent back, last word (open or lapsed)'] += 1
    elif any(e[0] == 'recv' for e in p['ev']) and not ks: out['received, no review yet' if p['s'] == 'OPEN' else 'received then closed unreviewed'] += 1
    else: out['never received / other'] += 1
print('PRs', len(P), dict(out))
nrev = collections.Counter(e[0] for p in P for e in p['rev'])
print('review decisions', dict(nrev), 'total', sum(nrev.values()))
print('truncated comment lists (over 40):', sum(1 for p in P if p['cc'] > 40))
# decisions by day
byday = collections.defaultdict(collections.Counter)
for p in P:
    for k, d, b in p['rev']: byday[d.strftime('%m-%d')][k] += 1
print('\nday      acc  sent-back  final   acc share of decisions')
for d in sorted(byday):
    c = byday[d]; t = sum(c.values())
    if t >= 10: print(f"{d}   {c['acc']:4d}   {c['nota']:6d}  {c['final']:5d}   {100*c['acc']/t:5.1f}%")
# versions before acceptance
vb = collections.Counter(sum(1 for e in p['rev'] if e[0] == 'nota') for p in P if p['s'] == 'MERGED')
tot = sum(vb.values())
print('\nmerged PRs by number of earlier sent-back reviews:', {k: vb[k] for k in sorted(vb)}, ' first-time share %.0f%%' % (100 * vb[0] / tot))
# fate after first review
fate = collections.defaultdict(collections.Counter)
for p in P:
    if not p['rev']: continue
    first = p['rev'][0][0]; last = p['rev'][-1][0]
    if p['s'] == 'MERGED': end = 'merged'
    elif last == 'final': end = 'final'
    elif last == 'nota':
        age = (datetime.datetime.now(datetime.timezone.utc) - p['rev'][-1][1]).total_seconds() / 3600
        pend = any(e[0] == 'recv' and e[1] > p['rev'][-1][1] for e in p['ev'])
        end = 'revision waiting' if pend else ('lapsed (48h+)' if age > 48 else 'still in hold')
    else: end = 'other'
    fate[first][end] += 1
print('\nfate by FIRST review outcome:')
for k in ('acc', 'nota', 'final'):
    c = fate[k]; t = sum(c.values()); print(' ', k, t, {a: f"{b} ({100*b/t:.0f}%)" for a, b in c.most_common()})
# of sent-back PRs that got at least one revision reviewed
rv = collections.Counter()
for p in P:
    ks = [e[0] for e in p['rev']]
    if len(ks) >= 2 and ks[0] == 'nota':
        rv['merged' if p['s'] == 'MERGED' else ('final' if ks[-1] == 'final' else 'still sent back')] += 1
t = sum(rv.values()); print('\nsent back first AND revised at least once (a second review exists):', t, {a: f"{b} ({100*b/t:.0f}%)" for a, b in rv.most_common()})
# second-review outcome specifically
sec = collections.Counter(p['rev'][1][0] for p in P if len(p['rev']) >= 2 and p['rev'][0][0] == 'nota')
t = sum(sec.values()); print('outcome of the SECOND review after a sent-back first:', {a: f"{b} ({100*b/t:.0f}%)" for a, b in sec.most_common()})
# time to decision
lat = []
for p in P:
    last_recv = None
    for k, d, b in p['ev']:
        if k == 'recv': last_recv = d
        elif k in ('acc', 'nota', 'final') and last_recv: lat.append(((d - last_recv).total_seconds() / 3600, d)); last_recv = None
import statistics as st
recent = [h for h, d in lat if d > datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=36)]
print('\nhours from receipt to decision: all median %.1f, p25 %.1f, p75 %.1f, n %d | last 36 h median %.1f, p75 %.1f, n %d' % (st.median(h for h, _ in lat), st.quantiles([h for h, _ in lat], n=4)[0], st.quantiles([h for h, _ in lat], n=4)[2], len(lat), st.median(recent), st.quantiles(recent, n=4)[2], len(recent)))
json.dump([{k: v for k, v in p.items() if k not in ('ev', 'rev', 'cm')} | {'rev': [(k, d.isoformat(), b) for k, d, b in p['rev']]} for p in P], open(sys.argv[1].replace('prs.jsonl', 'parsed.json'), 'w'))
