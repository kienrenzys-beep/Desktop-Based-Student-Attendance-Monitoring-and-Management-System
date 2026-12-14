import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import sqlite3
from student import Student
from attendance import Attendance
from database import Database

# ---------------------------------------------------------------------------
# Design tokens - Forest Green theme
# ---------------------------------------------------------------------------
INK = "#0F2A1C"          # sidebar / primary text (deep forest)
ACCENT = "#1E7B34"       # forest green accent
ACCENT_DARK = "#165C27"
ACCENT_SOFT = "#E4F2E7"
BG = "#F2F6F2"           # app background (soft moss white)
WHITE = "#FFFFFF"
BORDER = "#DDE7DF"
FIELD_BORDER = "#C3D1C6"
TEXT = INK
MUTED = "#58695D"
SIDE_TEXT = "#C5DACB"
SIDE_HOVER = "#1B3F2B"
GREEN, GREEN_SOFT = "#2E9E4F", "#E3F4E7"
RED, RED_SOFT = "#B3261E", "#FDECEA"
AMBER, AMBER_SOFT = "#8A5A00", "#FFF3D6"
PURPLE, PURPLE_SOFT = "#0F766E", "#DDF3F0"   # teal (kept the old token names)
FONT = "Segoe UI"

# ---------------------------------------------------------------------------
# HD rendering: stop Windows from bitmap-stretching the window (blurry text)
# ---------------------------------------------------------------------------
try:
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor DPI aware
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()
except Exception:
    pass                                                 # not Windows

SCALE = 1.0


def px(v):
    """Scale a pixel size for the current display DPI."""
    return int(round(v * SCALE))


def draw_icon(c, kind, color, s=22):
    """Draw a simple line icon on a Canvas (no image files needed)."""
    k = s / 24
    w = max(1.5, s / 12)

    def P(*v):
        return [x * k for x in v]

    o = dict(outline=color, width=w)
    ln = dict(fill=color, width=w, capstyle="round", joinstyle="round")
    if kind == "dash":
        for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
            c.create_rectangle(*P(x, y, x + 7, y + 7), **o)
    elif kind == "students":
        c.create_oval(*P(5, 4, 13, 12), **o)
        c.create_arc(*P(2, 15, 16, 31), start=0, extent=180, style="arc", outline=color, width=w)
        c.create_oval(*P(15, 6, 20, 11), **o)
        c.create_arc(*P(15, 15, 24, 27), start=0, extent=180, style="arc", outline=color, width=w)
    elif kind == "sections":
        c.create_polygon(*P(3, 6, 9, 6, 11, 8.5, 21, 8.5, 21, 19, 3, 19), fill="", **o)
    elif kind == "record":
        c.create_rectangle(*P(3.5, 5, 20.5, 20.5), **o)
        c.create_line(*P(3.5, 10, 20.5, 10), **ln)
        c.create_line(*P(8, 3, 8, 7), **ln)
        c.create_line(*P(16, 3, 16, 7), **ln)
        c.create_line(*P(9, 15, 11, 17, 15, 13), **ln)
    elif kind == "records":
        c.create_polygon(*P(6, 3.5, 15, 3.5, 19, 7.5, 19, 20.5, 6, 20.5), fill="", **o)
        c.create_line(*P(9, 12, 16, 12), **ln)
        c.create_line(*P(9, 16, 16, 16), **ln)
    elif kind == "logout":
        c.create_line(*P(14, 4, 19, 4, 19, 20, 14, 20), **ln)
        c.create_line(*P(5, 12, 15, 12), **ln)
        c.create_line(*P(9, 8, 5, 12, 9, 16), **ln)
    elif kind == "cap":
        c.create_polygon(*P(2, 9, 12, 4, 22, 9, 12, 14), fill="", **o)
        c.create_line(*P(6, 12, 6, 16, 12, 19, 18, 16, 18, 12), **ln)


def _mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_forest(c, w, h):
    """Photo-style forest scene: sky gradient, sun glow, mist and layered pines."""
    import random
    rnd = random.Random(7)
    # sky gradient (deep forest -> sunlit green)
    top, mid, low = "#07180F", "#14402A", "#3F8A58"

    def sky(y):
        t = y / h
        return _mix(top, mid, t / 0.55) if t < 0.55 else _mix(mid, low, (t - 0.55) / 0.45)

    for y in range(0, h, 2):
        c.create_rectangle(0, y, w, y + 2, fill=sky(y), outline="")
    # soft sun glow: eased falloff that blends into the sky (no hard edge)
    cx, cy = int(w * 0.66), int(h * 0.64)
    steps, step_px = 60, max(2, px(4))
    for i in range(steps, 0, -1):
        t = 1 - i / steps
        r = i * step_px
        c.create_oval(cx - r, cy - r, cx + r, cy + r,
                      fill=_mix(sky(cy), "#A8D9A0", (t ** 2) * 0.75), outline="")
    # tree layers: far (hazy, light) -> near (dark, crisp)
    layers = [("#4F9468", 0.70, 46, 0.16), ("#2F7448", 0.76, 56, 0.20),
              ("#1D5A36", 0.83, 68, 0.25), ("#103D24", 0.91, 82, 0.31), ("#082514", 1.00, 98, 0.38)]
    for col, base, tw, th in layers:
        base_y = int(h * base)
        c.create_rectangle(0, base_y, w, h, fill=col, outline="")
        x = -px(tw) // 2
        while x < w + px(tw):
            tree_w = px(tw) * rnd.uniform(0.75, 1.15)
            tree_h = h * th * rnd.uniform(0.75, 1.15)
            tiers = 5
            for k in range(tiers):                        # stacked pine tiers
                ty = base_y - tree_h + k * tree_h / (tiers + 0.6)
                tw_k = tree_w * (0.35 + 0.65 * (k + 1) / tiers)
                c.create_polygon(x, ty + tree_h / tiers * 1.5, x - tw_k / 2, ty + tree_h / tiers * 1.5,
                                 x, ty, x + tw_k / 2, ty + tree_h / tiers * 1.5,
                                 fill=_mix(col, "#000000", 0.10 + 0.04 * k / tiers), outline="")
            c.create_rectangle(x - px(3), base_y - px(2), x + px(3), base_y + px(10), fill="#2B1B10", outline="")
            x += tree_w * rnd.uniform(0.55, 0.85)


class AttendanceApp:
    def __init__(self, root):
        self.root = root
        global SCALE
        SCALE = max(1.0, self.root.winfo_fpixels("1i") / 96)
        self.root.tk.call("tk", "scaling", self.root.winfo_fpixels("1i") / 72)
        self.root.title("Student Attendance System")
        w = min(px(1280), int(self.root.winfo_screenwidth() * 0.94))
        h = min(px(800), int(self.root.winfo_screenheight() * 0.90))
        self.root.geometry(f"{w}x{h}+{max(0, (self.root.winfo_screenwidth() - w) // 2)}+{max(0, (self.root.winfo_screenheight() - h) // 3)}")
        self.root.minsize(min(px(1050), w), min(px(680), h))
        self.root.configure(bg=BG)
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 10))
        self.db = Database()
        self.setup_styles()
        self.show_login()

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------
    def setup_styles(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame", background=BG)
        s.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))

        # Buttons: primary (blue), secondary (outlined), danger (red outline)
        s.configure("TButton", font=(FONT, 10, "bold"), padding=(px(14), px(10)), background=ACCENT,
                    foreground=WHITE, borderwidth=0, lightcolor=ACCENT, darkcolor=ACCENT,
                    focuscolor=ACCENT, focusthickness=0)
        s.map("TButton", background=[("active", ACCENT_DARK), ("disabled", "#A9BBAD")],
              lightcolor=[("active", ACCENT_DARK)], darkcolor=[("active", ACCENT_DARK)])
        s.configure("Secondary.TButton", background=WHITE, foreground=TEXT, borderwidth=1,
                    bordercolor=FIELD_BORDER, lightcolor=WHITE, darkcolor=WHITE, focuscolor=WHITE)
        s.map("Secondary.TButton", background=[("active", BG)],
              lightcolor=[("active", BG)], darkcolor=[("active", BG)])
        s.configure("Danger.TButton", background=WHITE, foreground=RED, borderwidth=1,
                    bordercolor="#F0C4C0", lightcolor=WHITE, darkcolor=WHITE, focuscolor=WHITE)
        s.map("Danger.TButton", background=[("active", RED_SOFT)],
              lightcolor=[("active", RED_SOFT)], darkcolor=[("active", RED_SOFT)])

        # Tables
        s.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=TEXT,
                    rowheight=px(40), borderwidth=0, font=(FONT, 10))
        s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
        s.configure("Treeview.Heading", background=BG, foreground=MUTED, font=(FONT, 9, "bold"),
                    padding=(px(12), px(10)), relief="flat", borderwidth=0)
        s.map("Treeview.Heading", background=[("active", BG)])
        s.map("Treeview", background=[("selected", ACCENT_SOFT)], foreground=[("selected", TEXT)])

        # Inputs
        s.configure("TEntry", padding=px(9), fieldbackground=WHITE, bordercolor=FIELD_BORDER,
                    lightcolor=FIELD_BORDER, darkcolor=FIELD_BORDER, borderwidth=1)
        s.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
              darkcolor=[("focus", ACCENT)])
        s.configure("TCombobox", padding=px(8), fieldbackground=WHITE, bordercolor=FIELD_BORDER,
                    lightcolor=FIELD_BORDER, darkcolor=FIELD_BORDER, arrowcolor=MUTED,
                    background=WHITE, borderwidth=1)
        s.map("TCombobox", fieldbackground=[("readonly", WHITE)], bordercolor=[("focus", ACCENT)],
              lightcolor=[("focus", ACCENT)], darkcolor=[("focus", ACCENT)])
        s.configure("Card.TRadiobutton", background=WHITE, foreground=TEXT, font=(FONT, 10))
        s.map("Card.TRadiobutton", background=[("active", WHITE)])
        s.configure("Vertical.TScrollbar", background=BORDER, troughcolor=WHITE, bordercolor=WHITE,
                    arrowcolor=MUTED, lightcolor=BORDER, darkcolor=BORDER)

    # ------------------------------------------------------------------
    # Reusable UI pieces
    # ------------------------------------------------------------------
    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def card(self, parent):
        return tk.Frame(parent, bg=WHITE, highlightbackground=BORDER, highlightcolor=BORDER,
                        highlightthickness=1)

    def icon_chip(self, parent, kind, fg, bg, size=40):
        size = px(size)
        chip = tk.Frame(parent, bg=bg, width=size, height=size)
        chip.pack_propagate(False)
        s = int(size * 0.55)
        cv = tk.Canvas(chip, width=s, height=s, bg=bg, highlightthickness=0)
        cv.place(relx=0.5, rely=0.5, anchor="center")
        draw_icon(cv, kind, fg, s)
        return chip

    def nav_item(self, parent, kind, text, command, active):
        bg = ACCENT if active else INK
        row = tk.Frame(parent, bg=bg, cursor="hand2")
        row.pack(fill="x", padx=14, pady=2)
        cv = tk.Canvas(row, width=px(22), height=px(22), bg=bg, highlightthickness=0)
        cv.pack(side="left", padx=(14, 10), pady=11)
        draw_icon(cv, kind, WHITE if active else SIDE_TEXT, px(22))
        lb = tk.Label(row, text=text, bg=bg, fg=WHITE if active else SIDE_TEXT,
                      font=(FONT, 10, "bold"), anchor="w")
        lb.pack(side="left", fill="x", expand=True)
        parts = (row, cv, lb)

        def paint(color):
            for w in parts:
                w.configure(bg=color)

        for w in parts:
            w.bind("<Button-1>", lambda e: command())
            if not active:
                w.bind("<Enter>", lambda e: paint(SIDE_HOVER))
                w.bind("<Leave>", lambda e: paint(INK))

    def page_shell(self, title, subtitle, active):
        """Sidebar + page header. Returns (body, header)."""
        self.clear_window()
        self.root.configure(bg=BG)
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=INK, width=px(240))
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg=INK)
        brand.pack(fill="x", padx=22, pady=(26, 24))
        logo = self.icon_chip(brand, "cap", WHITE, ACCENT, 38)
        logo.pack(side="left")
        tk.Label(brand, text="Student\nAttendance", bg=INK, fg=WHITE, justify="left",
                 font=(FONT, 11, "bold")).pack(side="left", padx=12)

        nav = [("dash", "Dashboard", self.show_dashboard),
               ("students", "Manage Students", self.show_students),
               ("sections", "Manage Sections", self.show_sections),
               ("record", "Record Attendance", self.show_attendance_form),
               ("records", "Attendance Records", self.show_records)]
        for kind, label, command in nav:
            self.nav_item(sidebar, kind, label, command, active == label)

        tk.Frame(sidebar, bg=INK).pack(fill="both", expand=True)
        self.nav_item(sidebar, "logout", "Logout", self.logout, False)
        tk.Frame(sidebar, bg=INK, height=16).pack()

        main = tk.Frame(shell, bg=BG)
        main.pack(side="left", fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x", padx=32, pady=(28, 0))
        titles = tk.Frame(header, bg=BG)
        titles.pack(side="left")
        tk.Label(titles, text=title, bg=BG, fg=INK, font=(FONT, 22, "bold")).pack(anchor="w")
        tk.Label(titles, text=subtitle, bg=BG, fg=MUTED, font=(FONT, 10)).pack(anchor="w")
        body = tk.Frame(main, bg=BG)
        body.pack(fill="both", expand=True, padx=32, pady=(20, 28))
        return body, header

    def form_card(self, parent, title, width=300):
        outer = self.card(parent)
        outer.configure(width=px(width))
        outer.pack_propagate(False)
        inner = tk.Frame(outer, bg=WHITE)
        inner.pack(fill="both", expand=True, padx=20, pady=20)
        tk.Label(inner, text=title, bg=WHITE, fg=INK, font=(FONT, 12, "bold")).pack(anchor="w", pady=(0, 14))
        return outer, inner

    def form_field(self, parent, label, bg=WHITE, show=None):
        tk.Label(parent, text=label, bg=bg, fg=MUTED, font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 4))
        entry = ttk.Entry(parent, font=(FONT, 10), show=show)
        entry.pack(fill="x", pady=(0, 12))
        return entry

    def form_combo(self, parent, label, values=()):
        tk.Label(parent, text=label, bg=WHITE, fg=MUTED, font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 4))
        combo = ttk.Combobox(parent, state="readonly", values=list(values), font=(FONT, 10))
        combo.pack(fill="x", pady=(0, 12))
        return combo

    def form_buttons(self, parent, add, update, delete, clear):
        row = tk.Frame(parent, bg=WHITE)
        row.pack(fill="x", pady=(6, 0))
        for i in range(3):
            row.columnconfigure(i, weight=1, uniform="b")
        ttk.Button(row, text="Add", command=add).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(row, text="Update", style="Secondary.TButton", command=update).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Button(row, text="Delete", style="Danger.TButton", command=delete).grid(row=0, column=2, sticky="ew", padx=(4, 0))
        ttk.Button(parent, text="Clear form", style="Secondary.TButton", command=clear).pack(fill="x", pady=(8, 0))

    def search_bar(self, header, search_cmd, show_all_cmd, width=26):
        box = tk.Frame(header, bg=BG)
        box.pack(side="right")
        entry = ttk.Entry(box, width=width, font=(FONT, 10))
        entry.pack(side="left", padx=(0, 8))
        ttk.Button(box, text="Search", command=search_cmd).pack(side="left")
        ttk.Button(box, text="Show all", style="Secondary.TButton", command=show_all_cmd).pack(side="left", padx=(8, 0))
        return entry

    def make_tree(self, parent, columns, height=12, hide_first=False):
        wrap = self.card(parent)
        wrap.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrap, columns=columns, show="headings", height=height, selectmode="browse")
        for col in columns:
            tree.heading(col, text=col, anchor="w")
            tree.column(col, width=px(max(110, int(700 / len(columns)))), anchor="w", stretch=True)
        if hide_first:
            tree["displaycolumns"] = columns[1:]
        yscroll = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=yscroll.set)
        tree.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        yscroll.pack(side="right", fill="y", pady=1)
        tree.tag_configure("Present", foreground=GREEN)
        tree.tag_configure("Absent", foreground=RED)
        tree.tag_configure("Late", foreground=AMBER)
        return tree

    def fill_attendance(self, tree, rows):
        tree.delete(*tree.get_children())
        for r in rows:
            tree.insert("", "end", values=(r[0], r[1], r[2], "● " + r[3], r[4]), tags=(r[3],))

    # ------------------------------------------------------------------
    # Login
    # ------------------------------------------------------------------
    def show_login(self):
        self.clear_window()
        self.root.configure(bg=BG)

        left = tk.Frame(self.root, bg=INK, width=px(460))
        left.pack(side="left", fill="y")
        left.pack_propagate(False)
        scene = tk.Canvas(left, bg=INK, highlightthickness=0)
        scene.pack(fill="both", expand=True)
        chip = self.icon_chip(scene, "cap", WHITE, ACCENT, 64)

        def paint(event=None):
            w, h = scene.winfo_width(), scene.winfo_height()
            if w < 10 or h < 10:
                return
            scene.delete("all")
            draw_forest(scene, w, h)
            x = px(48)
            scene.create_window(x, int(h * 0.26), window=chip, anchor="nw")
            scene.create_text(x, int(h * 0.26) + px(64) + px(24), anchor="nw", fill=WHITE,
                              font=(FONT, 26, "bold"), text="Student Attendance\nSystem")
            scene.create_text(x, int(h * 0.26) + px(64) + px(120), anchor="nw", fill=SIDE_TEXT,
                              font=(FONT, 11), text="Record, review and report attendance\nfor every section.")

        scene.bind("<Configure>", paint)

        right = tk.Frame(self.root, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        form = tk.Frame(right, bg=BG)
        form.place(relx=0.5, rely=0.5, anchor="center", width=px(360))
        tk.Label(form, text="Welcome back", bg=BG, fg=INK, font=(FONT, 24, "bold")).pack(anchor="w")
        tk.Label(form, text="Teacher login", bg=BG, fg=MUTED, font=(FONT, 11)).pack(anchor="w", pady=(2, 24))
        self.username_entry = self.form_field(form, "Username", bg=BG)
        self.password_entry = self.form_field(form, "Password", bg=BG, show="•")
        ttk.Button(form, text="Login", command=self.login).pack(fill="x", ipady=4, pady=(8, 0))

        self.username_entry.focus()
        self.root.bind("<Return>", lambda event: self.login())

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Invalid Input", "Username and password are required.")
        elif self.db.login(username, password):
            self.root.unbind("<Return>")
            self.show_dashboard()
        else:
            messagebox.showerror("Login Failed", "Incorrect username or password.")

    def logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            self.show_login()

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------
    def stat_card(self, parent, label, value, kind, fg, soft):
        c = self.card(parent)
        inner = tk.Frame(c, bg=WHITE)
        inner.pack(fill="both", expand=True, padx=20, pady=18)
        self.icon_chip(inner, kind, fg, soft, 38).pack(anchor="w")
        tk.Label(inner, text=str(value), bg=WHITE, fg=INK, font=(FONT, 28, "bold")).pack(anchor="w", pady=(12, 0))
        tk.Label(inner, text=label, bg=WHITE, fg=MUTED, font=(FONT, 10)).pack(anchor="w")
        return c

    def action_card(self, parent, kind, text, command):
        c = self.card(parent)
        c.configure(cursor="hand2")
        inner = tk.Frame(c, bg=WHITE)
        inner.pack(fill="both", expand=True, padx=16, pady=16)
        self.icon_chip(inner, kind, ACCENT, ACCENT_SOFT, 36).pack(side="left")
        tk.Label(inner, text=text, bg=WHITE, fg=INK, font=(FONT, 10, "bold")).pack(side="left", padx=12)

        def bind_all(w):
            w.bind("<Button-1>", lambda e: command())
            for child in w.winfo_children():
                bind_all(child)

        bind_all(c)
        return c

    def show_dashboard(self):
        body, _ = self.page_shell("Dashboard", date.today().strftime("%A, %B %d, %Y"), "Dashboard")
        total, present, absent, records = self.db.dashboard_counts()

        stats = tk.Frame(body, bg=BG)
        stats.pack(fill="x")
        spec = [("Total Students", total, "students", ACCENT, ACCENT_SOFT),
                ("Present Today", present, "record", GREEN, GREEN_SOFT),
                ("Absent Today", absent, "students", RED, RED_SOFT),
                ("Attendance Records", records, "records", PURPLE, PURPLE_SOFT)]
        for i, (label, value, kind, fg, soft) in enumerate(spec):
            self.stat_card(stats, label, value, kind, fg, soft).grid(
                row=0, column=i, sticky="nsew", padx=(0, 16 if i < 3 else 0))
            stats.columnconfigure(i, weight=1, uniform="stat")

        rate = min(100, round(present / total * 100)) if total else 0
        rate_card = self.card(body)
        rate_card.pack(fill="x", pady=(16, 0))
        top = tk.Frame(rate_card, bg=WHITE)
        top.pack(fill="x", padx=20, pady=(16, 8))
        tk.Label(top, text="Today’s attendance", bg=WHITE, fg=INK, font=(FONT, 11, "bold")).pack(side="left")
        tk.Label(top, text=f"{rate}%", bg=WHITE, fg=INK, font=(FONT, 11, "bold")).pack(side="right")
        bar = tk.Canvas(rate_card, height=px(10), bg=WHITE, highlightthickness=0)
        bar.pack(fill="x", padx=20, pady=(0, 20))

        def draw_bar(event=None, bar=bar, rate=rate):
            bar.delete("all")
            w = bar.winfo_width()
            h = px(10)
            bar.create_rectangle(0, 0, w, h, fill="#E3ECE5", outline="")
            bar.create_rectangle(0, 0, w * rate / 100, h, fill=ACCENT, outline="")

        bar.bind("<Configure>", draw_bar)

        tk.Label(body, text="Quick actions", bg=BG, fg=INK, font=(FONT, 12, "bold")).pack(anchor="w", pady=(24, 10))
        actions = tk.Frame(body, bg=BG)
        actions.pack(fill="x")
        items = [("students", "Manage Students", self.show_students),
                 ("sections", "Manage Sections", self.show_sections),
                 ("record", "Record Attendance", self.show_attendance_form),
                 ("records", "Attendance Records", self.show_records)]
        for i, (kind, label, command) in enumerate(items):
            self.action_card(actions, kind, label, command).grid(
                row=0, column=i, sticky="nsew", padx=(0, 16 if i < 3 else 0))
            actions.columnconfigure(i, weight=1, uniform="act")

    # ------------------------------------------------------------------
    # Sections
    # ------------------------------------------------------------------
    def show_sections(self):
        body, header = self.page_shell("Manage Sections", "Create and organise class sections", "Manage Sections")
        self.section_search = self.search_bar(header, self.search_sections, self.refresh_sections)

        outer, form = self.form_card(body, "Section information")
        outer.pack(side="right", fill="y", padx=(20, 0))
        self.section_entries = {}
        for label in ["Section Name", "Course", "Year Level"]:
            self.section_entries[label] = self.form_field(form, label)
        self.form_buttons(form, self.add_section, self.update_section, self.delete_section,
                          self.clear_section_fields)

        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        self.section_tree = self.make_tree(left, ("Section ID", "Section Name", "Course", "Year Level"),
                                           11, hide_first=True)
        self.section_tree.bind("<<TreeviewSelect>>", self.select_section)
        self.refresh_sections()

    def section_values(self):
        values = {key: entry.get().strip() for key, entry in self.section_entries.items()}
        if any(not value for value in values.values()):
            messagebox.showerror("Invalid Input", "All section fields are required.")
            return None
        return values

    def add_section(self):
        values = self.section_values()
        if not values: return
        try:
            self.db.add_section(values["Section Name"], values["Course"], values["Year Level"])
            self.refresh_sections(); self.clear_section_fields()
            messagebox.showinfo("Success", "Section added successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Section", "That section name already exists.")

    def update_section(self):
        selected = self.section_tree.selection()
        values = self.section_values()
        if not selected:
            messagebox.showerror("Select Section", "Select a section from the table first."); return
        if not values: return
        section_id = self.section_tree.item(selected[0], "values")[0]
        try:
            self.db.update_section(section_id, values["Section Name"], values["Course"], values["Year Level"])
            self.refresh_sections(); messagebox.showinfo("Success", "Section updated successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Section", "That section name already exists.")

    def delete_section(self):
        selected = self.section_tree.selection()
        if not selected:
            messagebox.showerror("Select Section", "Select a section first."); return
        section_id, name = self.section_tree.item(selected[0], "values")[:2]
        if messagebox.askyesno("Confirm Delete", f"Delete {name}? Assigned students will become Unassigned."):
            self.db.delete_section(section_id); self.refresh_sections(); self.clear_section_fields()

    def select_section(self, event=None):
        selected = self.section_tree.selection()
        if selected:
            row = self.section_tree.item(selected[0], "values")
            for key, value in zip(["Section Name", "Course", "Year Level"], row[1:]):
                self.section_entries[key].delete(0, tk.END); self.section_entries[key].insert(0, value)

    def clear_section_fields(self):
        for entry in self.section_entries.values(): entry.delete(0, tk.END)

    def refresh_sections(self):
        self.section_tree.delete(*self.section_tree.get_children())
        for row in self.db.get_sections(): self.section_tree.insert("", "end", values=row)

    def search_sections(self):
        keyword = self.section_search.get().strip()
        if not keyword:
            messagebox.showerror("Search", "Enter a section name, course, or year level."); return
        self.section_tree.delete(*self.section_tree.get_children())
        for row in self.db.search_sections(keyword): self.section_tree.insert("", "end", values=row)

    # ------------------------------------------------------------------
    # Students
    # ------------------------------------------------------------------
    def show_students(self):
        body, header = self.page_shell("Manage Students", "Add, update and search student records", "Manage Students")
        self.student_search_entry = self.search_bar(header, self.search_students, self.refresh_students)

        outer, form = self.form_card(body, "Student information")
        outer.pack(side="right", fill="y", padx=(20, 0))
        self.student_entries = {}
        for label in ["Student ID", "Full Name", "Course", "Year Level"]:
            self.student_entries[label] = self.form_field(form, label)
        self.student_section_combo = self.form_combo(form, "Section")
        self.form_buttons(form, self.add_student, self.update_student, self.delete_student,
                          self.clear_student_fields)

        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        self.student_tree = self.make_tree(left, ("Student ID", "Name", "Course", "Year", "Section"), 10)
        self.student_tree.bind("<<TreeviewSelect>>", self.select_student)
        self.refresh_students()

    def update_section_combo(self):
        self.section_rows = self.db.get_sections()
        self.student_section_combo["values"] = [f"{r[1]} | {r[2]} | {r[3]}" for r in self.section_rows]
        if self.section_rows: self.student_section_combo.current(0)
        else: self.student_section_combo.set("")

    def get_selected_section_id(self):
        index = self.student_section_combo.current()
        return self.section_rows[index][0] if 0 <= index < len(self.section_rows) else None

    def student_values(self):
        values = {key: entry.get().strip() for key, entry in self.student_entries.items()}
        section_id = self.get_selected_section_id()
        if any(not value for value in values.values()) or section_id is None:
            messagebox.showerror("Invalid Input", "Complete all fields and create/select a section."); return None
        values["section_id"] = section_id
        return values

    def add_student(self):
        values = self.student_values()
        if not values: return
        student = Student(values["Student ID"], values["Full Name"], values["Course"], values["Year Level"], values["section_id"])
        try:
            self.db.add_student(student); self.refresh_students(); self.clear_student_fields()
            messagebox.showinfo("Success", "Student added successfully.")
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Student ID", "This Student ID already exists.")

    def update_student(self):
        values = self.student_values()
        if not values: return
        student = Student(values["Student ID"], values["Full Name"], values["Course"], values["Year Level"], values["section_id"])
        if not any(row[0] == student.student_id for row in self.db.get_students()):
            messagebox.showerror("Not Found", "Student ID was not found."); return
        self.db.update_student(student); self.refresh_students()
        messagebox.showinfo("Success", "Student information updated.")

    def delete_student(self):
        sid = self.student_entries["Student ID"].get().strip()
        if not sid or not any(row[0] == sid for row in self.db.get_students()):
            messagebox.showerror("Not Found", "Enter a valid Student ID first."); return
        if messagebox.askyesno("Confirm Delete", "Delete this student and their attendance records?"):
            self.db.delete_student(sid); self.refresh_students(); self.clear_student_fields()
            messagebox.showinfo("Success", "Student deleted successfully.")

    def clear_student_fields(self):
        for entry in self.student_entries.values(): entry.delete(0, tk.END)
        if self.section_rows: self.student_section_combo.current(0)
        else: self.student_section_combo.set("")

    def select_student(self, event=None):
        selected = self.student_tree.selection()
        if not selected: return
        row = self.student_tree.item(selected[0], "values")
        for key, value in zip(["Student ID", "Full Name", "Course", "Year Level"], row[:4]):
            self.student_entries[key].delete(0, tk.END); self.student_entries[key].insert(0, value)
        for i, section in enumerate(self.section_rows):
            if section[1] == row[4]: self.student_section_combo.current(i); break

    def refresh_students(self):
        self.update_section_combo()
        self.student_tree.delete(*self.student_tree.get_children())
        for row in self.db.get_students(): self.student_tree.insert("", "end", values=row)

    def search_students(self):
        keyword = self.student_search_entry.get().strip()
        if not keyword:
            messagebox.showerror("Search", "Enter a search term."); return
        self.student_tree.delete(*self.student_tree.get_children())
        for row in self.db.search_students(keyword): self.student_tree.insert("", "end", values=row)

    # ------------------------------------------------------------------
    # Record attendance
    # ------------------------------------------------------------------
    def show_attendance_form(self):
        body, _ = self.page_shell("Record Attendance", "Log who is present, absent or late", "Record Attendance")

        outer, form = self.form_card(body, "New record", width=330)
        outer.pack(side="left", fill="y", padx=(0, 20))
        self.att_section_rows = self.db.get_sections()
        self.att_section_combo = self.form_combo(form, "Section", [r[1] for r in self.att_section_rows])
        if self.att_section_rows: self.att_section_combo.current(0)
        self.att_id_entry = self.form_field(form, "Student ID")
        self.att_date_entry = self.form_field(form, "Attendance date (YYYY-MM-DD)")
        self.att_date_entry.insert(0, date.today().isoformat())

        tk.Label(form, text="Status", bg=WHITE, fg=MUTED, font=(FONT, 9, "bold")).pack(anchor="w", pady=(0, 4))
        radios = tk.Frame(form, bg=WHITE)
        radios.pack(fill="x", pady=(0, 16))
        self.att_status_var = tk.StringVar(value="Present")
        for text in ("Present", "Absent", "Late"):
            ttk.Radiobutton(radios, text=text, value=text, variable=self.att_status_var,
                            style="Card.TRadiobutton").pack(side="left", padx=(0, 14))

        ttk.Button(form, text="Save attendance", command=self.save_attendance).pack(fill="x", ipady=4)
        tk.Label(form, text="Select the section first. The Student ID must belong to that section.",
                 bg=WHITE, fg=MUTED, font=(FONT, 9), wraplength=px(260), justify="left").pack(anchor="w", pady=(14, 0))

        right = tk.Frame(body, bg=BG)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="Recent records", bg=BG, fg=INK, font=(FONT, 12, "bold")).pack(anchor="w", pady=(0, 10))
        self.att_recent_tree = self.make_tree(right, ("Student ID", "Student Name", "Date", "Status", "Section"), 7)
        self.refresh_recent_attendance()

    def save_attendance(self):
        sid = self.att_id_entry.get().strip()
        att_date = self.att_date_entry.get().strip()
        status = self.att_status_var.get().strip()
        sec_index = self.att_section_combo.current()
        if not sid or not att_date or not status or sec_index < 0:
            messagebox.showerror("Invalid Input", "Select a section and complete all fields."); return
        try:
            parsed = date.fromisoformat(att_date)
        except ValueError:
            messagebox.showerror("Invalid Date", "Use YYYY-MM-DD format."); return
        if parsed > date.today():
            messagebox.showerror("Invalid Date", "Future attendance dates are not allowed."); return
        section_id = self.att_section_rows[sec_index][0]
        if self.db.get_student_section_id(sid) != section_id:
            messagebox.showerror("Student Not Found", "This Student ID is not registered under the selected section."); return
        try:
            self.db.save_attendance(Attendance(sid, att_date, status))
            messagebox.showinfo("Success", "Attendance successfully recorded!")
            self.att_id_entry.delete(0, tk.END)
            self.refresh_recent_attendance()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate Attendance", "Attendance for this student on this date already exists.")

    def refresh_recent_attendance(self):
        self.fill_attendance(self.att_recent_tree, self.db.get_attendance()[:30])

    # ------------------------------------------------------------------
    # Attendance records
    # ------------------------------------------------------------------
    def show_records(self):
        body, _ = self.page_shell("Attendance Records", "Search and filter every attendance entry", "Attendance Records")

        bar = self.card(body)
        bar.pack(fill="x", pady=(0, 14))
        row = tk.Frame(bar, bg=WHITE)
        row.pack(fill="x", padx=16, pady=12)
        tk.Label(row, text="Search", bg=WHITE, fg=MUTED, font=(FONT, 9, "bold")).pack(side="left", padx=(0, 8))
        self.record_search_entry = ttk.Entry(row, width=30, font=(FONT, 10))
        self.record_search_entry.pack(side="left")
        ttk.Button(row, text="Search", command=self.search_records).pack(side="left", padx=8)
        tk.Label(row, text="Section", bg=WHITE, fg=MUTED, font=(FONT, 9, "bold")).pack(side="left", padx=(16, 8))
        self.record_section_rows = self.db.get_sections()
        self.record_section_combo = ttk.Combobox(row, state="readonly", width=20, font=(FONT, 10))
        self.record_section_combo["values"] = ["All Sections"] + [r[1] for r in self.record_section_rows]
        self.record_section_combo.current(0)
        self.record_section_combo.pack(side="left")
        self.record_section_combo.bind("<<ComboboxSelected>>", lambda event: self.refresh_records())
        ttk.Button(row, text="View all", style="Secondary.TButton", command=self.refresh_records).pack(side="left", padx=8)

        self.record_tree = self.make_tree(body, ("Student ID", "Student Name", "Attendance Date", "Status", "Section"), 16)
        self.refresh_records()

    def get_record_section_id(self):
        index = self.record_section_combo.current()
        return self.record_section_rows[index - 1][0] if index > 0 else None

    def refresh_records(self):
        self.fill_attendance(self.record_tree, self.db.get_attendance(self.get_record_section_id()))

    def search_records(self):
        keyword = self.record_search_entry.get().strip()
        if not keyword:
            messagebox.showerror("Search", "Enter a student, date, status, or section."); return
        self.fill_attendance(self.record_tree, self.db.search_attendance(keyword, self.get_record_section_id()))

    def on_close(self):
        self.db.close()
        self.root.destroy()