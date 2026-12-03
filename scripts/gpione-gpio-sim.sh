#!/usr/bin/env bash
set -euo pipefail
modprobe gpio-sim
mountpoint -q /sys/kernel/config || mount -t configfs configfs /sys/kernel/config
root=$(mktemp -d /sys/kernel/config/gpio-sim/gpione-XXXXXX 2>/dev/null || true)
# configfs does not necessarily support mktemp's chmod; use a unique group directly.
if [[ -z "$root" ]]; then
  root="/sys/kernel/config/gpio-sim/gpione-$$"
  mkdir "$root"
fi
bank="$root/gpio-bank0"
cleanup() {
  if [[ -e "$root/live" ]]; then echo 0 > "$root/live" || true; fi
  rmdir "$bank" "$root" 2>/dev/null || true
}
trap cleanup EXIT
mkdir "$bank"
echo 32 > "$bank/num_lines"
echo 1 > "$root/live"
chip=$(cat "$bank/chip_name")
dev=$(cat "$root/dev_name")
test -c "/dev/$chip"
export GPIONE_SIM_CHIP="${chip#gpiochip}"
export GPIONE_SIM_SYSFS="/sys/devices/platform/$dev/$chip"
test -e "$GPIONE_SIM_SYSFS/sim_gpio17/pull"
"${1:-python3}" -m unittest discover -s tests -p test_gpione_kernel.py -v
