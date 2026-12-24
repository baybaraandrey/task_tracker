#!/bin/sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
CONTROL="$APP_DIR/deploy/hibbelerctl"

mkdir -p "$APP_DIR/instance/uploads/exercises" "$APP_DIR/runtime/logs"
chmod +x "$CONTROL" "$0"

if [ ! -x "$APP_DIR/.venv/bin/python" ]; then
    python3 -m venv "$APP_DIR/.venv"
fi

"$APP_DIR/.venv/bin/python" -m pip install --disable-pip-version-check -r "$APP_DIR/requirements.txt"
"$CONTROL" stop
cd "$APP_DIR"
"$APP_DIR/.venv/bin/flask" --app run.py db upgrade

CRON_MARKER="# hibbeler-exercise-tracker"
CRON_COMMAND="@reboot sleep 15 && $CONTROL start"
CRON_FILE=$(mktemp)
crontab -l 2>/dev/null | grep -Fv "$CRON_MARKER" | grep -Fv "$CONTROL start" > "$CRON_FILE" || true
printf '%s\n%s\n' "$CRON_MARKER" "$CRON_COMMAND" >> "$CRON_FILE"
crontab "$CRON_FILE"
rm -f "$CRON_FILE"

"$CONTROL" start
