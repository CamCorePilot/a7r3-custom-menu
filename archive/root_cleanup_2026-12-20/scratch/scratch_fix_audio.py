P = r'scratch_audio_state.py'
d = open(P, encoding='utf-8').read()
d = d.replace("print('deferred:', [u(A + 1004 + i * 4) for i in range(8)])",
              "print('deferred:', [u(A + 1004 + i * 4) for i in range(7)])")
open(P, 'w', encoding='utf-8').write(d)
print('fixed')
