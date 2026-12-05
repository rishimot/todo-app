#!/bin/bash
# lancher-app.app を macOS の launchd (LaunchAgent) でログイン時に自動起動させる
#   ./launcher_service_mac.sh install    登録して起動 (登録済みなら入れ替え)
#   ./launcher_service_mac.sh uninstall  停止して登録解除
#   ./launcher_service_mac.sh restart    再起動 (ビルドし直したとき)
#   ./launcher_service_mac.sh status     状態を表示
# 事前に ./build_app_mac.sh で dist/lancher-app.app を作っておくこと。
set -euo pipefail

LABEL="com.ryo.todo.launcher"
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
APP_BIN="$APP_DIR/dist/lancher-app.app/Contents/MacOS/lancher-app"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG_DIR="$HOME/Library/Logs/todo-app"
DOMAIN="gui/$(id -u)"

is_loaded() {
    launchctl print "$DOMAIN/$LABEL" >/dev/null 2>&1
}

install() {
    if [ ! -x "$APP_BIN" ]; then
        echo "$APP_BIN がありません。先に ./build_app_mac.sh を実行してください" >&2
        exit 1
    fi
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
    <string>$APP_BIN</string>
  </array>
  <key>WorkingDirectory</key>
  <string>$APP_DIR/dist</string>
  <key>RunAtLoad</key>
  <true/>
  <!-- 異常終了したときだけ再起動する -->
  <key>KeepAlive</key>
  <dict>
    <key>SuccessfulExit</key>
    <false/>
  </dict>
  <key>ThrottleInterval</key>
  <integer>30</integer>
  <key>ProcessType</key>
  <string>Interactive</string>
  <key>StandardOutPath</key>
  <string>$LOG_DIR/launcher.log</string>
  <key>StandardErrorPath</key>
  <string>$LOG_DIR/launcher-error.log</string>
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
