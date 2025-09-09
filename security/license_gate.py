# security/license_gate.py
from __future__ import annotations

import tkinter as tk
from typing import Optional

from security.license import load_license_from_disk, validate_license_text
from security.license_dialog import LicenseDialogTk
from security.keyset_install import ensure_keyset_installed

APP_VERSION = "2.8"  # app.py와 동일하게

def _try_auto_validate(current_version: str) -> bool:
    lic_text = load_license_from_disk()
    if not lic_text:
        return False
    ok, _msg, _payload = validate_license_text(lic_text, current_version, password=None)
    return ok

def ensure_activated(current_version: Optional[str] = None, master: Optional[tk.Misc] = None) -> bool:
    version = current_version or APP_VERSION

    try:
        ensure_keyset_installed()
    except Exception:
        pass  # 키셋 없어도 진행

    # 1) 자동 검증
    if _try_auto_validate(version):
        return True

    # 2) 수동 다이얼로그 (모달)
    owns_root = False
    root: Optional[tk.Tk] = None
    try:
        if master is None:
            root = tk.Tk()
            root.withdraw()
            master = root
            owns_root = True

        dlg = LicenseDialogTk(master=master, app_version=version)
        if not dlg.show_modal():
            return False  # 사용자가 취소/닫기

        # 3) 최종 재검증
        ok, _msg, _payload = validate_license_text(dlg.last_license_text or "", version, dlg.last_pin_text or "")
        return bool(ok)
    finally:
        if owns_root and root is not None:
            try:
                root.destroy()
            except Exception:
                pass
