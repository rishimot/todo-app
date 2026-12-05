#!/bin/bash
# todo サーバーを起動する (launchd からも呼ばれる)
cd "$(dirname "$0")"

# launchd はシェルの PATH を読まないため node の場所を補う
NODE="$(command -v node || true)"
for candidate in /usr/local/bin/node /opt/homebrew/bin/node; do
    [ -z "$NODE" ] && [ -x "$candidate" ] && NODE="$candidate"
done
if [ -z "$NODE" ]; then
    echo "node が見つかりません" >&2
    exit 1
fi

exec "$NODE" server.js --config_path=./dist/config.json
