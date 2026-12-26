"""Check public release completeness without opening a device or executing payloads."""
from pathlib import Path
import argparse, hashlib, json, re

def check(folder):
    sums=folder/'SHA256SUMS.txt'
    rows={}
    errors=[]
    if sums.is_file():
        for line in sums.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip() or line.startswith('#'):continue
            m=re.fullmatch(r'([0-9A-Fa-f]{64})\s+\*?([\w.-]+)',line.strip())
            if not m or m[2] in rows:
                errors.append('invalid or duplicate manifest line')
                continue
            rows[m[2]]=m[1].lower()
    else:errors.append('missing checksum manifest')
    required={'liba7r_menu_product_v21.so','liba7r_startup_full_v14.so','a7r-boot-guard-v21.elf'}
    for key in sorted(required | set(rows)):
        path=folder/key
        if not path.is_file() or path.is_symlink() or path.resolve().parent!=folder.resolve():
            errors.append('missing or unsafe: '+key)
        elif key not in rows or hashlib.sha256(path.read_bytes()).hexdigest()!=rows[key]:
            errors.append('unverified: '+key)
    return dict(minimum_files_verified=not errors,errors=errors,scope='Files only. Does not verify USB installation or grant release approval.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    result=check(parser.parse_args().folder)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['minimum_files_verified'] else 1)
