# todo-app（Mac での使い方）

このブランチ（`mac-support`）は Windows 用に作られた todo-app を macOS で動かすための変更です。

## よく使う操作

| やりたいこと | コマンド |
| --- | --- |
| サーバー・ランチャーの状態を見る | `npm run service-status` / `./launcher_service_mac.sh status` |
| カンバンボードを開く | `open dist/todo_app.app` |
| ランチャーを表示/非表示 | ⌘+Shift+Space |
| `server.js` を変更した | `npm run restart-service` |
| Python のコードを変更した | `./build_app_mac.sh` → `./launcher_service_mac.sh restart` |
| 自動起動をやめる | `npm run uninstall-service` / `./launcher_service_mac.sh uninstall` |
| ログを見る | `~/Library/Logs/todo-app/` |
| DB をバックアップ | `./db_backup.sh` |

ログイン時には **サーバー** と **ランチャー** が自動で起動する（設定済み）。

## 構成

| ファイル | 役割 |
| --- | --- |
| `server.js` | API / 通知サーバー（Node.js）。launchd で常駐させる |
| `todo_app.py` | カンバンボード |
| `lancher-app.py` | ランチャー（⌘+Shift+Space でタスク入力画面を表示） |
| `reminder_app.py` | リマインダー通知（メニューバーに常駐） |
| `platform_compat.py` | Windows / Mac の違いを吸収する処理 |
| `server_service_mac.sh` | サーバーの自動起動（launchd）の登録・解除 |
| `launcher_service_mac.sh` | ランチャーの自動起動（launchd）の登録・解除 |
| `start-server.sh` | サーバーを起動する（launchd からも呼ばれる） |
| `build_app_mac.sh` | `.app` をビルドする |
| `db_backup.sh` | DB をリモートにバックアップする |

## 設定ファイル

ルートの `config.json`（ソースから実行するとき）と `dist/config.json`（サーバー・ビルドしたアプリ）は同じ内容にしておく。

```json
{
    "port": 3001,
    "database_path": "/Users/ryo/develop/todo-app/dist/todo.db"
}
```

- `database_path` に Windows 形式のパス（`C:\...`）が入っている場合は、警告を出して `./todo.db` を使う。
- アプリ・サーバー・DB はすべて `port` と `database_path` が一致している必要がある。

## 初回セットアップ

```bash
cd ~/develop/todo-app

# Python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Node.js
npm install

# DB を新しく作るときだけ（テーブルとステータス TODO/DOING/WAITING/DONE を作成）
python create_db.py
```

> `requirements.txt` の固定バージョンは古いため、新しい Python（3.13 以降など）ではインストールに失敗することがある。その場合はバージョン指定を外して入れる。

## サーバーの常駐（launchd）

ログイン時に自動起動し、落ちても自動で再起動する。

```bash
npm run install-service     # 登録して起動（登録済みなら入れ替え）
npm run uninstall-service   # 停止して登録解除
npm run restart-service     # server.js を変更したあとに再起動
npm run service-status      # 状態を表示
```

- 中身は `./server_service_mac.sh {install|uninstall|restart|status}`。
- 登録先: `~/Library/LaunchAgents/com.ryo.todo.server.plist`
- ログ: `~/Library/Logs/todo-app/server.log`, `server-error.log`
- 手動で一時的に起動するだけなら `./start-server.sh`（または `npm start`）。

## アプリの起動（ソースから）

```bash
source .venv/bin/activate
python todo_app.py        # カンバンボード
python lancher-app.py     # ランチャー
python reminder_app.py    # リマインダー
```

## アプリのビルド（.app）

```bash
./build_app_mac.sh
```

- `dist/` に `todo_app.app`, `lancher-app.app`, `reminder_app.app` ができる。
- `.app` は自分が置かれたフォルダ（`dist/`）の `config.json`, `icon/`, `image/`, `pkl_files/` を参照するので、`.app` だけを別の場所に移さないこと。
- `dist/config.json` が無ければ自動で作成する（既存のものは上書きしない）。

## ランチャーの自動起動（launchd）

ログイン時に `dist/lancher-app.app` を起動する。異常終了したときは自動で再起動する（30 秒間隔）。

```bash
./build_app_mac.sh                     # 先に dist/lancher-app.app を作っておく
./launcher_service_mac.sh install      # 登録して起動（登録済みなら入れ替え）
./launcher_service_mac.sh uninstall    # 停止して登録解除
./launcher_service_mac.sh restart      # ビルドし直したあとに再起動
./launcher_service_mac.sh status       # 状態を表示
```

- 登録先: `~/Library/LaunchAgents/com.ryo.todo.launcher.plist`
- ログ: `~/Library/Logs/todo-app/launcher.log`, `launcher-error.log`
- 二重起動はしない（すでに起動していれば、後から起動したほうはすぐ終了する）。

## Windows との違い

| 項目 | Windows | Mac |
| --- | --- | --- |
| ランチャーのホットキー | Ctrl+Space | ⌘+Shift+Space（Ctrl+Space は入力切替と衝突するため） |
| Ctrl を使うショートカット | Ctrl | ⌘ |
| Delete キーでの削除 | Delete | delete（Backspace）でも可 |
| 詳細欄のリンクを開く | Ctrl+クリック、ダブルクリック | ⌘+クリック、ダブルクリック。`/...`, `~/...`, `file://...` も開ける |
| サーバー常駐 | winser | launchd |
| DB バックアップ | `db_backup.ps1` | `db_backup.sh` |

## 注意

- 社内向けのリンク（`\\ssfs-2md01\...`、`W:`〜`Z:` ドライブ、`C:\Users\S145053\...`、`onenote:`）は Mac では開けない。
