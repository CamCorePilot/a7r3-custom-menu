grep -l -i -e 'uc_FocusActuatorType' -e 'record.8' ~/a7r3proj/*.md 2>/dev/null
echo ---
grep -i -n -e 'record.8' -e 'record 0x08' ~/a7r3proj/HANDOFF_QODER_NATIVE_FOCUS_R9_2026-12-17.md 2>/dev/null | head -20
