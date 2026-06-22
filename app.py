import csv
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, filedialog

import models
from database import init_db
from utils import format_phone, validate_phone, validate_email, validate_date

# ── KRDS(정부 표준) 네이비 팔레트 ────────────────────────
GOV_LINE = "#003675"        # 상단 정부 상징색 라인
NAVY = "#1a2b50"            # 헤더/강조 네이비
NAVY_DARK = "#11203f"
NAVY_BORDER = "#5a6a93"     # 네이비 위 아웃라인 버튼 테두리
PRIMARY = "#0b50d0"         # 주 동작 파랑
PRIMARY_DARK = "#093f9e"
PRIMARY_LIGHT = "#e8effa"
PAGE_BG = "#f7f9fc"         # 본문 배경
SIDEBAR_BG = "#f4f6fa"
SIDEBAR_HOVER = "#e9eef6"
WHITE = "#ffffff"
CARD_BG = "#fafbfd"
BORDER = "#d0d5dd"
BORDER_STRONG = "#c0c7d2"
TEXT = "#1a1a1a"
TEXT_SUB = "#5a6472"
HEAD_BG = "#eef2f8"         # 테이블 헤더
ZEBRA = "#f7f9fc"           # 줄무늬 행
GOLD = "#c8951c"            # 즐겨찾기
GOLD_DARK = "#9a6e10"
GOLD_LIGHT = "#fbf1dc"
RED = "#c8372d"
RED_LIGHT = "#fbe9e7"

SORT_OPTIONS = [
    ("이름순", "name"),
    ("최근 등록순", "recent"),
    ("즐겨찾기 우선", "favorite"),
    ("그룹순", "group"),
]

# ── 폰트 (한글 친화) ─────────────────────────────────────
FONT_FAMILY = ""


def _resolve_font():
    """플랫폼별 한글 폰트를 골라 전역에 설정한다."""
    global FONT_FAMILY
    available = set(tkfont.families())
    for fam in ("Apple SD Gothic Neo", "AppleGothic", "Malgun Gothic",
                "맑은 고딕", "NanumGothic", "Noto Sans KR"):
        if fam in available:
            FONT_FAMILY = fam
            return


def F(size, weight="normal"):
    return (FONT_FAMILY, size, weight)


# ── 플랫 버튼 (macOS 에서도 색이 적용되도록 Label 기반) ───
class FlatButton(tk.Label):
    def __init__(self, parent, text, command, bg, fg, hover,
                 border=None, font=None, padx=14, pady=7):
        super().__init__(parent, text=text, bg=bg, fg=fg,
                         font=font or F(11, "bold"), cursor="hand2",
                         padx=padx, pady=pady, bd=0)
        if border:
            self.config(highlightthickness=1, highlightbackground=border,
                        highlightcolor=border)
        self._bg, self._hover = bg, hover
        self.bind("<Button-1>", lambda _e: command())
        self.bind("<Enter>", lambda _e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda _e: self.config(bg=self._bg))


def _scrollable(parent, bg):
    """세로 스크롤 가능한 내부 프레임을 만들어 반환한다."""
    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0)
    sb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    inner = tk.Frame(canvas, bg=bg)
    inner.bind("<Configure>",
               lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0, 0), window=inner, anchor="nw")
    canvas.configure(yscrollcommand=sb.set)
    canvas.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    return inner


class AddressBookApp(tk.Tk):
    def __init__(self):
        super().__init__()
        _resolve_font()
        self.title("주소록 관리 시스템")
        self.geometry("1024x680")
        self.minsize(920, 600)
        self.configure(bg=PAGE_BG)

        self._selected_cid = None
        self._active_filter = "all"          # "all" | "fav" | int(group_id)
        self._search_var = tk.StringVar()
        self._sort_var = tk.StringVar(value="이름순")
        self._filter_items = {}
        self._group_items = {}

        self._init_style()
        self._build_titlebar()

        body = tk.Frame(self, bg=PAGE_BG)
        body.pack(fill="both", expand=True)
        self._build_sidebar(body)
        self._build_contact_panel(body)

        self._search_var.trace_add("write", lambda *_: self._refresh_contacts())
        self._sort_var.trace_add("write", lambda *_: self._refresh_contacts())
        self._refresh_groups()
        self._refresh_contacts()

        # 단축키
        self.bind("<Control-n>", lambda _e: self._open_add_dialog())
        self.bind("<Control-f>", lambda _e: self._focus_search())
        self.bind("<Control-g>", lambda _e: self._open_add_group_dialog())

    # ── 스타일 ────────────────────────────────────────────
    def _init_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Treeview", rowheight=32, font=F(12),
                        background=WHITE, fieldbackground=WHITE,
                        foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Heading", font=F(11, "bold"),
                        background=HEAD_BG, foreground=NAVY,
                        relief="flat", padding=(6, 6))
        style.map("Treeview.Heading", background=[("active", HEAD_BG)])
        style.map("Treeview",
                  background=[("selected", PRIMARY_LIGHT)],
                  foreground=[("selected", NAVY)])
        style.configure("KRDS.TCombobox", font=F(11),
                        fieldbackground=WHITE, background=WHITE,
                        bordercolor=BORDER_STRONG, arrowcolor=NAVY)

    # ── 타이틀 바 ─────────────────────────────────────────
    def _build_titlebar(self):
        accent = tk.Frame(self, bg=GOV_LINE, height=4)
        accent.pack(fill="x")
        accent.pack_propagate(False)

        bar = tk.Frame(self, bg=NAVY, height=60)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="주소록 관리 시스템", bg=NAVY, fg=WHITE,
                 font=F(17, "bold")).pack(side="left", padx=22)

        tools = tk.Frame(bar, bg=NAVY)
        tools.pack(side="right", padx=16)
        for text, cmd in (("통계", self._show_stats),
                          ("가져오기", self._import_csv),
                          ("내보내기", self._export_csv)):
            FlatButton(tools, text, cmd, bg=NAVY, fg=WHITE, hover=NAVY_DARK,
                       border=NAVY_BORDER, font=F(11), padx=14, pady=6).pack(
                side="left", padx=4)

    # ── 사이드바 ──────────────────────────────────────────
    def _build_sidebar(self, parent):
        side = tk.Frame(parent, bg=SIDEBAR_BG, width=200)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        tk.Label(side, text="필터", bg=SIDEBAR_BG, fg=TEXT_SUB,
                 font=F(11, "bold")).pack(anchor="w", padx=18, pady=(18, 6))
        self._make_nav(side, "전체", "all", self._filter_items)
        self._make_nav(side, "★  즐겨찾기", "fav", self._filter_items)

        tk.Label(side, text="그룹", bg=SIDEBAR_BG, fg=TEXT_SUB,
                 font=F(11, "bold")).pack(anchor="w", padx=18, pady=(18, 6))
        self._group_container = tk.Frame(side, bg=SIDEBAR_BG)
        self._group_container.pack(fill="x")

        FlatButton(side, "＋ 그룹 추가", self._open_add_group_dialog,
                   bg=SIDEBAR_BG, fg=PRIMARY, hover=PRIMARY_LIGHT,
                   border=PRIMARY, font=F(11), pady=8).pack(
            side="bottom", fill="x", padx=14, pady=14)

    def _make_nav(self, parent, text, key, registry):
        row = tk.Frame(parent, bg=SIDEBAR_BG)
        row.pack(fill="x")
        strip = tk.Frame(row, bg=SIDEBAR_BG, width=3)
        strip.pack(side="left", fill="y")
        lbl = tk.Label(row, text=text, bg=SIDEBAR_BG, fg=TEXT, anchor="w",
                       padx=14, pady=9, font=F(12))
        lbl.pack(side="left", fill="x", expand=True)

        for w in (row, strip, lbl):
            w.config(cursor="hand2")
            w.bind("<Button-1>", lambda _e, k=key: self._set_filter(k))
        lbl.bind("<Enter>", lambda _e, k=key, l=lbl: (
            l.config(bg=SIDEBAR_HOVER) if self._active_filter != k else None))
        lbl.bind("<Leave>", lambda _e, k=key, l=lbl: (
            l.config(bg=SIDEBAR_BG) if self._active_filter != k else None))
        registry[key] = (strip, lbl)

    # ── 연락처 패널 ───────────────────────────────────────
    def _build_contact_panel(self, parent):
        panel = tk.Frame(parent, bg=PAGE_BG)
        panel.pack(side="left", fill="both", expand=True)

        # 상단 바: 검색 + 정렬 + 등록
        top = tk.Frame(panel, bg=PAGE_BG)
        top.pack(side="top", fill="x", padx=18, pady=14)

        search_wrap = tk.Frame(top, bg=WHITE, highlightbackground=BORDER_STRONG,
                               highlightthickness=1)
        search_wrap.pack(side="left", fill="x", expand=True)
        tk.Label(search_wrap, text="🔍", bg=WHITE, fg=TEXT_SUB,
                 font=F(11)).pack(side="left", padx=(10, 2))
        self._search_entry = tk.Entry(
            search_wrap, textvariable=self._search_var, bd=0, bg=WHITE,
            fg=TEXT, font=F(12), insertbackground=NAVY)
        self._search_entry.pack(side="left", fill="x", expand=True, ipady=8,
                                padx=(0, 10))

        ttk.Combobox(top, textvariable=self._sort_var, state="readonly", width=12,
                     style="KRDS.TCombobox", font=F(11),
                     values=[label for label, _ in SORT_OPTIONS]).pack(
            side="left", padx=10)

        FlatButton(top, "＋ 연락처 등록", self._open_add_dialog,
                   bg=PRIMARY, fg=WHITE, hover=PRIMARY_DARK,
                   font=F(11, "bold"), padx=16, pady=8).pack(side="left")

        # 하단 상세 패널 — 테이블보다 먼저 bottom 에 배치해야
        # 상세가 열려도 내용이 창 밖으로 잘리지 않는다.
        self.detail = tk.Frame(panel, bg=PAGE_BG)
        self.detail.pack(side="bottom", fill="x")

        # 가운데: 테이블 + 건수
        middle = tk.Frame(panel, bg=PAGE_BG)
        middle.pack(side="top", fill="both", expand=True)

        self._count_label = tk.Label(middle, text="", bg=PAGE_BG, fg=TEXT_SUB,
                                     font=F(10))
        self._count_label.pack(side="bottom", anchor="w", padx=20, pady=(4, 12))

        table_wrap = tk.Frame(middle, bg=PAGE_BG, highlightbackground=BORDER,
                              highlightthickness=1)
        table_wrap.pack(side="top", fill="both", expand=True, padx=18)

        cols = ("fav", "name", "phone", "email", "group")
        self.tree = ttk.Treeview(table_wrap, columns=cols, show="headings",
                                 selectmode="browse")
        headers = {"fav": ("★", 40), "name": ("이름", 130), "phone": ("전화번호", 150),
                   "email": ("이메일", 200), "group": ("그룹", 110)}
        for c, (h, w) in headers.items():
            anchor = "center" if c == "fav" else "w"
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor=anchor,
                             stretch=(c in ("email", "name")))
        self.tree.tag_configure("odd", background=ZEBRA)
        self.tree.tag_configure("even", background=WHITE)

        vsb = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)
        self.tree.bind("<Double-1>", self._on_row_double)
        self.tree.bind("<Delete>", self._on_tree_delete)
        self.tree.bind("<BackSpace>", self._on_tree_delete)

        # 빈 목록 안내 (행이 없을 때 테이블 위에 표시)
        self._empty_label = tk.Label(table_wrap, text="", bg=WHITE, fg=TEXT_SUB,
                                     font=F(12), justify="center")

    # ── 데이터 갱신 ───────────────────────────────────────
    def _current_sort(self):
        label = self._sort_var.get()
        for lbl, key in SORT_OPTIONS:
            if lbl == label:
                return key
        return "name"

    def _fetch_rows(self):
        keyword = self._search_var.get().strip()
        sort = self._current_sort()
        if keyword:
            rows = models.search_global(keyword, sort=sort)
        elif self._active_filter == "all":
            rows = models.contact_list_all(sort=sort)
        elif self._active_filter == "fav":
            rows = models.favorites_list(sort=sort)
        else:
            rows = models.group_members(self._active_filter, sort=sort)
        return rows

    def _refresh_contacts(self):
        self.tree.delete(*self.tree.get_children())
        rows = self._fetch_rows()
        for i, r in enumerate(rows):
            star = "★" if r["is_favorite"] else ""
            self.tree.insert(
                "", "end", iid=str(r["contact_id"]),
                values=(star, r["name"], r["phone"] or "-",
                        r["email"] or "-", r["group_name"] or "-"),
                tags=("odd" if i % 2 else "even",),
            )
        self._count_label.config(text=f"총 {len(rows)}건")
        if rows:
            self._empty_label.place_forget()
        else:
            self._empty_label.config(text=self._empty_message())
            self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
        self._hide_detail()

    def _empty_message(self):
        kw = self._search_var.get().strip()
        if kw:
            return f"'{kw}'에 대한 검색 결과가 없습니다."
        if self._active_filter == "fav":
            return "즐겨찾기한 연락처가 없습니다.\n행을 선택해 ☆ 버튼으로 추가하세요."
        if self._active_filter != "all":
            return "이 그룹에 등록된 연락처가 없습니다."
        return ("등록된 연락처가 없습니다.\n\n"
                "우측 상단 ‘＋ 연락처 등록’ 또는 Ctrl+N 으로 추가하세요.")

    def _refresh_groups(self):
        for w in self._group_container.winfo_children():
            w.destroy()
        self._group_items.clear()
        for g in models.group_list():
            self._make_nav(self._group_container,
                           f"{g['name']}  ({g['member_count']})",
                           g["group_id"], self._group_items)
        self._highlight_active_filter()

    def _highlight_active_filter(self):
        for registry in (self._filter_items, self._group_items):
            for key, (strip, lbl) in registry.items():
                active = (key == self._active_filter)
                strip.config(bg=PRIMARY if active else SIDEBAR_BG)
                lbl.config(bg=WHITE if active else SIDEBAR_BG,
                           fg=PRIMARY if active else TEXT,
                           font=F(12, "bold") if active else F(12))

    def _set_filter(self, filter_val):
        self._active_filter = filter_val
        if self._search_var.get():
            self._search_var.set("")          # trace 가 갱신 처리
        else:
            self._refresh_contacts()
        self._highlight_active_filter()

    # ── 행 동작 / 단축키 ──────────────────────────────────
    def _on_row_double(self, _event):
        sel = self.tree.selection()
        if sel:
            self._open_edit_dialog(int(sel[0]))

    def _on_tree_delete(self, _event):
        sel = self.tree.selection()
        if sel:
            self._confirm_delete(int(sel[0]))

    def _focus_search(self):
        self._search_entry.focus_set()
        self._search_entry.selection_range(0, "end")

    # ── 상세 패널 ─────────────────────────────────────────
    def _on_row_select(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        cid = int(sel[0])
        if cid == self._selected_cid:
            self._hide_detail()
            self.tree.selection_remove(sel)
        else:
            self._show_detail(cid)

    def _show_detail(self, contact_id):
        row = models.contact_get(contact_id)
        if not row:
            return
        self._selected_cid = contact_id
        for w in self.detail.winfo_children():
            w.destroy()

        card = tk.Frame(self.detail, bg=CARD_BG, highlightbackground=BORDER_STRONG,
                        highlightthickness=1)
        card.pack(fill="x", padx=18, pady=(4, 14))
        tk.Frame(card, bg=NAVY, height=3).pack(fill="x")
        inner = tk.Frame(card, bg=CARD_BG)
        inner.pack(fill="x", padx=16, pady=14)

        title = tk.Frame(inner, bg=CARD_BG)
        title.pack(fill="x")
        tk.Label(title, text=row["name"], bg=CARD_BG, fg=NAVY,
                 font=F(15, "bold")).pack(side="left")
        if row["is_favorite"]:
            tk.Label(title, text="  ★", bg=CARD_BG, fg=GOLD,
                     font=F(14, "bold")).pack(side="left")
        if row["group_name"]:
            tk.Label(title, text=f"  {row['group_name']}  ", bg=HEAD_BG, fg=NAVY,
                     font=F(10)).pack(side="left", padx=8)

        fields = [
            ("전화번호", row["phone"]), ("이메일", row["email"]),
            ("주소", row["address"]), ("생일", row["birthday"]),
            ("등록일", row["created_at"]), ("메모", row["memo"]),
        ]
        grid = tk.Frame(inner, bg=CARD_BG)
        grid.pack(fill="x", pady=(10, 4))
        for i, (label, value) in enumerate(fields):
            r, c = i // 2, (i % 2) * 2
            tk.Label(grid, text=label, bg=CARD_BG, fg=TEXT_SUB, font=F(10, "bold"),
                     width=8, anchor="w").grid(row=r, column=c, sticky="w",
                                               padx=(0, 6), pady=3)
            tk.Label(grid, text=value or "-", bg=CARD_BG, fg=TEXT, font=F(11),
                     anchor="w", justify="left", wraplength=260).grid(
                row=r, column=c + 1, sticky="w", padx=(0, 28), pady=3)

        phones = models.phone_list(contact_id)
        if phones:
            extra = "   ".join(f"({p['label']}) {p['number']}" for p in phones)
            tk.Label(inner, text=f"추가 전화   {extra}", bg=CARD_BG, fg=TEXT_SUB,
                     font=F(10), anchor="w").pack(fill="x", pady=(2, 4))

        btns = tk.Frame(inner, bg=CARD_BG)
        btns.pack(fill="x", pady=(10, 0))
        fav_text = "★ 즐겨찾기 해제" if row["is_favorite"] else "☆ 즐겨찾기 추가"
        FlatButton(btns, "수정", lambda: self._open_edit_dialog(contact_id),
                   bg=WHITE, fg=PRIMARY, hover=PRIMARY_LIGHT, border=PRIMARY,
                   font=F(11)).pack(side="left", padx=(0, 8))
        FlatButton(btns, fav_text, lambda: self._toggle_favorite(contact_id),
                   bg=WHITE, fg=GOLD_DARK, hover=GOLD_LIGHT, border=GOLD,
                   font=F(11)).pack(side="left", padx=(0, 8))
        FlatButton(btns, "삭제", lambda: self._confirm_delete(contact_id),
                   bg=WHITE, fg=RED, hover=RED_LIGHT, border=RED,
                   font=F(11)).pack(side="left")

    def _hide_detail(self):
        self._selected_cid = None
        for w in self.detail.winfo_children():
            w.destroy()

    # ── 즐겨찾기 / 삭제 ───────────────────────────────────
    def _toggle_favorite(self, contact_id):
        models.favorites_toggle(contact_id)
        self._refresh_contacts()
        self._refresh_groups()

    def _confirm_delete(self, contact_id):
        row = models.contact_get(contact_id)
        if row and messagebox.askyesno("삭제 확인",
                                        f"'{row['name']}'을(를) 삭제하시겠습니까?"):
            models.contact_delete(contact_id)
            self._refresh_contacts()
            self._refresh_groups()

    # ── 추가 / 수정 다이얼로그 ────────────────────────────
    def _open_add_dialog(self):
        ContactDialog(self, "연락처 등록", on_save=self._save_new)

    def _open_edit_dialog(self, contact_id):
        row = models.contact_get(contact_id)
        if row:
            ContactDialog(
                self, "연락처 수정", row=row,
                on_save=lambda data, phones: self._save_edit(contact_id, data, phones))

    def _save_new(self, data, phones):
        cid = models.contact_add(
            data["name"], format_phone(data["phone"]), data["email"],
            data["address"], data["birthday"], data["memo"], data["group_id"])
        models.phone_replace(cid, [(lb, format_phone(num)) for lb, num in phones])
        self._refresh_contacts()
        self._refresh_groups()

    def _save_edit(self, contact_id, data, phones):
        models.contact_update_many(
            contact_id, name=data["name"], phone=format_phone(data["phone"]),
            email=data["email"], address=data["address"],
            birthday=data["birthday"], memo=data["memo"],
            group_id=data["group_id"])
        models.phone_replace(contact_id,
                             [(lb, format_phone(num)) for lb, num in phones])
        self._refresh_contacts()
        self._refresh_groups()
        self._show_detail(contact_id)

    def _open_add_group_dialog(self):
        GroupDialog(self, on_save=self._save_group)

    def _save_group(self, name, desc):
        if models.group_add(name, desc):
            self._refresh_groups()
            return True
        messagebox.showerror("오류", "이미 존재하는 그룹명입니다.")
        return False

    # ── 통계 ──────────────────────────────────────────────
    def _show_stats(self):
        s = models.stats_summary()
        win = tk.Toplevel(self)
        win.title("통계")
        win.configure(bg=WHITE)
        win.geometry("420x540")
        win.minsize(380, 420)
        win.transient(self)

        tk.Frame(win, bg=GOV_LINE, height=4).pack(fill="x")
        head = tk.Frame(win, bg=NAVY, height=52)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text="주소록 통계", bg=NAVY, fg=WHITE,
                 font=F(15, "bold")).pack(side="left", padx=20)

        body = _scrollable(win, WHITE)

        cards = tk.Frame(body, bg=WHITE)
        cards.pack(fill="x", padx=20, pady=(16, 8))
        metrics = [
            ("전체 연락처", f"{s['total']}명"), ("그룹 수", f"{s['groups']}개"),
            ("즐겨찾기", f"{s['favorites']}명"), ("미분류", f"{s['ungrouped']}명"),
            ("전화번호 보유", f"{s['with_phone']}명"),
            ("이메일 보유", f"{s['with_email']}명"),
            ("생일 등록", f"{s['with_birthday']}명"),
        ]
        for i, (k, v) in enumerate(metrics):
            cell = tk.Frame(cards, bg=PAGE_BG, highlightbackground=BORDER,
                            highlightthickness=1)
            cell.grid(row=i // 2, column=i % 2, sticky="nsew", padx=5, pady=5,
                      ipadx=4, ipady=8)
            tk.Label(cell, text=k, bg=PAGE_BG, fg=TEXT_SUB,
                     font=F(10)).pack(anchor="w", padx=12, pady=(4, 0))
            tk.Label(cell, text=v, bg=PAGE_BG, fg=NAVY,
                     font=F(18, "bold")).pack(anchor="w", padx=12, pady=(0, 4))
        cards.columnconfigure(0, weight=1)
        cards.columnconfigure(1, weight=1)

        if s["per_group"]:
            tk.Label(body, text="그룹별 인원", bg=WHITE, fg=NAVY,
                     font=F(12, "bold")).pack(anchor="w", padx=24, pady=(14, 6))
            gframe = tk.Frame(body, bg=WHITE)
            gframe.pack(fill="x", padx=24, pady=(0, 16))
            maxc = max((g["cnt"] for g in s["per_group"]), default=0) or 1
            for g in s["per_group"]:
                rowf = tk.Frame(gframe, bg=WHITE)
                rowf.pack(fill="x", pady=2)
                tk.Label(rowf, text=g["name"], bg=WHITE, fg=TEXT, font=F(11),
                         width=12, anchor="w").pack(side="left")
                track = tk.Frame(rowf, bg=PAGE_BG, height=16)
                track.pack(side="left", fill="x", expand=True, padx=(0, 8))
                track.pack_propagate(False)
                frac = g["cnt"] / maxc
                bar = tk.Frame(track, bg=PRIMARY, height=16)
                bar.place(relwidth=max(0.02, frac), relheight=1)
                tk.Label(rowf, text=f"{g['cnt']}", bg=WHITE, fg=NAVY,
                         font=F(11, "bold"), width=4, anchor="e").pack(side="left")

    # ── CSV ───────────────────────────────────────────────
    def _export_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv", initialfile="contacts_export.csv",
            filetypes=[("CSV 파일", "*.csv")])
        if not path:
            return
        rows = models.export_rows()
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(models.CSV_FIELDS)
                for r in rows:
                    writer.writerow(
                        [r[c] if r[c] is not None else "" for c in models.CSV_FIELDS])
            messagebox.showinfo("내보내기 완료", f"{len(rows)}건을 저장했습니다.")
        except OSError as e:
            messagebox.showerror("오류", f"저장 실패: {e}")

    def _import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV 파일", "*.csv")])
        if not path:
            return
        try:
            with open(path, newline="", encoding="utf-8-sig") as f:
                records = list(csv.DictReader(f))
        except (OSError, csv.Error) as e:
            messagebox.showerror("오류", f"읽기 실패: {e}")
            return
        added = models.import_records(records)
        self._refresh_contacts()
        self._refresh_groups()
        messagebox.showinfo("가져오기 완료", f"{added}건을 가져왔습니다.")


# ── 공통 다이얼로그 베이스 ───────────────────────────────
class _BaseDialog(tk.Toplevel):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.title(title)
        self.configure(bg=WHITE)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        tk.Frame(self, bg=GOV_LINE, height=4).pack(fill="x")
        head = tk.Frame(self, bg=NAVY, height=50)
        head.pack(fill="x")
        head.pack_propagate(False)
        tk.Label(head, text=title, bg=NAVY, fg=WHITE,
                 font=F(14, "bold")).pack(side="left", padx=18)

        self.body = tk.Frame(self, bg=WHITE)
        self.body.pack(fill="both", expand=True, padx=20, pady=16)

    def _entry(self, parent, var, width=28):
        wrap = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER_STRONG,
                        highlightthickness=1)
        ent = tk.Entry(wrap, textvariable=var, font=F(11), width=width, bd=0,
                       bg=WHITE, fg=TEXT, insertbackground=NAVY)
        ent.pack(fill="x", ipady=5, padx=8)
        return wrap

    def _center(self):
        self.update_idletasks()
        px, py = self.master.winfo_rootx(), self.master.winfo_rooty()
        pw, ph = self.master.winfo_width(), self.master.winfo_height()
        w, h = self.winfo_width(), self.winfo_height()
        self.geometry(f"+{px + (pw - w) // 2}+{py + (ph - h) // 3}")


class ContactDialog(_BaseDialog):
    """연락처 등록/수정 다이얼로그. (추가 전화번호 편집 포함)"""

    PHONE_LABELS = ["mobile", "home", "work", "etc"]

    def __init__(self, parent, title, row=None, on_save=None):
        super().__init__(parent, title)
        self._on_save = on_save
        self._groups = models.group_list()
        group_names = ["(없음)"] + [g["name"] for g in self._groups]
        # 추가 전화번호 작업 목록 (label, number) — 저장 시 일괄 반영
        self._phones = ([(p["label"], p["number"])
                         for p in models.phone_list(row["contact_id"])]
                        if row else [])

        self._vars = {}
        specs = [("name", "이름 *"), ("phone", "대표 전화"), ("email", "이메일"),
                 ("address", "주소"), ("birthday", "생일 (YYYY-MM-DD)"),
                 ("memo", "메모")]
        for i, (key, label) in enumerate(specs):
            tk.Label(self.body, text=label, bg=WHITE, fg=TEXT_SUB, font=F(10),
                     anchor="w").grid(row=i, column=0, padx=(0, 10), pady=7,
                                      sticky="w")
            var = tk.StringVar(value=(row[key] if row and row[key] else ""))
            self._entry(self.body, var).grid(row=i, column=1, pady=7, sticky="we")
            self._vars[key] = var

        tk.Label(self.body, text="그룹", bg=WHITE, fg=TEXT_SUB, font=F(10),
                 anchor="w").grid(row=6, column=0, padx=(0, 10), pady=7, sticky="w")
        self._group_var = tk.StringVar(
            value=row["group_name"] if (row and row["group_name"]) else "(없음)")
        ttk.Combobox(self.body, textvariable=self._group_var, state="readonly",
                     style="KRDS.TCombobox", values=group_names, width=26).grid(
            row=6, column=1, pady=7, sticky="we")
        self.body.columnconfigure(1, weight=1)

        # 추가 전화번호 섹션
        ttk.Separator(self.body, orient="horizontal").grid(
            row=7, column=0, columnspan=2, sticky="we", pady=(12, 6))
        tk.Label(self.body, text="추가 전화번호", bg=WHITE, fg=NAVY,
                 font=F(11, "bold")).grid(row=8, column=0, columnspan=2,
                                          sticky="w", pady=(0, 4))

        add_row = tk.Frame(self.body, bg=WHITE)
        add_row.grid(row=9, column=0, columnspan=2, sticky="we", pady=(0, 4))
        self._new_label = tk.StringVar(value="mobile")
        ttk.Combobox(add_row, textvariable=self._new_label, state="readonly",
                     style="KRDS.TCombobox", values=self.PHONE_LABELS,
                     width=8).pack(side="left", padx=(0, 6))
        self._new_number = tk.StringVar()
        num_wrap = self._entry(add_row, self._new_number, width=16)
        num_wrap.pack(side="left", fill="x", expand=True, padx=(0, 6))
        num_wrap.winfo_children()[0].bind(
            "<Return>", lambda _e: (self._add_phone(), "break")[1])
        FlatButton(add_row, "＋ 추가", self._add_phone, bg=PRIMARY_LIGHT, fg=PRIMARY,
                   hover="#d6e4f7", border=PRIMARY, font=F(10), padx=12,
                   pady=4).pack(side="left")

        self._phone_list = tk.Frame(self.body, bg=WHITE)
        self._phone_list.grid(row=10, column=0, columnspan=2, sticky="we")
        self._render_phones()

        btns = tk.Frame(self.body, bg=WHITE)
        btns.grid(row=11, column=0, columnspan=2, pady=(16, 4))
        FlatButton(btns, "저장", self._save, bg=PRIMARY, fg=WHITE,
                   hover=PRIMARY_DARK, font=F(11, "bold"), padx=22, pady=7).pack(
            side="left", padx=6)
        FlatButton(btns, "취소", self.destroy, bg="#eef0f3", fg=TEXT_SUB,
                   hover="#e2e5ea", font=F(11), padx=22, pady=7).pack(
            side="left", padx=6)

        self.bind("<Return>", lambda _e: self._save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self._center()

    def _render_phones(self):
        for w in self._phone_list.winfo_children():
            w.destroy()
        if not self._phones:
            tk.Label(self._phone_list, text="등록된 추가 번호가 없습니다.", bg=WHITE,
                     fg=TEXT_SUB, font=F(10), anchor="w").pack(fill="x", pady=2)
            return
        for idx, (label, number) in enumerate(self._phones):
            rowf = tk.Frame(self._phone_list, bg=WHITE)
            rowf.pack(fill="x", pady=2)
            tk.Label(rowf, text=f"({label})  {format_phone(number)}", bg=WHITE,
                     fg=TEXT, font=F(11), anchor="w").pack(side="left")
            FlatButton(rowf, "✕", lambda i=idx: self._remove_phone(i), bg=WHITE,
                       fg=RED, hover=RED_LIGHT, border=RED, font=F(9),
                       padx=8, pady=2).pack(side="right")

    def _add_phone(self):
        number = self._new_number.get().strip()
        if not number:
            return
        if not validate_phone(number):
            messagebox.showwarning("입력 오류", "전화번호 형식이 올바르지 않습니다.",
                                   parent=self)
            return
        self._phones.append((self._new_label.get(), number))
        self._new_number.set("")
        self._render_phones()

    def _remove_phone(self, index):
        del self._phones[index]
        self._render_phones()

    def _save(self):
        name = self._vars["name"].get().strip()
        if not name:
            messagebox.showwarning("입력 오류", "이름은 필수입니다.", parent=self)
            return
        phone = self._vars["phone"].get().strip()
        email = self._vars["email"].get().strip()
        birthday = self._vars["birthday"].get().strip()
        if phone and not validate_phone(phone):
            messagebox.showwarning("입력 오류", "전화번호 형식이 올바르지 않습니다.",
                                   parent=self)
            return
        if email and not validate_email(email):
            messagebox.showwarning("입력 오류", "이메일 형식이 올바르지 않습니다.",
                                   parent=self)
            return
        if birthday and not validate_date(birthday):
            messagebox.showwarning("입력 오류", "생일은 YYYY-MM-DD 형식이어야 합니다.",
                                   parent=self)
            return

        group_id = None
        gname = self._group_var.get()
        for g in self._groups:
            if g["name"] == gname:
                group_id = g["group_id"]
                break

        data = {
            "name": name, "phone": phone, "email": email,
            "address": self._vars["address"].get().strip(),
            "birthday": birthday, "memo": self._vars["memo"].get().strip(),
            "group_id": group_id,
        }
        if self._on_save:
            self._on_save(data, self._phones)
        self.destroy()


class GroupDialog(_BaseDialog):
    """그룹 추가 다이얼로그."""

    def __init__(self, parent, on_save=None):
        super().__init__(parent, "그룹 추가")
        self._on_save = on_save

        tk.Label(self.body, text="그룹명 *", bg=WHITE, fg=TEXT_SUB,
                 font=F(10)).grid(row=0, column=0, padx=(0, 10), pady=7, sticky="w")
        self._name_var = tk.StringVar()
        self._entry(self.body, self._name_var, width=24).grid(
            row=0, column=1, pady=7, sticky="we")
        tk.Label(self.body, text="설명", bg=WHITE, fg=TEXT_SUB,
                 font=F(10)).grid(row=1, column=0, padx=(0, 10), pady=7, sticky="w")
        self._desc = tk.StringVar()
        self._entry(self.body, self._desc, width=24).grid(
            row=1, column=1, pady=7, sticky="we")
        self.body.columnconfigure(1, weight=1)

        btns = tk.Frame(self.body, bg=WHITE)
        btns.grid(row=2, column=0, columnspan=2, pady=(16, 4))
        FlatButton(btns, "저장", self._save, bg=PRIMARY, fg=WHITE,
                   hover=PRIMARY_DARK, font=F(11, "bold"), padx=22, pady=7).pack(
            side="left", padx=6)
        FlatButton(btns, "취소", self.destroy, bg="#eef0f3", fg=TEXT_SUB,
                   hover="#e2e5ea", font=F(11), padx=22, pady=7).pack(
            side="left", padx=6)
        self.bind("<Return>", lambda _e: self._save())
        self.bind("<Escape>", lambda _e: self.destroy())
        self._center()

    def _save(self):
        name = self._name_var.get().strip()
        if not name:
            messagebox.showwarning("입력 오류", "그룹명은 필수입니다.", parent=self)
            return
        if self._on_save and self._on_save(name, self._desc.get().strip()):
            self.destroy()


def run_gui():
    init_db()
    AddressBookApp().mainloop()


if __name__ == "__main__":
    run_gui()
