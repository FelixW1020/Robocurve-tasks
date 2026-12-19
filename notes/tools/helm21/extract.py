"""Pull the generic blocks out of tubekit.py as text files (generic_a.py: pure helpers; generic_b.py: authoring and run time)."""
import ast, sys
src = open("/Users/felixwang1020/wt-tube/tasks/send-a-medication-by-pneumatic-tube/tubekit.py").read()
tree = ast.parse(src); lines = src.split("\n")
blocks = {}
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        start = (node.decorator_list[0].lineno if node.decorator_list else node.lineno) - 1
        blocks[node.name] = "\n".join(lines[start:node.end_lineno])
def take(names):
    return "\n\n\n".join(blocks[n] for n in names) + "\n"
open("generic_a.py", "w").write(take(["hull_faces", "_rotation", "place", "to_local", "_quat", "segment_distance"]))
open("generic_b.py", "w").write(take(["_material", "_Author", "_rigid_object"]))
open("generic_c.py", "w").write(take(["_t", "_np", "_origin", "write_pose", "_pose", "_rel", "_local_bounds", "_kit_state", "finger_points", "gripper_points"]))
open("generic_d.py", "w").write(take(["on_step", "on_reset", "env", "_patch_scene", "_Finder", "install"]))
for f in "abcd": print(f, len(open(f"generic_{f}.py").read().split("\n")))
