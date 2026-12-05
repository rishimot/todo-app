#!/bin/bash
# server.js を macOS の launchd (LaunchAgent) でログイン時に自動起動・常駐させる
#   ./server_service_mac.sh install    登録して起動 (登録済みなら入れ替え)
#   ./server_service_mac.sh uninstall  停止して登録解除
#   ./server_service_mac.sh restart    再起動 (server.js を変更したとき)
#   ./server_service_mac.sh status     状態を表示
set -euo pipefail

LABEL="com.ryo.todo.server"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/Library/Logs/todo-app"
DOMAIN="gui/$(id -u)"

is_loaded() {
    launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1
}

install() {
    chmod +x "$APP_DIR/start-server.sh"
    mkdir -p "$LOG_DIR" "$(dirname "$PLIST")"
    cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$APP_DIR/start-server.sh</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$APP_DIR</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin</string>
  </dict>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
  <key>ThrottleInterval</key>
  <integer>10</integer>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/server.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/server-error.log</string>
</dict>
</plist>
EOF
    plutil -lint "$PLIST" >/dev/null
    if is_loaded; then
        launchctl bootout "$DOMAIN/$LABEL" || true
        sleep 1
    fi
    launchctl bootstrap "$DOMAIN" "$PLIST"
    echo "登録しました: $PLIST"
    echo "ログ: $LOG_DIR"
}

uninstall() {
    if is_loaded; then
        launchctl bootout "$DOMAIN/$LABEL"
    fi
    rm -f "$PLIST"
    echo "登録を解除しました"
}

restart() {
    launchctl kickstart -k "$DOMAIN/$LABEL"
    echo "再起動しました"
}

status() {
    if is_loaded; then
        launchctl print "$DOMAIN/$LABEL" | grep -E "^\s*(state|pid|last exit code) =" || true
    else
        echo "登録されていません"
    fi
}

case "${1:-}" in
    install) install ;;
    uninstall) uninstall ;;
    restart) restart ;;
    status) status ;;
    *) echo "usage: $0 {install|uninstall|restart|status}"; exit 1 ;;
esac
