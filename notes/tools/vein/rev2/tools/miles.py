import json, sys
for path in sys.argv[1:]:
    r = json.load(open(path)); tr = r['trace']
    def first(pred):
        for t in tr:
            try:
                if pred(t): return t['step']
            except Exception: pass
        return None
    k = lambda t: t['task']
    out = {
      'score/steps': (r['task_score'], r['success'], r['steps']),
      'drawn(>=5mm)': first(lambda t: k(t)['drawn']),
      'closed on barrel': first(lambda t: t['hands']['left']['gap_mm'] < 20),
      'on skin (resist 1.0)': first(lambda t: k(t)['resist_N'] >= 0.99),
      'in skin': first(lambda t: k(t)['state'] == 'in'),
      'wall 0.4 seen': first(lambda t: abs(k(t)['resist_N'] - 0.4) < 0.01),
      'in vein': first(lambda t: k(t)['in_vein']),
      'score 0.25': first(lambda t: t['score'] == 0.25), 'score 0.5': first(lambda t: t['score'] == 0.5),
      'score 0.75': first(lambda t: t['score'] == 0.75), 'score 1.0': first(lambda t: t['score'] == 1.0),
      'through': first(lambda t: k(t)['through']), 'void': r['end']['task']['void'],
      'max traction': max(k(t)['traction_mm'] for t in tr), 'end traction': r['end']['task']['traction_mm'],
      'entry angle/bevel/mm': (r['end']['task']['entry_angle'], r['end']['task']['entry_bevel'], r['end']['task']['entry_mm']),
      'end depth/tip/angle': (r['end']['task']['depth_mm'], r['end']['task']['tip_mm'], r['end']['task']['angle']),
      'nearest gripper mm': r['end']['task']['nearest_other_gripper_mm'], 'felt': r.get('felt'),
      'max left lead mm (on skin)': max((sum((a-b)**2 for a,b in zip(t['hands']['left']['tool_mm'], t['hands']['left']['want_mm']))**0.5 for t in tr if k(t)['resist_N']>=0.99), default=None),
      'holder end': r['end']['task']['holder'], 'still': r['end']['task']['still'], 'vein_x': r['end']['task']['vein_x_mm'],
    }
    print(path.split('rev2/')[-1]); [print('   ', a, b) for a, b in out.items()]
