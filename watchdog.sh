#!/bin/zsh
# 12/04: kill the oMLX server if the Mac gets short on memory. level 4 = critical.
base=$(sysctl -n vm.swapusage | sed -E 's/.*used = ([0-9.]+)M.*/\1/')
n=0
while pgrep -f "omlx" >/dev/null; do
  lvl=$(sysctl -n kern.memorystatus_vm_pressure_level)
  used=$(sysctl -n vm.swapusage | sed -E 's/.*used = ([0-9.]+)M.*/\1/')
  disk=$(df -k / | tail -1 | awk '{print int($4/1048576)}')
  [[ $lvl -ge 2 ]] && n=$((n+1)) || n=0
  if [[ $lvl -ge 4 || $n -ge ${WARN_SECONDS:-180} || $(( used - base )) -gt 4000 || $disk -lt 4 ]]; then
    echo "$(date) STOP: level=$lvl warn_s=$n swap_growth=$(( used - base ))MB disk=${disk}GB"
    pkill -9 -f "omlx-server"; pkill -9 -f "omlx serve"; exit 1
  fi
  sleep 1
done
