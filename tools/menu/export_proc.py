"""Model ids for the stock settings, read from the decoded static node tables (nodes.json).

For every setting root node cmnViewSettingNodeRoot<Key>:
  procId   = property 14 of the root node                         (CmnSettingNodeUtil::getProcIdForItem)
  procVal  = property 16 of each option child, else property 15   (CmnSettingNodeUtil::getProcValIdForItem; 15 is used when 16 is missing or procId == 0x19)
Applying a choice is then CmnViewProcessDataMgr slot 17 (procId, procVal); reading is slot 3 (procId, &procVal): see the disassembly of
CmnSettingNodeUtil::setValueToModel / getValue in viewUnified2.so.

  python tools/menu/export_proc.py            -> tools/menu/proc_map.json  (+ a coverage line)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def build():
    nl = json.load(open(os.path.join(HERE, 'nodes.json'), encoding='utf-8'))['nodes']
    by = {n['name']: n for n in nl}
    schema = json.load(open(os.path.join(HERE, 'settings_schema.json'), encoding='utf-8'))
    out = {}
    for s in schema:
        root = by.get('cmnViewSettingNodeRoot' + s['key'])
        if not root:
            continue
        p = {}
        for a, f, v in (root.get('props') or []):
            p.setdefault(a, v)
        pid = p.get(14, -1)
        vals, his = [], []
        for c in root['children']:
            cn = by.get(c)
            if not cn:
                vals.append(-1)
                his.append(-1)
                continue
            q = {}
            for a, f, v in (cn.get('props') or []):
                q.setdefault(a, v)
            v = q.get(16, -1)
            if v == 0xffffffff or v == -1 or pid == 0x19:
                v = q.get(15, -1)
            v = -1 if v == 0xffffffff else v
            hi = q.get(17)   # property 17 = end of a value range (DriveMode bracket / self-timer variants ...)
            vals.append(v)
            his.append(hi if (hi is not None and hi != 0xffffffff and v >= 0 and hi >= v) else v)
        out[s['key']] = {'id': s['id'], 'procId': -1 if pid == 0xffffffff else pid, 'vals': vals, 'his': his}
    return out


if __name__ == '__main__':
    m = build()
    json.dump(m, open(os.path.join(HERE, 'proc_map.json'), 'w', encoding='utf-8'), indent=0)
    ok = [k for k, v in m.items() if v['procId'] >= 0 and v['vals'] and all(x >= 0 for x in v['vals'])]
    print('settings %d, with procId and complete option values %d' % (len(m), len(ok)))
