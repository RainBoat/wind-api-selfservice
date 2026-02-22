#!/usr/bin/env bash
set -euo pipefail

LABEL="com.wind-api-service"
PLIST_SRC="$(cd "$(dirname "$0")/.." && pwd)/config/${LABEL}.plist"
PLIST_DST="$HOME/Library/LaunchAgents/${LABEL}.plist"
LOG_DIR="$HOME/Library/Logs/wind-api-service"
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

usage() {
    echo "Usage: $0 {install|uninstall|start|stop|restart|status|logs}"
    exit 1
}

cmd_install() {
    mkdir -p "$LOG_DIR"
    sed -e "s|__PROJECT_DIR__|${PROJECT_DIR}|g" \
        -e "s|__HOME__|${HOME}|g" \
        "$PLIST_SRC" > "$PLIST_DST"
    launchctl load "$PLIST_DST"
    echo "Installed and loaded $LABEL"
}

cmd_uninstall() {
    launchctl unload "$PLIST_DST" 2>/dev/null || true
    rm -f "$PLIST_DST"
    echo "Uninstalled $LABEL"
}

cmd_start()   { launchctl start "$LABEL"; echo "Started $LABEL"; }
cmd_stop()    { launchctl stop "$LABEL"; echo "Stopped $LABEL"; }
cmd_restart() { cmd_stop; sleep 1; cmd_start; }
cmd_status()  { launchctl list | grep "$LABEL" || echo "$LABEL not loaded"; }
cmd_logs()    { tail -f "$LOG_DIR/output.log" "$LOG_DIR/error.log"; }

case "${1:-}" in
    install)   cmd_install ;;
    uninstall) cmd_uninstall ;;
    start)     cmd_start ;;
    stop)      cmd_stop ;;
    restart)   cmd_restart ;;
    status)    cmd_status ;;
    logs)      cmd_logs ;;
    *)         usage ;;
esac
