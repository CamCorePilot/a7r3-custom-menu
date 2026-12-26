import sys
sys.path.insert(0, r'tools')
import a7r_run as r

try:
    r.sh('sh! sync; reboot', timeout=8)
except Exception as e:  # noqa: BLE001
    print('reboot sent: %s' % type(e).__name__)
