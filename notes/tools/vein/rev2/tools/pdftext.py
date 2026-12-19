import sys, re
from pypdf import PdfReader
r = PdfReader(sys.argv[1])
t = "\n".join((p.extract_text() or "") for p in r.pages)
open(sys.argv[2], "w").write(t)
print(len(t))
