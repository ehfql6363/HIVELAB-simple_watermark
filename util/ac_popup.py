# util/ac_popup.py
from __future__ import annotations
import tkinter as tk
from typing import List, Callable, Optional


class ACPopup(tk.Toplevel):
    """
    간단 자동완성 팝업 (Listbox 기반)
    - show_below(widget, choices, height_px=180, min_width=240)
    - move_selection(delta): ↑/↓ 이동(Entry 쪽 바인딩에서 호출)
    - _confirm(event=None): 현재 선택 확정 (외부에서 직접 호출해도 됨)
    - confirm_current(): 현재 선택 확정 (편의)
    - is_visible(): 표시 여부
    """
    def __init__(self, master, on_pick: Optional[Callable[[str], None]]):
        super().__init__(master)
        self.withdraw()
        self.overrideredirect(True)
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass

        self._on_pick = on_pick

        self.lb = tk.Listbox(
            self,
            height=8,
            activestyle="none",
            exportselection=False,  # 다른 Listbox와 선택 공유 금지
        )
        self.lb.pack(fill="both", expand=True)

        # 키/마우스 동작
        self.lb.bind("<Return>", self._confirm)                 # 엔터: 확정
        self.lb.bind("<Escape>", lambda _e: self.hide())        # ESC : 닫기
        self.lb.bind("<Double-Button-1>", self._confirm)        # 더블클릭: 확정
        self.lb.bind("<ButtonRelease-1>", self._confirm)        # 클릭 놓을 때: 확정

        # 🔹 호버 시 선택행 하이라이트
        self.lb.bind("<Motion>", self._on_motion)
        # 리스트 밖으로 나가도 기존 선택 유지(깜빡임 방지)
        # 필요하면 <Leave>에서 selection_clear 호출 가능

        # 포커스 잃으면 잠깐 뒤 닫기(클릭 경쟁 완화)
        self.bind("<FocusOut>", lambda _e: self.after(50, self.hide))

    # ──────────────────────────────────────────────────────────────────
    # Public API
    # ──────────────────────────────────────────────────────────────────
    def show_below(self, widget, choices: List[str],
                   height_px: int = 180, min_width: int = 240):
        if not choices:
            self.hide()
            return

        # 내용 갱신 (중복 제거 + 순서 보존)
        self.lb.delete(0, "end")
        seen = set()
        for s in choices:
            t = (s or "").strip()
            if t and t not in seen:
                self.lb.insert("end", t)
                seen.add(t)

        # 위치/크기
        try:
            x = widget.winfo_rootx()
            y = widget.winfo_rooty() + widget.winfo_height()
            w = max(widget.winfo_width(), min_width)
            self.transient(widget.winfo_toplevel())  # 포커스/최상위 관계 안정화
        except Exception:
            x, y, w = 100, 100, min_width

        self.geometry(f"{w}x{height_px}+{x}+{y}")
        self.deiconify()
        self.lift()

        # 기본 선택 0번째
        if self.lb.size() > 0:
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(0)
            self.lb.activate(0)
            self.lb.see(0)

    def hide(self):
        try:
            self.withdraw()
        except Exception:
            pass

    def is_visible(self) -> bool:
        try:
            return str(self.state()) == "normal"
        except Exception:
            return False

    def move_selection(self, delta: int):
        """Entry에서 ↑/↓ 눌렀을 때 호출."""
        if not self.is_visible() or self.lb.size() == 0:
            return
        cur = self.lb.curselection()
        idx = (cur[0] if cur else 0) + delta
        idx = max(0, min(self.lb.size() - 1, idx))
        self.lb.selection_clear(0, "end")
        self.lb.selection_set(idx)
        self.lb.activate(idx)
        self.lb.see(idx)  # 🔹 선택항목이 보이도록 스크롤

    def confirm_current(self):
        self._confirm(None)

    # ──────────────────────────────────────────────────────────────────
    # Internal
    # ──────────────────────────────────────────────────────────────────
    def _on_motion(self, e):
        """마우스가 가리키는 행으로 즉시 선택 이동(하이라이트)."""
        try:
            idx = self.lb.nearest(e.y)
        except Exception:
            return
        if 0 <= idx < self.lb.size():
            self.lb.selection_clear(0, "end")
            self.lb.selection_set(idx)
            self.lb.activate(idx)

    def _confirm(self, _e=None):
        sel = self.lb.curselection()
        if not sel:
            self.hide()
            return
        val = self.lb.get(sel[0])
        if callable(self._on_pick):
            self._on_pick(val)
        self.hide()
