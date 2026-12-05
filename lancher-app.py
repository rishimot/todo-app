import sys
import ctypes
from PyQt6.QtCore import Qt, QLockFile, QDir
from PyQt6.QtGui import QIcon, QShortcut, QKeySequence
from PyQt6.QtWidgets import QApplication
from todo_app import TodoDialog
from todo_app import TodoBoard
from platform_compat import IS_WINDOWS, IS_MAC, activate_application, use_light_appearance

HOTKEY_ID = 1  

class LancherTaskDialog(TodoDialog):
    def __init__(self):
        super().__init__(kanban_board=TodoBoard())
    
    def init_ui(self):
        super().init_ui()
        self.setWindowIcon(QIcon("icon/space_rocket.ico"))  

    def toggle_window(self):
        if self.isHidden():
            self.start_new_editing()
            self.show()
            activate_application()
            self.activateWindow()
            self.raise_()
            self.task_name.setFocus()
        else:
            self.hide()

    def setup_shortcuts(self):
        super().setup_shortcuts()
        self.to_database_shortcut.activated.disconnect()
        self.to_database_shortcut.activated.connect(self.post_task)

    def post_task(self): 
        super().post_task()
        self.clear_input()
        self.start_new_editing()
    
    def handle_accept(self):
        self.add_label()
        self.post_task()
        self.hide()

    def handle_reject(self):
        is_continue = self.is_continue_editing()
        if is_continue:
            return
        self.hide()
        self.clear_input()

    def closeEvent(self, event):
        is_continue = self.is_continue_editing()
        if is_continue:
            return event.ignore() 
        self.hide()
        self.clear_input()

    def clear_input(self):
        self.task_id = None
        self.task_name.clear()
        self.task_goal.clear()
        self.task_detail.clear()
        self.task_deadline_date.setText(None)
        self.task_type.setCurrentText("-")
        self.status_combo.setCurrentText("TODO") 
        self.waiting_input.clear()
        self.label_input.clear()
        self.newlabels_id = []
        while self.label_display_layout.count():
            item = self.label_display_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.reminder.setChecked(False)
        self.remind_timer.clear()
        self.remind_input.clear()
        self.subtask_table.clearContents()
        self.parent_task.setText("")
        self.parent_task.setProperty("parent_task_id", None)
        self.parent_task.setProperty("subtask_id", None)

def run_windows_hotkey_loop(lancher_app):
    """Windows: Ctrl+Space をグローバルホットキーとして登録する"""
    from ctypes import wintypes
    import win32con

    class MSG(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND),
                    ("message", wintypes.UINT),
                    ("wParam", wintypes.WPARAM),
                    ("lParam", wintypes.LPARAM),
                    ("time", wintypes.DWORD),
                    ("pt", wintypes.POINT)]

    MOD_CTRL = win32con.MOD_CONTROL
    VK_SPACE = win32con.VK_SPACE

    if not ctypes.windll.user32.RegisterHotKey(None, HOTKEY_ID, MOD_CTRL, VK_SPACE):
        print("ホットキーの登録に失敗しました")
        sys.exit(-1)

    try:
        msg = MSG()
        while True:
            if ctypes.windll.user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, win32con.PM_REMOVE):
                if msg.message == win32con.WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    lancher_app.toggle_window()
                ctypes.windll.user32.TranslateMessage(ctypes.byref(msg))
                ctypes.windll.user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        ctypes.windll.user32.UnregisterHotKey(None, HOTKEY_ID)


class MacGlobalHotKey:
    """macOS: Carbon の RegisterEventHotKey でグローバルホットキーを登録する。
    アクセシビリティ権限は不要で、コールバックは Qt のイベントループ (メインスレッド) で呼ばれる。"""

    # Carbon の修飾キー
    CMD_KEY = 1 << 8
    SHIFT_KEY = 1 << 9
    OPTION_KEY = 1 << 11
    CONTROL_KEY = 1 << 12
    # 仮想キーコード
    KVK_SPACE = 0x31

    class EventTypeSpec(ctypes.Structure):
        _fields_ = [("eventClass", ctypes.c_uint32), ("eventKind", ctypes.c_uint32)]

    class EventHotKeyID(ctypes.Structure):
        _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]

    @staticmethod
    def _fourcc(code):
        return int.from_bytes(code.encode("ascii"), "big")

    def __init__(self, modifiers, keycode, callback):
        carbon = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Carbon.framework/Carbon")
        self._carbon = carbon
        handler_type = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)

        def _handler(next_handler, event, user_data):
            try:
                callback()
            except Exception as error:
                print(f"ホットキー処理でエラー: {error}")
            return 0

        # GC で解放されないよう参照を保持する
        self._handler = handler_type(_handler)

        carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
        carbon.InstallEventHandler.argtypes = [
            ctypes.c_void_p, handler_type, ctypes.c_uint32,
            ctypes.POINTER(self.EventTypeSpec), ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
        ]
        carbon.InstallEventHandler.restype = ctypes.c_int32
        carbon.RegisterEventHotKey.argtypes = [
            ctypes.c_uint32, ctypes.c_uint32, self.EventHotKeyID,
            ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p),
        ]
        carbon.RegisterEventHotKey.restype = ctypes.c_int32
        carbon.UnregisterEventHotKey.argtypes = [ctypes.c_void_p]

        target = carbon.GetApplicationEventTarget()
        event_type = self.EventTypeSpec(self._fourcc("keyb"), 5)  # kEventClassKeyboard, kEventHotKeyPressed
        self._handler_ref = ctypes.c_void_p()
        status = carbon.InstallEventHandler(target, self._handler, 1, ctypes.byref(event_type), None, ctypes.byref(self._handler_ref))
        if status != 0:
            raise RuntimeError(f"InstallEventHandler failed: {status}")

        self._hotkey_ref = ctypes.c_void_p()
        hotkey_id = self.EventHotKeyID(self._fourcc("todo"), HOTKEY_ID)
        status = carbon.RegisterEventHotKey(keycode, modifiers, hotkey_id, target, 0, ctypes.byref(self._hotkey_ref))
        if status != 0:
            raise RuntimeError(f"RegisterEventHotKey failed: {status}")

    def unregister(self):
        if self._hotkey_ref:
            self._carbon.UnregisterEventHotKey(self._hotkey_ref)
            self._hotkey_ref = ctypes.c_void_p()


def main():
    app = QApplication(sys.argv)
    use_light_appearance(app)

    if IS_MAC:
        # 二重起動を防ぐ (2つ動くとホットキーで2つのウィンドウが開いてしまう)
        lock = QLockFile(QDir.tempPath() + "/todo-lancher-app.lock")
        lock.setStaleLockTime(0)
        if not lock.tryLock(100):
            print("ランチャーは既に起動しています")
            sys.exit(0)

    lancher_app = LancherTaskDialog()

    if IS_WINDOWS:
        run_windows_hotkey_loop(lancher_app)
        sys.exit(app.exec())

    if IS_MAC:
        # Mac では Ctrl+Space が入力ソース切り替えと衝突するため Cmd+Shift+Space を使う
        app.setQuitOnLastWindowClosed(False)
        try:
            hotkey = MacGlobalHotKey(
                MacGlobalHotKey.CMD_KEY | MacGlobalHotKey.SHIFT_KEY,
                MacGlobalHotKey.KVK_SPACE,
                lancher_app.toggle_window,
            )
        except Exception as error:
            print(f"ホットキーの登録に失敗しました: {error}")
            sys.exit(-1)
        app.aboutToQuit.connect(hotkey.unregister)
        print("ランチャー起動: Cmd+Shift+Space で表示/非表示")
        sys.exit(app.exec())

    print("このOSではグローバルホットキーに対応していません")
    sys.exit(-1)

if __name__ == '__main__':
    main()
