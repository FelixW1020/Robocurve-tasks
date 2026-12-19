import json, re, collections, sys, datetime
S = sys.argv[1]
P = json.load(open(S + '/parsed.json')); A = json.load(open(S + '/accepted.json'))
now = datetime.datetime.now(datetime.timezone.utc)
def dt(s): return datetime.datetime.fromisoformat(s)
imp = []
for p in P:
    for k, d, b in p['rev']:
        if k == 'final':
            m = re.search(r'Importance \(not met\):\s*(.+)', b)
            txt = m.group(1) if m else re.sub(r'\*\*Not accepted: final\*\* \(TK-[A-Z0-9]+\)\.?', '', b).strip().split('\n')[0]
            fl = re.search(r'Flags:\s*(.+)', b)
            imp.append((dt(d), (fl.group(1) + ' || ' if fl else '') + txt, p['t']))
themes = collections.OrderedDict([
 ('simplified, stand-in, proxy, abstract blocks, labels', r'simplif|stand-in|stand in|proxy|proxies|abstract|placeholder|generic (block|cylinder|box)|labels?\b|represented by|replac(es|ed|ing) the|omits|removes the|without the real|does not (model|represent|include)'),
 ('miniature or scaled', r'miniatur|scaled|scale model|one-third|half-scale|reduced-size|smaller than real|toy-sized'),
 ('pick-and-place, simple placing or pushing', r'pick[- ]and[- ]place|simple (placement|placing|transfer|pushing|press)|ordinary (placement|pick|transfer)|placing (blocks|objects)|moving (blocks|objects)|just (placing|moving)'),
 ('difficulty is perception, reading, knowledge, planning, memory', r"isn't robotic|not robotic|perception|reading|recogni[sz]|knowledge|knowing|reasoning|planning|memory|counting|arithmetic|decision|judg|identif|classif|visual"),
 ('already covered, duplicate, variant, overlaps', r'already|covered|duplicate|variant|overlap|same (capability|ability|skill)|existing task|repeats|similar to'),
 ('not regular work of 500,000, specialist, occasional', r'500,?000|regular work|core (job|work|task)|specialist|occasional|niche (occupation|job)|not shown to be|narrow occupation'),
 ('not relatable, not familiar, relevance unclear', r'relatab|familiar|everyday|relevance|contrived|artificial|unrealistic scenario|not something'),
 ('too simple physically, ability not sufficient', r'too simple|not sufficient|trivial|single (motion|press|push)|one-step|minimal dexterity|does not require|no dexter'),
 ('safety label on an ordinary task, or instruction gives it away', r'safety label|hazard is (not|only)|prescribes|spells out|tells the robot|instruction (already|itself|names|states|gives)'),
 ('not robot building or data-centre work', r'robot building|data[- ]cent|AI timelines'),
])
def code(n_hours=None):
    rows = [x for x in imp if n_hours is None or x[0] > now - datetime.timedelta(hours=n_hours)]
    c = collections.Counter()
    for _, t, _ in rows:
        for name, pat in themes.items():
            if re.search(pat, t, re.I): c[name] += 1
    return rows, c
for label, h in (('ALL finals', None), ('finals in the last 60 h', 60)):
    rows, c = code(h); n = len(rows)
    print(f'\n{label} (n={n}): share whose stated reason mentions each theme (a review can hit several)')
    for name in themes: print(f'  {100*c[name]/n:5.1f}%  {name}')
# abilities reviewers call already covered
cov = [t for _, t, _ in imp if re.search(r'already[- ]covered|already covered|covered (ability|by)|ability (is )?already', t, re.I)]
print('\n"already covered" statements:', len(cov))
grams = collections.Counter()
for t in cov:
    for m in re.finditer(r'((?:holding|turning|pressing|pushing|pulling|inserting|placing|sliding|opening|closing|lifting|pouring|stacking|sorting|threading|screwing|snapping|clipping|hooking|hanging|wiping|cutting|folding|grasping|picking)[a-z ,-]{0,60}?)(?:,| is | are |;|\.| an already| already)', t, re.I):
        grams[m.group(1).strip().lower()[:60]] += 1
print('  examples:', [g for g, _ in grams.most_common(18)])
for t in cov[-6:]: print('   -', t[:230])
