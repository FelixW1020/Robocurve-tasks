import json, re, collections, sys, statistics as st
S = sys.argv[1]
A = json.load(open(S + '/accepted.json')); P = json.load(open(S + '/parsed.json'))
cat = collections.Counter(a.get('category', '?') for a in A)
print('ACCEPTED by category:', dict(cat.most_common()))
kw = collections.Counter()
for a in A:
    k = a.get('keywords', [])
    if isinstance(k, str): k = [x.strip() for x in k.split(',')]
    for x in set(w.lower() for w in k): kw[x] += 1
print('top keywords:', [(k, v) for k, v in kw.most_common(22)])
def steps(a):
    m = re.search(r'([\d,]+)\s*steps', str(a.get('run_limit', '')))
    return int(m.group(1).replace(',', '')) if m else None
rl = [s for s in map(steps, A) if s]
print('run limit steps: median', st.median(rl), 'quartiles', st.quantiles(rl, n=4), 'min', min(rl), 'max', max(rl))
il = [len(a.get('instruction', '').split()) for a in A]
print('instruction words: median', st.median(il), 'quartiles', st.quantiles(il, n=4))
d0 = sum(1 for a in A if re.search(r'Dream-1[^;]*?:\s*0(\.0+)?\b', str(a.get('scores', ''))))
print('Dream-1 0.0 in scores:', d0, 'of', len(A))
for c in cat:
    sub = [a for a in A if a.get('category') == c]
    b = sum(1 for a in sub if 'bimanual' in str(a.get('keywords', '')).lower())
    print(f'  {c}: n={len(sub)} bimanual keyword {100*b/len(sub):.0f}%  median instruction words {st.median(len(a.get("instruction","").split()) for a in sub)}  median run limit {st.median([s for s in map(steps, sub) if s])}')
nf = collections.Counter(len(a['_files']) for a in A)
has = lambda pat: sum(1 for a in A if any(re.search(pat, f) for f in a['_files']))
print('files per task median', st.median(len(a['_files']) for a in A), '| has demo script', has(r'demo'), '| has tests', has(r'test'), '| has README', has(r'README'))
# title features: accepted task titles vs final PR titles
acc_t = [a.get('title', '') for a in A]
fin_t = [p['t'] for p in P if p['rev'] and p['rev'][-1][0] == 'final' and p['s'] != 'MERGED' and not re.match(r'(?i)add\b.*\btask$', p['t'])]
feats = {'colon': r':', 'while': r'\bwhile\b', 'without': r'\bwithout\b', 'then': r'\bthen\b', 'hold/steady/brace': r'\b(hold|holding|steady|steadying|brace|bracing|pin|pinning)\b', 'both/two hands': r'\b(both hands|two hands|both arms|one hand|other hand|hand to hand)\b', 'until': r'\buntil\b', 'sort/arrange/organize': r'\b(sort|arrange|organi[sz]e|group|order|stack|place|put|move|pick)\b', 'a number or unit': r'\d', 'press/push/pull/turn/slide/twist/squeeze': r'\b(press|push|pull|turn|slide|twist|squeeze|snap|click|latch|lock|thread|screw|clip|hook)\w*\b', 'before/after (order)': r'\b(before|after|first)\b', 'safely/safe': r'\bsafe'}
print(f'\nTITLE FEATURES            accepted (n={len(acc_t)})   final (n={len(fin_t)})')
for k, pat in feats.items():
    a = sum(1 for t in acc_t if re.search(pat, t, re.I)) / len(acc_t); f = sum(1 for t in fin_t if re.search(pat, t, re.I)) / len(fin_t)
    print(f'  {k:42s} {100*a:5.1f}%   {100*f:5.1f}%   x{a/max(f,1e-9):.2f}')
print('  title words median: accepted', st.median(len(t.split()) for t in acc_t), ' final', st.median(len(t.split()) for t in fin_t))
import math
def toks(t): return set(re.findall(r'[a-z]{3,}', t.lower()))
ca = collections.Counter(w for t in acc_t for w in toks(t)); cf = collections.Counter(w for t in fin_t for w in toks(t))
na, nf2 = len(acc_t), len(fin_t)
lo = {w: math.log((ca[w] + 0.5) / (na - ca[w] + 0.5)) - math.log((cf[w] + 0.5) / (nf2 - cf[w] + 0.5)) for w in set(ca) | set(cf) if ca[w] + cf[w] >= 12}
top = sorted(lo, key=lo.get, reverse=True)[:34]; bot = sorted(lo, key=lo.get)[:34]
print('\nwords far more common in ACCEPTED titles:', ', '.join(f'{w}({ca[w]}/{cf[w]})' for w in top))
print('\nwords far more common in FINAL titles:', ', '.join(f'{w}({ca[w]}/{cf[w]})' for w in bot))
