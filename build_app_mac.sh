#!/bin/bash
# macOS 用ビルドスクリプト
#   dist/todo_app.app      : カンバンボード
#   dist/lancher-app.app   : ランチャー (Cmd+Shift+Space で表示)
#   dist/reminder_app.app  : リマインダー通知
# .app は自身が置かれたフォルダ (dist/) の config.json, icon/, image/ を参照する。
set -euo pipefail

cd "$(dirname "$0")"
source ./.venv/bin/activate

ICON="icns/icon.icns"

pyinstaller --windowed --noconfirm --icon="$ICON" todo_app.py
pyinstaller --windowed --noconfirm --icon="$ICON" lancher-app.py
pyinstaller --windowed --noconfirm --icon="$ICON" reminder_app.py

# 実行時に参照するリソースを dist/ にコピー
rsync -a icon image dist/
mkdir -p dist/pkl_files

# config.json が無ければ作成 (既存のものは上書きしない)
if [ ! -f dist/config.json ]; then
    cat > dist/config.json <<EOF
{
    "port": 3001,
    "database_path": "$(pwd)/dist/todo.db"
}
EOF
    echo "dist/config.json を作成しました"
fi

echo "ビルド完了: dist/"
