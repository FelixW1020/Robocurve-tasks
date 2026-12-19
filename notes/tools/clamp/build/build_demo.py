import sys
src = open("/Users/felixwang1020/wt-fan/tasks/put-a-table-fan-back-together/demo.py").read().split("\n")
L = lambda a, b: "\n".join(src[a - 1:b]) + "\n"
base = L(26, 115)
assert base.startswith("import json") and base.rstrip().endswith("yield"), base[-80:]
tools = L(194, 259)
assert tools.startswith("def glide(") and "def axis_turn" in tools and "def plan" not in tools, tools[-200:]
mp4 = L(627, 635)
assert mp4.startswith("def _write_mp4"), mp4[:40]
out = open("demo_head.py").read() + base + "\n\n" + open("demo_body.py").read() + tools + "\n" + open("demo_script.py").read() + mp4 + "\n" + open("demo_run.py").read()
open(sys.argv[1], "w").write(out)
print(len(out.split("\n")), "lines")
