for d in fx184 fx183 fx196 fx197; do
  echo "== $d =="
  grep -i -e 'NID_LENS' -e 'CamMgr' -e 'ActuatorType' -e 'lens_information' ~/emu/run-$d/run.out 2>/dev/null | head -5
done
