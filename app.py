# app.py
# -*- coding: utf-8 -*-
from __future__ import annotations

import sys

APP_VERSION = "2.8"  # 'v' 없이 security와 통일

def _license_gate_or_exit() -> bool:
    try:
        from security.license_gate import ensure_activated
    except Exception as e:
        print("[license] import 실패:", e)
        return False
    try:
        return bool(ensure_activated(current_version=APP_VERSION))
    except Exception as e:
        print("[license] 게이트 오류:", e)
        return False

if __name__ == "__main__":
    print("[boot] license gate 시작")
    if not _license_gate_or_exit():
        sys.exit(0)

    try:
        import ttkbootstrap as tb
        from controller import AppController
        from ui.main_window import MainWindow
    except Exception as e:
        print("모듈 import 오류:", e)
        raise

    # ⚠️ 여기서 Style()을 호출하면 내부적으로 root가 필요함.
    #    따라서 MainWindow(=Tk 생성) 이후에 테마를 입히거나,
    #    MainWindow 내부에서 Style("flatly")를 호출하세요.
    try:
        app = MainWindow(AppController())
        # 메인 루트가 생긴 뒤에 테마 적용
        try:
            tb.Style("flatly")
        except Exception:
            pass
        app.mainloop()
    except Exception as e:
        print("앱 실행 중 오류:", e)
        raise
