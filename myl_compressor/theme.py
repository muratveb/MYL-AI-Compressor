import tkinter as tk
from tkinter import ttk

DARK = dict(bg="#0a1020", card="#142034", field="#0d1728", line="#30415a",
            text="#ecf4ff", muted="#afc0d7", accent="#68e7bf", hover="#a0f5d9",
            ink="#102921", hero="#10263d", end="#184348", grid="#2b575c",
            selected="#254957", ok="#72efd1", warn="#ffd291", error="#ffacb8")
LIGHT = dict(bg="#eaf0f8", card="#ffffff", field="#f0f5fb", line="#c9d7e7",
             text="#16263b", muted="#47617a", accent="#087863", hover="#09614f",
             ink="#ffffff", hero="#e2edfc", end="#d3f5e9", grid="#b4ded6",
             selected="#d7ede9", ok="#166e56", warn="#865618", error="#a32b49")


def apply(root, tree, dark):
    p = DARK if dark else LIGHT
    root.configure(bg=p["bg"])
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=p["bg"], foreground=p["text"], font=("TkDefaultFont", 10))
    s.configure("Card.TFrame", background=p["card"])
    s.configure("Hero.TFrame", background=p["end"])
    s.configure("Muted.TLabel", foreground=p["muted"])
    s.configure("Muted.Card.TLabel", foreground=p["muted"], background=p["card"])
    s.configure("Heading.Card.TLabel", background=p["card"], font=("TkDefaultFont", 12, "bold"))
    s.configure("Accent.Card.TLabel", background=p["card"], foreground=p["accent"],
                font=("TkDefaultFont", 12, "bold"))
    s.configure("Empty.TLabel", background=p["field"], foreground=p["muted"],
                font=("TkDefaultFont", 12), padding=10)
    s.configure("TButton", padding=(10, 6), background=p["field"], bordercolor=p["line"],
                lightcolor=p["field"], darkcolor=p["field"], focuscolor=p["accent"])
    s.map("TButton", background=[("active", p["selected"]), ("disabled", p["card"])],
          foreground=[("disabled", p["muted"])])
    s.configure("Hero.TButton", background=p["end"])
    s.configure("Accent.TButton", padding=(13, 7), background=p["accent"], foreground=p["ink"],
                bordercolor=p["accent"], lightcolor=p["accent"], darkcolor=p["accent"])
    s.map("Accent.TButton", background=[("disabled", p["card"]), ("active", p["hover"])],
          foreground=[("disabled", p["muted"]), ("!disabled", p["ink"])],
          bordercolor=[("disabled", p["line"])])
    s.configure("TCheckbutton", background=p["card"], indicatorcolor=p["field"], focusthickness=1)
    s.map("TCheckbutton", background=[("active", p["card"])],
          indicatorcolor=[("selected", p["accent"])])
    s.configure("Horizontal.TProgressbar", background=p["accent"], troughcolor=p["line"],
                lightcolor=p["accent"], darkcolor=p["accent"], bordercolor=p["line"])
    s.configure("Treeview", rowheight=32, background=p["card"], fieldbackground=p["field"],
                bordercolor=p["line"], lightcolor=p["line"], darkcolor=p["line"])
    s.configure("Treeview.Heading", background=p["field"], bordercolor=p["line"], relief="flat",
                lightcolor=p["field"], darkcolor=p["field"], font=("TkDefaultFont", 10, "bold"),
                padding=(7, 6))
    s.map("Treeview.Heading", background=[("active", p["field"])])
    s.map("Treeview", background=[("selected", p["selected"])], foreground=[("selected", p["text"])])
    s.configure("Vertical.TScrollbar", background=p["line"], troughcolor=p["field"],
                arrowcolor=p["text"], bordercolor=p["field"], lightcolor=p["line"], darkcolor=p["line"])
    for tag, color in (("ready", "ok"), ("warning", "warn"), ("error", "error"), ("pending", "muted")):
        tree.tag_configure(tag, foreground=p[color])
    return p


class ReductionSlider(tk.Canvas):
    def __init__(self, parent, value, command):
        super().__init__(parent, height=25, highlightthickness=0, bd=0, takefocus=True, cursor="hand2")
        self.value = value
        self.command = command
        self.colors = LIGHT
        self.hover = False
        self.enabled = True
        self.watch = value.trace_add("write", lambda *_args: self.draw())
        self.bind("<Configure>", self.draw)
        self.bind("<Destroy>", lambda _event: value.trace_remove("write", self.watch))
        self.bind("<FocusIn>", self.draw)
        self.bind("<FocusOut>", self.draw)
        self.bind("<Enter>", lambda _event: self.set_hover(True))
        self.bind("<Leave>", lambda _event: self.set_hover(False))
        self.bind("<Button-1>", self.point)
        self.bind("<B1-Motion>", self.point)
        for key, change in (("Left", -1), ("Right", 1), ("Down", -1), ("Up", 1),
                            ("Prior", 10), ("Next", -10), ("Home", -95), ("End", 95)):
            self.bind(f"<{key}>", lambda _event, step=change: self.set_value(self.value.get() + step))

    def apply(self, colors):
        self.colors = colors
        self.configure(background=colors["card"])
        self.draw()

    def state(self, flags):
        self.enabled = "disabled" not in flags
        self.configure(cursor="hand2" if self.enabled else "arrow", takefocus=self.enabled)
        self.draw()

    def set_hover(self, hover):
        self.hover = hover
        self.draw()

    def set_value(self, value):
        level = max(0, min(95, round(value)))
        if self.enabled and level != self.value.get():
            self.value.set(level)
            self.command(level)
        return "break"

    def point(self, event):
        if self.enabled:
            self.focus_set()
            self.set_value(95 * (event.x - 13) / max(1, self.winfo_width() - 26))

    def draw(self, _event=None):
        p = self.colors
        end = max(14, self.winfo_width() - 13)
        knob = 13 + (end - 13) * self.value.get() / 95
        self.delete("track")
        self.create_line(13, 12, end, 12, width=5, capstyle="round", fill=p["line"], tags="track")
        accent = p["accent"] if self.enabled else p["muted"]
        if knob > 13:
            self.create_line(13, 12, knob, 12, width=5, capstyle="round", fill=accent, tags="track")
        if self.enabled and (self.hover or self.focus_get() == self):
            self.create_oval(knob - 12, 0, knob + 12, 24, fill=p["selected"], outline="", tags="track")
        self.create_oval(knob - 8, 4, knob + 8, 20, fill=accent, outline="", tags="track")
        self.create_oval(knob - 3, 9, knob + 3, 15, fill=p["ink"], outline="", tags="track")


def draw_banner(canvas, window, colors, title):
    width = canvas.winfo_width()
    canvas.delete("art")
    start, end = (bytes.fromhex(colors[key][1:]) for key in ("hero", "end"))
    for x in range(0, width, 7):
        red, green, blue = (round(a + (b - a) * x / width) for a, b in zip(start, end))
        canvas.create_rectangle(x, 0, x + 7, 106, width=0,
                                fill=f"#{red:02x}{green:02x}{blue:02x}", tags="art")
    for radius in (28, 50, 72, 94):
        x, y = width - 195, 91
        canvas.create_oval(x-radius, y-radius, x+radius, y+radius,
                           outline=colors["grid"], tags="art")
    canvas.create_line(0, 105, width, 105, fill=colors["grid"], tags="art")
    canvas.create_text(23, 37, anchor="w", text=title, fill=colors["text"],
                       font=("TkDefaultFont", 23, "bold"), tags="art")
    canvas.create_text(24, 74, anchor="w", text="PDF ve görseller için çevrimdışı sıkıştırma",
                       fill=colors["muted"], font=("TkDefaultFont", 11), tags="art")
    canvas.create_text(width - 17, 76, anchor="e", text="< 1 MB", fill=colors["accent"],
                       font=("TkDefaultFont", 18, "bold"), tags="art")
    canvas.coords(window, width - 13, 10)
    canvas.tag_raise(window)
