"""Replace @@GUID@@ / @@HEX32@@ placeholders with fresh ids and normalise all TMDL to CRLF
(the line ending Power BI Desktop wrote for this project)."""
import uuid, glob, sys, os
root = sys.argv[1]
n = 0
for f in glob.glob(os.path.join(root, "**/*.tmdl"), recursive=True):
    s = open(f, newline="").read()
    o = s
    while "@@GUID@@" in s:
        s = s.replace("@@GUID@@", str(uuid.uuid4()), 1); n += 1
    while "@@HEX32@@" in s:
        s = s.replace("@@HEX32@@", uuid.uuid4().hex, 1); n += 1
    s = s.replace("\r\n", "\n").replace("\n", "\r\n")
    if s != o:
        open(f, "w", newline="").write(s); print("finalised", os.path.relpath(f, root))
print("ids generated:", n)
