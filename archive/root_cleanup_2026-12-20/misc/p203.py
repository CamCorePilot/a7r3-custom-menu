d=open(r'C:/Codex document/a7r3_fw_v310/dumps/emu/diagbuild/fwroot/nflasha15/export/lib/libObj.so','rb').read()
print('at 0xa26306:', d[0xa26306:0xa2630a].hex())
print('at 0xa26328:', d[0xa26328:0xa2632c].hex())
print('at 0xbf3ab4:', d[0xbf3ab4:0xbf3ab8].hex())
