#!/usr/bin/env bash
# Ceres setup: checks the tools, builds the session image, sets up tokens and the runs folder, and installs
# the control room as a background service (macOS launchd: starts at boot with no login,
# restarts if it stops; installing it asks for your Mac password).
# Safe to run again: it skips what is done and never overwrites a token that is set.
#
#   ./setup.sh [--runs DIR] [--learning OWNER/NAME] [--port N] [--rebuild] [--no-service]
#     --learning: a private GitHub repo that keeps the agents' library/ and records/ (pushed after every run;
#                 on a fresh machine it is pulled first, so the agents keep what they learned)
#   ./setup.sh --uninstall        # remove the control-room service (runs and tokens stay)
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
DATA="${CERES_DATA:-$(dirname "$REPO")/data}"   # runs and tokens, outside the repo: beside it unless CERES_DATA says
RUNS="${CERES_RUNS:-$DATA/runs}"
PORT=8765
REBUILD=0 SERVICE=1 UNINSTALL=0 LEARNING=""
LABEL="com.ceres.control-room"
PLIST="/Library/LaunchDaemons/$LABEL.plist"
OLD_AGENT="$HOME/Library/LaunchAgents/$LABEL.plist"   # the login-only service it replaced
CONF="$DATA/config"

while [ $# -gt 0 ]; do
  case "$1" in
    --runs) RUNS="$2"; shift ;;
    --port) PORT="$2"; shift ;;
    --learning) LEARNING="$2"; shift ;;
    --rebuild) REBUILD=1 ;;
    --no-service) SERVICE=0 ;;
    --uninstall) UNINSTALL=1 ;;
    -h|--help) sed -n 2,10p "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
RUNS="$(mkdir -p "$RUNS" && cd "$RUNS" && pwd)"

ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
note() { printf '  \033[33m•\033[0m %s\n' "$*"; }
fail() { printf '  \033[31m✗\033[0m %s\n' "$*" >&2; exit 1; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }
mac()  { [ "$(uname -s)" = Darwin ]; }

if [ "$UNINSTALL" = 1 ]; then
  step "Removing the control-room service"
  if mac && { [ -f "$PLIST" ] || [ -f "$OLD_AGENT" ]; }; then
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$OLD_AGENT"
    if [ -f "$PLIST" ]; then
      sudo -v || fail "removing $PLIST needs your Mac password"
      sudo launchctl bootout "system/$LABEL" 2>/dev/null || true
      sudo rm -f "$PLIST"
    fi
    ok "removed $LABEL (runs, tokens and running launchers are untouched)"
  else
    note "no service installed"
  fi
  exit 0
fi

step "1. Tools"
command -v git >/dev/null || fail "git is missing (xcode-select --install)"
ok "git $(git --version | awk '{print $3}')"
command -v uv >/dev/null || fail "uv is missing: curl -LsSf https://astral.sh/uv/install.sh | sh"
ok "uv $(uv --version | awk '{print $2}')"
command -v docker >/dev/null || fail "docker is missing: install Docker Desktop (or colima) and start it"
docker info >/dev/null 2>&1 || fail "docker is installed but not running: start Docker Desktop and run this again"
ok "docker $(docker version --format '{{.Server.Version}}' 2>/dev/null)"
command -v node >/dev/null && ok "node $(node --version) (only needed to change the web app)" || note "node not found: fine, the web app is prebuilt (control-room/ui/dist)"

step "2. Session image"
if [ "$REBUILD" = 1 ] || ! docker image inspect ceres-session >/dev/null 2>&1; then
  docker build -q -t ceres-session "$REPO/runtime" >/dev/null && ok "built ceres-session"
else
  ok "ceres-session exists (--rebuild to rebuild)"
fi
note "the proxy image (ceres-proxy) builds itself on a run's first start"

step "3. Tokens ($CONF, readable only by you)"
mkdir -p "$CONF" && chmod 700 "$CONF"
ask_token() {   # name file pattern hint
  local name="$1" file="$CONF/$2" pat="$3" hint="$4" v
  if [ -s "$file" ]; then chmod 600 "$file"; ok "$name token is set (left as is)"; return; fi
  if [ ! -t 0 ]; then note "$name token not set: add it on the control room's Settings page"; return; fi
  while true; do
    printf '  %s token (%s), or Enter to skip: ' "$name" "$hint"
    IFS= read -rs v; echo
    v="$(printf '%s' "$v" | tr -d '[:space:]')"
    [ -z "$v" ] && { note "$name token skipped: add it later on the Settings page"; return; }
    if printf '%s' "$v" | grep -Eq "^($pat)$"; then
      ( umask 077; printf '%s\n' "$v" > "$file.tmp" ) && mv "$file.tmp" "$file" && chmod 600 "$file"
      ok "$name token saved"; return
    fi
    note "that doesn't look like a $name token ($hint); try again"
  done
}
ask_token Claude claude-token 'sk-ant-[A-Za-z0-9_-]{20,300}' 'from `claude setup-token`, starts with sk-ant-'
ask_token GitHub github-token 'gh[pousr]_[A-Za-z0-9]{20,255}|github_pat_[A-Za-z0-9_]{20,255}' 'only to push accepted code; ghp_… or github_pat_…'

step "4. Runs folder"
ok "$RUNS"
# the agents' learning: library/ (roles, practice) and records/, kept in learning.git; restored first on a fresh
# machine (--learning), created from the seeds otherwise; never overwrites what the agents have learned
had=0; [ -f "$RUNS/library/process/practice.md" ] && had=1
out="$(uv run --quiet "$REPO/runtime/launcher.py" home "$RUNS" ${LEARNING:+--learning "$LEARNING"})" || fail "could not set up $RUNS/library and records"
if [ "$had" = 1 ]; then ok "library/ and records/ kept (the agents' practice and history are left as they are)"
elif printf '%s' "$out" | grep -q restored; then ok "library/ and records/ restored from github.com/$LEARNING"
else ok "library/ and records/ created (seed roles and the starting practice; the agents improve it from here)"; fi
printf '%s\n' "$out" | grep '^learning:' | grep -v ': ready$' | while IFS= read -r l; do note "$l"; done
printf '%s' "$out" | grep -q "no GitHub repo set" && note "learning is saved on this Mac only; ./setup.sh --learning OWNER/NAME backs it up to a private GitHub repo"

step "5. Control room"
BINDS=()
if mac; then
  for i in en0 en1; do ip="$(ipconfig getifaddr "$i" 2>/dev/null || true)"; [ -n "$ip" ] && { BINDS+=("$ip"); break; }; done
else
  ip="$(hostname -I 2>/dev/null | awk '{print $1}')"; [ -n "$ip" ] && BINDS+=("$ip")
fi
TS=""
for t in tailscale /Applications/Tailscale.app/Contents/MacOS/Tailscale; do
  command -v "$t" >/dev/null 2>&1 && TS="$("$t" ip -4 2>/dev/null | head -1 || true)" && [ -n "$TS" ] && break
done
[ -n "$TS" ] && BINDS+=("$TS")
[ ${#BINDS[@]} -gt 0 ] || { BINDS=(127.0.0.1); note "no LAN or Tailscale address found: binding 127.0.0.1 only"; }
ARGS=("$(command -v uv)" run --quiet "$REPO/control-room/dashboard.py" "$RUNS")
for b in "${BINDS[@]}"; do ARGS+=(--bind "$b"); done
ARGS+=(--port "$PORT")

if [ "$SERVICE" = 0 ] || ! mac; then
  mac || note "not macOS: no service installed; start it yourself (e.g. in tmux or a systemd unit):"
  printf '    %q' "${ARGS[@]}"; echo
else
  # a control room started by hand on this runs folder would hold the port
  pkill -f "/dashboard.py $RUNS" 2>/dev/null && note "stopped a control room started by hand" || true
  STAGED="$CONF/$LABEL.plist"
  {
    echo '<?xml version="1.0" encoding="UTF-8"?>'
    echo '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
    echo '<plist version="1.0"><dict>'
    echo "  <key>Label</key><string>$LABEL</string>"
    echo "  <key>UserName</key><string>$(id -un)</string>"   # a system service, but never run as root
    echo '  <key>ProgramArguments</key><array>'
    for a in "${ARGS[@]}"; do printf '    <string>%s</string>\n' "$(printf '%s' "$a" | sed 's/&/\&amp;/g; s/</\&lt;/g')"; done
    echo '  </array>'
    echo "  <key>WorkingDirectory</key><string>$REPO</string>"
    echo "  <key>EnvironmentVariables</key><dict><key>HOME</key><string>$HOME</string><key>CERES_DATA</key><string>$DATA</string><key>PATH</key><string>$PATH</string></dict>"
    echo '  <key>RunAtLoad</key><true/>'
    echo '  <key>KeepAlive</key><true/>'
    echo '  <key>ThrottleInterval</key><integer>10</integer>'
    # No AbandonProcessGroup: a restart must stop the whole group (uv and its python child), or the old server keeps
    # the port. Launchers the control room starts run in their own session (start_new_session), so they survive it.
    echo "  <key>StandardOutPath</key><string>$RUNS/dashboard.log</string>"
    echo "  <key>StandardErrorPath</key><string>$RUNS/dashboard.log</string>"
    echo '</dict></plist>'
  } > "$STAGED"
  plutil -lint "$STAGED" >/dev/null || fail "bad plist: $STAGED"
  sudo -v || fail "installing the service needs your Mac password: run this in a terminal"
  launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
  rm -f "$OLD_AGENT"
  sudo launchctl bootout "system/$LABEL" 2>/dev/null || true
  sudo install -o root -g wheel -m 644 "$STAGED" "$PLIST"
  sudo launchctl bootstrap system "$PLIST"
  ok "service $LABEL installed: starts at boot, restarts if it stops (log: $RUNS/dashboard.log)"
  for i in $(seq 1 20); do curl -fs -o /dev/null "http://${BINDS[0]}:$PORT/" && break; sleep 1; done
  curl -fs -o /dev/null "http://${BINDS[0]}:$PORT/" && ok "control room is up" || note "not answering yet: see $RUNS/dashboard.log"
fi

step "Open"
for b in "${BINDS[@]}"; do echo "  http://$b:$PORT/"; done
note "if your LAN or Tailscale address changes, run this again"
