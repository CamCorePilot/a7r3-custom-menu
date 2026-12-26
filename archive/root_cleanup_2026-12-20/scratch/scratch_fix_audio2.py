P = r'scratch_audio_state.py'
d = open(P, encoding='utf-8').read().split('\n')
out = [ln for ln in d if 'deferred' not in ln]
open(P, 'w', encoding='utf-8').write('\n'.join(out))
print('dropped deferred line')
