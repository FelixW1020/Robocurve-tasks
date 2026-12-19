import json, re, collections, datetime, sys
P = json.load(open(sys.argv[1]))
now = datetime.datetime.now(datetime.timezone.utc)
def dt(s): return datetime.datetime.fromisoformat(s)
def flags(b):
    m = re.search(r'Flags:\s*(.+)', b)
    if not m: return []
    fl = [f.strip() for f in re.split(r'\s*·\s*', m.group(1)) if f.strip()]
    return [re.sub(r'^Note for the team:.*', 'Note for the team', f) for f in fl]
def crit(b): return re.findall(r'(Importance|Construct validity|Scoring|Clarity and reproducibility|Feasibility) \(not met\)', b)
def norm_flag(f):
    f = re.sub(r'Duplicate of \[?TK-[A-Z0-9]+\]?(\([^)]*\))?.*', 'Duplicate of an existing task', f)
    f = re.sub(r'\[TK-[A-Z0-9]+\]\([^)]*\)', 'TK', f)
    f = re.sub(r'Ability tested meaningfully overlaps with .*', 'Overlaps a popular task set / existing task', f)
    f = re.sub(r'Task measures the same capability/risk as .*', 'Same capability as an earlier task', f)
    return f[:70]
fin_first = collections.Counter(); fin_later = collections.Counter(); fin_recent = collections.Counter(); nota_crit = collections.Counter(); nota_flags = collections.Counter(); fin_crit = collections.Counter(); oneliners = collections.Counter(); oneliners_recent = collections.Counter()
nf = nfl = nr = nn = 0
for p in P:
    for i, (k, d, b) in enumerate(p['rev']):
        if k == 'final':
            fl = [norm_flag(f) for f in flags(b)]
            body = b.split('\n', 2)
            if not fl:
                txt = re.sub(r'\*\*Not accepted: final\*\* \(TK-[A-Z0-9]+\)\.?', '', b).strip().split('\n')[0][:90]
                if txt.startswith('Importance (not met)'): txt = 'Importance (not met), free text'
                oneliners[txt] += 1
                if dt(d) > now - datetime.timedelta(hours=60): oneliners_recent[txt] += 1
            tgt = fin_first if i == 0 else fin_later
            for f in set(fl): tgt[f] += 1
            if i == 0: nf += 1
            else: nfl += 1
            if dt(d) > now - datetime.timedelta(hours=60):
                nr += 1
                for f in set(fl): fin_recent[f] += 1
            for c in set(crit(b)): fin_crit[c] += 1
        elif k == 'nota':
            nn += 1
            for c in set(crit(b)): nota_crit[c] += 1
            for f in set(norm_flag(f) for f in flags(b)): nota_flags[f] += 1
def show(title, c, n, k=14):
    print(f'\n{title} (n={n})')
    for a, b in c.most_common(k): print(f'  {b:5d} {100*b/n:5.1f}%  {a}')
show('FINAL on first review: flags', fin_first, nf)
show('FINAL after an earlier sent-back: flags', fin_later, nfl, 10)
show('FINAL in the last 60 h: flags', fin_recent, nr, 10)
show('FINAL with no Flags line: first line', oneliners, sum(oneliners.values()), 12)
show('  ... of those, last 60 h', oneliners_recent, max(1, sum(oneliners_recent.values())), 8)
show('FINAL: criteria marked not met', fin_crit, nf + nfl, 6)
show('SENT BACK: criteria marked not met', nota_crit, nn, 6)
show('SENT BACK: flags', nota_flags, nn, 10)
