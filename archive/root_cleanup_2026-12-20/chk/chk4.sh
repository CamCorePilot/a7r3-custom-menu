ls ~/a7r3proj/*.md | head -40
echo '--- grep record 8 / 0x08 lens protocol docs:'
grep -ril -e 'record.8' -e '0x08.*lens' -e 'uc_FocusActuatorType' ~/a7r3proj --include='*.md' 2>/dev/null | head -20
