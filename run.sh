#!/usr/bin/env bash
# Start Ceres: starts Docker (OrbStack) if it is off, checks the control room, prints its addresses.
# Works over SSH; safe to run any time. First-time setup is ./setup.sh.
set -euo pipefail
PLIST=/Library/LaunchDaemons/com.ceres.control-room.plist

if ! docker info >/dev/null 2>&1; then
  command -v orbctl >/dev/null || { echo "✗ Docker is off: start it and run this again" >&2; exit 1; }
  echo "Starting OrbStack…"
  orbctl start
  for _ in $(seq 30); do docker info >/dev/null 2>&1 && break; sleep 1; done
  docker info >/dev/null 2>&1 || { echo "✗ Docker did not start (see: orbctl status)" >&2; exit 1; }
fi
echo "✓ Docker is running"

[ -f "$PLIST" ] || { echo "✗ The control room is not installed: run ./setup.sh" >&2; exit 1; }
# the addresses the service was installed with: --bind IP … --port N
args="$(plutil -extract ProgramArguments json -o - "$PLIST" | tr -d '[]"' | tr ',' '\n' | sed 's#\\/#/#g')"
port="$(printf '%s\n' "$args" | grep -A1 '^--port$' | tail -1)"
binds="$(printf '%s\n' "$args" | grep -A1 '^--bind$' | grep -v '^--')"
first="$(printf '%s\n' "$binds" | head -1)"

for _ in $(seq 20); do curl -fs -m 3 -o /dev/null "http://$first:$port/" && up=1 && break; sleep 1; done
if [ -z "${up:-}" ]; then
  echo "✗ The control room is not answering. Restart it: sudo launchctl kickstart -k system/com.ceres.control-room" >&2
  exit 1
fi
echo "✓ The control room is running"
for b in $binds; do echo "  http://$b:$port/"; done
