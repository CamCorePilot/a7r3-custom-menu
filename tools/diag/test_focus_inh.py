"""Run from the project root in WSL. Only consumes local files and saved snapshots."""
from pathlib import Path
import json
import struct
import subprocess
import tempfile

HARNESS = r"""
#define main camera_main
#include "focus-inh.c"
#undef main
#include <assert.h>
int main(void) {
    struct stat a,b,c;
    assert(verified("build/im.elf",IM_HASH,&a)>=0);
    assert(verified("build/im.elf",MWF_HASH,&a)<0);
    assert(verified("dumps/emu/diagbuild/fwroot/nflasha15/export/lib/libMWF.so",MWF_HASH,&b)>=0);
    int defs=verified("dumps/emu/diagbuild/fwroot/nflasha15/export/lib/libSysDef.so",SYS_HASH,&c);
    assert(defs>=0);
    b.st_dev=c.st_dev=makedev(0xfc,0x0f);
    b.st_ino=49397;
    c.st_ino=49404;
    FILE *maps=fopen("dumps/s1/maps_158.txt","r");
    assert(maps && check_maps(maps,&b,&c,0x20000)==0x04632000);
    rewind(maps);
    assert(!check_maps(maps,&b,&c,0x00558ffc));
    rewind(maps);
    b.st_ino++;
    assert(!check_maps(maps,&b,&c,0x20000));
    uint32_t mask[WORDS],sample[WORDS],copy[WORDS],ptr=4;
    assert(pread(defs,mask,sizeof mask,MASK_OFFSET)==sizeof mask);
    assert(mask[81]==0xa0000000u);
    FILE *fixture=tmpfile();
    assert(fixture);
    int fd=fileno(fixture);
    assert(pwrite(fd,&ptr,4,0)==4);
    assert(!stable(fd,0,ptr,copy));
    while (fread(sample,1,sizeof sample,stdin)==sizeof sample) {
        assert(pwrite(fd,sample,sizeof sample,4)==sizeof sample);
        assert(stable(fd,0,ptr,copy));
        assert(!memcmp(sample,copy,sizeof sample));
        assert(!stable(fd,0,0,sample));
        report(copy,mask,0,0);
    }
}
"""
source = Path("src/a7r3-native-ui")
samples = []
for run, count, expected in [(168, 9, [2623]), (203, 29, []), (204, 30, [])]:
    log = Path.home() / f"emu/run-fx{run}/run.out"
    rows = [line.split()[1:] for line in log.read_bytes().splitlines()
            if line.startswith(b"INHTBL ")]
    assert len(rows) == count
    for row in rows:
        samples.append((struct.pack("<192I", *(int(x, 16) for x in row)), expected))
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder) / "test"
    subprocess.run(["gcc", "-O2", "-I", source/"scene-inspector", "-I", source/"menu-ui",
                    "-x", "c", "-", "-o", exe], input=HARNESS.encode(), check=True)
    payload = b"".join(row for row, _ in samples)
    payload += bytes(768) + struct.pack("<192I", *([0]*81+[0xe0000000]+[0]*110))
    result = subprocess.run([exe], input=payload, stdout=subprocess.PIPE, check=True)
    data = [json.loads(line) for line in result.stdout.splitlines()]
    assert len(data) == len(samples)+2
    for item, (_, expected) in zip(data, samples):
        assert item["blocking_factors_0x346"] == expected, (item,expected)
        assert item["inhibited_0x346"] == bool(expected)
        assert item["c06a_inferred"] == ("0x2287" if expected else "0x2286")
    assert not data[-2]["ok"]
    assert data[-1]["c06a_inferred"] is None
    assert data[-1]["blocking_factors_0x346"] == [2621,2623]
    print("PASS: hashes, maps, short reads, pointer changes, 68 snapshots and two synthetic cases")
    print(data[0], data[-3])


