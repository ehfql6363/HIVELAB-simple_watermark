# security/license_dialog.py
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional

from security.license import (
    validate_license_text,
    save_license_to_disk,
)
try:
    from security.fingerprint import compute_fingerprint
except Exception:
    def compute_fingerprint() -> str:
        return "(fingerprint unavailable)"


class LicenseDialogTk:
    """
    Tkinter 순정 라이선스 다이얼로그.
    - show_modal() -> True/False
    - OK 시 내부적으로 validate + save
    """
    def __init__(self, master: tk.Misc, app_version: str = ""):
        self.master = master
        self.app_version = app_version

        self._top: Optional[tk.Toplevel] = None
        self._var_pin = tk.StringVar()
        self._txt_license: Optional[tk.Text] = None

        self.last_license_text: str = ""
        self.last_pin_text: str = ""

        # ✅ 추가: 성공 여부 플래그
        self._result_ok: bool = False

        # 지문 복사용 캐시
        self._fp_value: str = ""

    # ---------- public ----------
    def show_modal(self) -> bool:
        self._build_ui()
        top = self._top
        assert top is not None

        try:
            parent = self.master.winfo_toplevel()
            if getattr(parent, "winfo_viewable", None) and parent.winfo_viewable():
                top.transient(parent)
        except Exception:
            pass

        self._center_on_parent(top)
        top.update_idletasks()
        top.deiconify()
        top.lift()
        try:
            top.attributes("-topmost", True)
            top.after(100, lambda: top.attributes("-topmost", False))
        except Exception:
            pass
        try:
            top.focus_force()
        except Exception:
            pass

        def on_close():
            self._result_ok = False
            try: top.grab_release()
            except Exception: pass
            top.destroy()

        top.protocol("WM_DELETE_WINDOW", on_close)
        try: top.grab_set()
        except Exception: pass

        try: self._txt_license.focus_set()
        except Exception: pass

        def _force_visible_fallback():
            if not top.winfo_viewable():
                try: top.transient("")
                except Exception: pass
                self._center_on_parent(top)
                top.update_idletasks()
                top.deiconify()
                top.lift()

        top.after(120, _force_visible_fallback)

        top.wait_window()
        return bool(self._result_ok)

    # ---------- ui ----------
    def _build_ui(self):
        if self._top and self._top.winfo_exists():
            try: self._top.destroy()
            except Exception: pass

        self._top = tk.Toplevel(self.master)
        self._top.withdraw()
        self._top.title("라이선스 활성화")
        self._top.resizable(True, True)

        frm = ttk.Frame(self._top, padding=12)
        frm.pack(fill="both", expand=True)

        hdr = ttk.Frame(frm)
        hdr.pack(fill="x", pady=(0, 8))
        ttk.Label(hdr, text=f"앱 라이선스 인증 (v{self.app_version})", font=("", 12, "bold")).pack(side="left")

        # 지문
        fp = compute_fingerprint()
        self._fp_value = fp
        fp_frame = ttk.LabelFrame(frm, text="PC 지문", padding=(8, 6))
        fp_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(fp_frame, text=fp, foreground="#555").pack(side="left")
        ttk.Button(fp_frame, text="복사", command=self._copy_fingerprint).pack(side="left", padx=(8, 0))

        # 라이선스 텍스트
        lic_frame = ttk.LabelFrame(frm, text="라이선스 텍스트 붙여넣기", padding=(8, 6))
        lic_frame.pack(fill="both", expand=True, pady=(0, 8))
        self._txt_license = tk.Text(lic_frame, height=10, wrap="word")
        self._txt_license.pack(fill="both", expand=True)
        btns1 = ttk.Frame(lic_frame); btns1.pack(fill="x", pady=(6, 0))
        ttk.Button(btns1, text="클립보드에서 붙여넣기", command=self._paste_clip).pack(side="left")

        # PIN
        pinf = ttk.Frame(frm); pinf.pack(fill="x", pady=(0, 8))
        ttk.Label(pinf, text="PIN (있을 때만):").pack(side="left")
        ttk.Entry(pinf, textvariable=self._var_pin, show="•", width=24).pack(side="left", padx=(6, 0))

        # 하단 버튼
        bar = ttk.Frame(frm); bar.pack(fill="x")
        ttk.Frame(bar).pack(side="left", fill="x", expand=True)
        ttk.Button(bar, text="확인", command=self._on_ok).pack(side="right")
        ttk.Button(bar, text="취소", command=self._on_cancel).pack(side="right", padx=(0, 6))

        self._top.bind("<Escape>", lambda e: self._on_cancel())
        self._top.bind("<Return>", lambda e: self._on_ok())

    def _center_on_parent(self, top: tk.Toplevel):
        try:
            top.update_idletasks()
            pw, ph = max(top.winfo_width(), 420), max(top.winfo_height(), 320)
            try:
                px, py = self.master.winfo_rootx(), self.master.winfo_rooty()
                sw, sh = self.master.winfo_width(), self.master.winfo_height()
                if sw <= 0 or sh <= 0: raise RuntimeError
                x = px + (sw - pw) // 2; y = py + (sh - ph) // 2
            except Exception:
                sw, sh = top.winfo_screenwidth(), top.winfo_screenheight()
                x = (sw - pw) // 2; y = (sh - ph) // 2
            top.geometry(f"{pw}x{ph}+{max(0,x)}+{max(0,y)}")
        except Exception:
            pass

    # ---------- actions ----------
    def _paste_clip(self):
        try:
            txt = self._top.clipboard_get()
            self._txt_license.delete("1.0", "end")
            self._txt_license.insert("1.0", txt)
        except Exception:
            pass

    def _copy_fingerprint(self):
        if not self._top: return
        try:
            fp = self._fp_value or compute_fingerprint()
            self._top.clipboard_clear()
            self._top.clipboard_append(fp)
            messagebox.showinfo("복사됨", "PC 지문을 클립보드에 복사했습니다.", parent=self._top)
        except Exception as e:
            messagebox.showerror("복사 실패", f"지문을 복사할 수 없습니다.\n{e}", parent=self._top)

    def _on_cancel(self):
        if not self._top: return
        self._result_ok = False
        try: self._top.grab_release()
        except Exception: pass
        self._top.destroy()

    def _on_ok(self):
        if not self._top: return
        txt = (self._txt_license.get("1.0", "end") if self._txt_license else "").strip()
        pin = (self._var_pin.get() or "").strip()
        if not txt:
            messagebox.showinfo("라이선스", "라이선스 텍스트를 붙여넣어 주세요.", parent=self._top)
            return

        ok, msg, _payload = validate_license_text(txt, self.app_version, pin)
        if not ok:
            messagebox.showerror("라이선스", msg or "검증에 실패했습니다.", parent=self._top)
            return

        path = save_license_to_disk(txt)
        if not path:
            messagebox.showwarning("라이선스", "검증은 성공했지만 디스크 저장에 실패했습니다.", parent=self._top)

        self.last_license_text = txt
        self.last_pin_text = pin

        # ✅ 성공 플래그 세팅
        self._result_ok = True

        try: self._top.grab_release()
        except Exception: pass
        self._top.destroy()
