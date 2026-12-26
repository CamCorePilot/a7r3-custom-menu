import hashlib
import pathlib
import re

root = pathlib.Path(r"C:\Deepseek document\a7r3_fw_v310")
h = (root / "src/a7r3-boot-runtime/publishers/two-step-publish/publication_identity.h").read_text()
art = root / "dumps/deploy/artifacts"
entries = re.findall(r'\{"(/usr[^"]+)",(\d+),\d+,\d+,\d+,"([0-9a-f]{64})"\}', h)
print("deps", len(entries))
for path, size, sha in entries:
    name = path.split("/")[-1]
    f = art / name
    ok = f.is_file() and f.stat().st_size == int(size) and hashlib.sha256(f.read_bytes()).hexdigest() == sha
    print("OK  " if ok else "MISS", name, size)
print("owner", re.search(r"NEW_OWNER_BYTES (\d+)", h).group(1), re.search(r'NEW_OWNER_SHA "([0-9a-f]+)"', h).group(1)[:16])
print("imdb", re.search(r'ACCEPTED_REGISTRY_SHA "([0-9a-f]+)"', h).group(1)[:16])
