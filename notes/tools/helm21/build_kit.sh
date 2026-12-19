#!/bin/bash
# reassemble helmkit.py from its parts
cd "$(dirname "$0")" && python3 - <<'PY'
g=lambda f: open(f).read()
b=g('generic_b.py')
d=g('generic_d.py').replace('_tubekit_patched','_helmkit_patched')
head_d='\n\n# -- hooks ---------------------------------------------------------------------------------------------------------------\n\n_STEP: list = []\n_RESET: list = []\n_ENV: dict = {"env": None}\n\n\n'
i=d.index('class _Finder')
d=d[:i]+g('kit_patch.py').lstrip('\n')+'\n\n'+d[i:]
out=g('kit_head.py')+'\n'+g('generic_a.py')+g('kit_shapes.py')+g('kit_parts.py')+'\n\n# -- authoring helpers -----------------------------------------------------------------------------------------------\n\n'+b+g('kit_spawn.py')+'\n\n# -- run time ----------------------------------------------------------------------------------------------------------\n\n'+g('generic_c.py')+head_d+d+'\n\ninstall()\n'
open('helmkit.py','w').write(out)
PY
