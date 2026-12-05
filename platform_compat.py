"""OS ごとの差異を吸収するためのヘルパー (Windows / macOS / Linux)"""
import os
import re
import shutil
import subprocess
import sys

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


def get_base_dir():
    """config.json, icon/, image/, pkl_files/ を置く基準ディレクトリを返す。

    - ソースから実行: このファイルがあるディレクトリ
    - PyInstaller でビルドした実行ファイル: 実行ファイルがあるディレクトリ
      (macOS の .app の場合は .app が置かれているディレクトリ)
    """
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if IS_MAC:
            # dist/todo_app.app/Contents/MacOS/todo_app -> dist/
            parts = exe_dir.split(os.sep)
            for i in range(len(parts) - 1, -1, -1):
                if parts[i].endswith(".app"):
                    return os.sep.join(parts[:i]) or os.sep
        return exe_dir
    return os.path.dirname(os.path.abspath(__file__))


def chdir_to_base_dir():
    """相対パスで参照しているリソースが見つかるようにカレントディレクトリを移動する。
    (macOS の .app はカレントディレクトリが / で起動されるため)
    Windows では従来どおりの動作を保つため何もしない。"""
    if IS_WINDOWS:
        return
    os.chdir(get_base_dir())


_WINDOWS_ABS_PATH = re.compile(r"^([A-Za-z]:[\\/]|\\\\)")


def resolve_database_path(database_path, default="./todo.db"):
    """Windows 形式の絶対パスが Windows 以外で指定されていた場合はデフォルトに戻す。"""
    if not IS_WINDOWS and _WINDOWS_ABS_PATH.match(database_path or ""):
        print(f"[warning] Windows 用のパス '{database_path}' は使えないため '{default}' を使用します")
        return default
    return os.path.expanduser(database_path)


def open_with_default_app(target):
    """ファイル・フォルダ・URL を OS の既定アプリで開く (Windows の os.startfile 相当)。"""
    if IS_WINDOWS:
        os.startfile(target)
    elif IS_MAC:
        subprocess.Popen(["open", target])
    else:
        subprocess.Popen(["xdg-open", target])


def vscode_command():
    """VS Code を起動するコマンド (引数の前まで) を返す。"""
    if IS_WINDOWS:
        local_app_data = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
        code_exe = os.path.join(local_app_data, "Programs", "Microsoft VS Code", "Code.exe")
        return [code_exe]
    code = shutil.which("code")
    if code:
        return [code]
    if IS_MAC:
        app_cli = "/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code"
        if os.path.exists(app_cli):
            return [app_cli]
        return ["open", "-a", "Visual Studio Code", "--args"]
    return ["code"]


def activate_application():
    """macOS でアプリを最前面にする (バックグラウンドからウィンドウを出すときに必要)。"""
    if not IS_MAC:
        return
    try:
        import ctypes
        import ctypes.util
        objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
        ctypes.cdll.LoadLibrary("/System/Library/Frameworks/AppKit.framework/AppKit")
        objc.objc_getClass.restype = ctypes.c_void_p
        objc.sel_registerName.restype = ctypes.c_void_p
        objc.objc_msgSend.restype = ctypes.c_void_p
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        ns_app = objc.objc_msgSend(objc.objc_getClass(b"NSApplication"), objc.sel_registerName(b"sharedApplication"))
        objc.objc_msgSend.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]
        objc.objc_msgSend(ns_app, objc.sel_registerName(b"activateIgnoringOtherApps:"), True)
    except Exception as error:
        print(f"[warning] アプリのアクティブ化に失敗しました: {error}")


def is_delete_key(event):
    """Delete キーかどうか。Mac の「delete」キーは Backspace として届くため両方を対象にする。"""
    from PyQt6.QtCore import Qt
    if event.key() == Qt.Key.Key_Delete:
        return True
    return IS_MAC and event.key() == Qt.Key.Key_Backspace


def use_light_appearance(app):
    """macOS がダークモードでも、Windows と同じライト表示 (白背景・黒文字) にする。
    文字色が白背景を前提に決められているため。"""
    if not IS_MAC:
        return
    try:
        from PyQt6.QtCore import Qt
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except AttributeError:
        # Qt 6.8 より前は setColorScheme が無い
        pass
