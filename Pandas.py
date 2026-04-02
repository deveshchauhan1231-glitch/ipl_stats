import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd

pd.set_option("display.max_rows", None)
pd.set_option("display.max_columns", None)


# =========================
# LOGIC SECTION (UNCHANGED)
# =========================

def load_ipl_data(csv_path):
    return pd.read_csv(csv_path, low_memory=False)


def get_batting_stats(dataframe, player_name):
    player_df = dataframe[dataframe["batter"] == player_name]

    total_runs = player_df["runs_batter"].sum()
    highest_score = player_df.groupby("match_id")["runs_batter"].sum().max()
    innings = player_df["match_id"].nunique()

    not_outs = player_df.groupby("match_id")["wicket_kind"].apply(
        lambda series: not series.notna().any()
    ).sum()

    if innings == not_outs:
        batting_average = total_runs
    else:
        batting_average = total_runs / (innings - not_outs)

    balls_faced = len(player_df)
    strike_rate = round((total_runs * 100 / balls_faced), 2) if balls_faced != 0 else 0

    dot_balls = len(player_df[player_df["runs_total"] == 0])
    dot_ball_percentage = round(((dot_balls / balls_faced) * 100), 2) if balls_faced != 0 else 0

    return {
        "Player Name": player_name,
        "Total Runs": total_runs,
        "Highest Score": highest_score if pd.notna(highest_score) else 0,
        "Career Innings": innings,
        "Career Not Outs": not_outs,
        "Career Average": round(batting_average, 2) if pd.notna(batting_average) else 0,
        "Strike Rate": strike_rate,
        "Dot Ball Percentage": dot_ball_percentage,
    }


def get_bowling_stats(dataframe, player_name):
    player_df = dataframe[dataframe["bowler"] == player_name]

    total_wickets = player_df["wicket_kind"].notna().sum()

    # wickets per match
    wickets_per_match = player_df.groupby("match_id")["wicket_kind"] \
        .apply(lambda s: s.notna().sum())
    career_best_wickets = wickets_per_match.max()

    # runs conceded in the match where best figure was taken
    if pd.notna(career_best_wickets) and career_best_wickets > 0:
        best_match_id = wickets_per_match.idxmax()
        best_match_df = player_df[player_df["match_id"] == best_match_id]
        best_match_runs = best_match_df["runs_total"].sum()
        leg_byes_best = len(best_match_df[best_match_df["extra_type"] == "LEGBYES"])
        best_match_runs = best_match_runs - leg_byes_best
        career_best_figure = f"{int(career_best_wickets)}/{int(best_match_runs)}"
    else:
        career_best_figure = "0/0"

    runs_conceded = player_df["runs_total"].sum()
    leg_byes_count = len(player_df[player_df["extra_type"] == "LEGBYES"])
    runs_conceded = runs_conceded - leg_byes_count

    bowling_average = round(runs_conceded / total_wickets, 2) if total_wickets != 0 else 0

    deliveries = player_df["valid_ball"].sum()
    economy = round(runs_conceded / (deliveries // 6), 2) if deliveries >= 6 else 0

    return {
        "Career Wickets": int(total_wickets),
        "Career Best Figure": career_best_figure,
        "Bowling Average": bowling_average,
        "Career Economy": economy,
    }

def get_fielding_stats(dataframe, player_name):
    player_df = dataframe[dataframe["fielders"] == player_name]
    catches = len(player_df[player_df["wicket_kind"] == "CAUGHT"])

    return {
        "Catches In Career": catches,
    }


def get_full_player_stats(dataframe, player_name):
    batting_stats = get_batting_stats(dataframe, player_name)
    bowling_stats = get_bowling_stats(dataframe, player_name)
    fielding_stats = get_fielding_stats(dataframe, player_name)

    full_stats = {}
    full_stats.update(batting_stats)
    full_stats.update(bowling_stats)
    full_stats.update(fielding_stats)
    return full_stats


# =========================
# GUI SECTION (REDESIGNED)
# =========================

# ── Palette ──────────────────────────────────────────────────────────────────
BG          = "#0d1117"   # deep navy-black background
SURFACE     = "#161b22"   # card surface
SURFACE2    = "#1c2230"   # slightly lighter surface for inputs
BORDER      = "#2d3748"   # subtle border
ACCENT      = "#f97316"   # vivid orange accent (IPL energy)
ACCENT2     = "#fb923c"   # lighter orange for hover
TEXT_PRI    = "#f0f6fc"   # primary text
TEXT_SEC    = "#8b949e"   # secondary / muted text
TEXT_LABEL  = "#58a6ff"   # stat label colour (blue tint)
GREEN       = "#3fb950"   # positive indicator
RED         = "#f85149"   # negative indicator

FONT_HEAD   = ("Georgia", 22, "bold")
FONT_SUB    = ("Helvetica", 10)
FONT_LABEL  = ("Helvetica", 9, "bold")
FONT_VALUE  = ("Courier", 13, "bold")
FONT_ENTRY  = ("Helvetica", 11)
FONT_BTN    = ("Helvetica", 11, "bold")
FONT_SECTION= ("Helvetica", 9, "bold")

STAT_GROUPS = {
    "🏏  BATTING": [
        ("Total Runs",          "Total Runs"),
        ("Highest Score",       "Highest Score"),
        ("Innings",             "Career Innings"),
        ("Not Outs",            "Career Not Outs"),
        ("Average",             "Career Average"),
        ("Strike Rate",         "Strike Rate"),
        ("Dot Ball %",          "Dot Ball Percentage"),
    ],
    "🎳  BOWLING": [
        ("Wickets",             "Career Wickets"),
        ("Best Figure",         "Career Best Figure"),
        ("Bowling Avg",         "Bowling Average"),
        ("Economy",             "Career Economy"),
    ],
    "🧤  FIELDING": [
        ("Catches",             "Catches In Career"),
    ],
}


class IPLComparatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("IPL Player Comparator")
        self.root.geometry("1100x760")
        self.root.minsize(900, 680)
        self.root.configure(bg=BG)

        self.dataframe = None
        self.csv_path_var = tk.StringVar()
        self.player1_var  = tk.StringVar()
        self.player2_var  = tk.StringVar()

        self._stat_labels = [{}, {}]   # store label widgets for animation
        self._build_ui()

    # ── helpers ──────────────────────────────────────────────────────────────

    def _frame(self, parent, bg=BG, **kw):
        return tk.Frame(parent, bg=bg, **kw)

    def _label(self, parent, text, font, fg=TEXT_PRI, bg=BG, **kw):
        return tk.Label(parent, text=text, font=font, fg=fg, bg=bg, **kw)

    def _entry(self, parent, textvariable, width=30):
        e = tk.Entry(
            parent,
            textvariable=textvariable,
            width=width,
            font=FONT_ENTRY,
            bg=SURFACE2,
            fg=TEXT_PRI,
            insertbackground=ACCENT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
        )
        return e

    def _divider(self, parent, color=BORDER):
        return tk.Frame(parent, bg=color, height=1)

    # ── UI build ─────────────────────────────────────────────────────────────

    def _build_ui(self):
        outer = self._frame(self.root)
        outer.pack(fill="both", expand=True, padx=24, pady=20)

        self._build_header(outer)
        self._divider(outer, BORDER).pack(fill="x", pady=12)
        self._build_controls(outer)
        self._divider(outer, BORDER).pack(fill="x", pady=12)
        self._build_results(outer)

    def _build_header(self, parent):
        row = self._frame(parent)
        row.pack(fill="x")

        badge = tk.Label(
            row, text="IPL", font=("Georgia", 14, "bold"),
            fg=BG, bg=ACCENT, padx=10, pady=4,
        )
        badge.pack(side="left", anchor="center")

        title_col = self._frame(row)
        title_col.pack(side="left", padx=14)

        self._label(title_col, "Player Comparator", FONT_HEAD, fg=TEXT_PRI, bg=BG).pack(anchor="w")
        self._label(
            title_col,
            "Ball-by-ball career stats — batting · bowling · fielding",
            FONT_SUB, fg=TEXT_SEC, bg=BG,
        ).pack(anchor="w", pady=(2, 0))

    def _build_controls(self, parent):
        card = self._frame(parent, bg=SURFACE)
        card.pack(fill="x")
        card.configure(highlightthickness=1, highlightbackground=BORDER)

        inner = self._frame(card, bg=SURFACE)
        inner.pack(fill="x", padx=18, pady=16)

        # ── CSV row ───────────────────────────────────────────────────────
        self._label(inner, "DATA FILE", FONT_LABEL, fg=TEXT_SEC, bg=SURFACE).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 4)
        )
        csv_entry = self._entry(inner, self.csv_path_var, width=60)
        csv_entry.grid(row=1, column=0, columnspan=2, sticky="ew", padx=(0, 10), pady=(0, 14), ipady=7)

        browse_btn = self._make_btn(inner, "Browse…", self._browse_csv, secondary=True)
        browse_btn.grid(row=1, column=2, sticky="ew", padx=(0, 0), pady=(0, 14), ipady=4)

        self._divider(inner, BORDER).grid(row=2, column=0, columnspan=3, sticky="ew", pady=(0, 14))

        # ── Player name row ───────────────────────────────────────────────
        p1_col = self._frame(inner, bg=SURFACE)
        p1_col.grid(row=3, column=0, sticky="ew", padx=(0, 20))

        self._label(p1_col, "PLAYER 1", FONT_LABEL, fg=ACCENT, bg=SURFACE).pack(anchor="w", pady=(0, 4))
        self._entry(p1_col, self.player1_var, width=28).pack(fill="x", ipady=7)

        vs_label = self._label(inner, "VS", ("Georgia", 14, "bold"), fg=TEXT_SEC, bg=SURFACE)
        vs_label.grid(row=3, column=1, padx=10)

        p2_col = self._frame(inner, bg=SURFACE)
        p2_col.grid(row=3, column=2, sticky="ew")

        self._label(p2_col, "PLAYER 2", FONT_LABEL, fg=TEXT_LABEL, bg=SURFACE).pack(anchor="w", pady=(0, 4))
        self._entry(p2_col, self.player2_var, width=28).pack(fill="x", ipady=7)

        inner.columnconfigure(0, weight=3)
        inner.columnconfigure(1, weight=0)
        inner.columnconfigure(2, weight=3)

        # ── Compare button ────────────────────────────────────────────────
        btn_row = self._frame(inner, bg=SURFACE)
        btn_row.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(16, 0))

        self.compare_btn = self._make_btn(btn_row, "⚡  Compare Players", self._compare_players)
        self.compare_btn.pack(fill="x", ipady=8)

    def _make_btn(self, parent, text, command, secondary=False):
        bg     = SURFACE2  if secondary else ACCENT
        fg     = TEXT_SEC  if secondary else BG
        hover  = BORDER    if secondary else ACCENT2

        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=FONT_BTN,
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=fg,
            relief="flat",
            bd=0,
            cursor="hand2",
            padx=18,
        )
        btn.bind("<Enter>", lambda e: btn.configure(bg=hover))
        btn.bind("<Leave>", lambda e: btn.configure(bg=bg))
        return btn

    def _build_results(self, parent):
        row = self._frame(parent)
        row.pack(fill="both", expand=True)

        self.p1_panel = self._build_player_panel(row, "Player 1", ACCENT,     side="left")
        spacer = self._frame(row, bg=BG, width=14)
        spacer.pack(side="left")
        self.p2_panel = self._build_player_panel(row, "Player 2", TEXT_LABEL, side="left")

    def _build_player_panel(self, parent, title, accent_color, side):
        card = self._frame(parent, bg=SURFACE)
        card.pack(side=side, fill="both", expand=True)
        card.configure(highlightthickness=1, highlightbackground=BORDER)

        header = self._frame(card, bg=accent_color)
        header.pack(fill="x")
        self._label(header, f"  {title}  ", ("Helvetica", 11, "bold"), fg=BG, bg=accent_color).pack(
            side="left", pady=8
        )

        scroll_frame = self._frame(card, bg=SURFACE)
        scroll_frame.pack(fill="both", expand=True, padx=0, pady=0)

        canvas = tk.Canvas(scroll_frame, bg=SURFACE, highlightthickness=0, bd=0)
        scrollbar = tk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = self._frame(canvas, bg=SURFACE)
        window_id = canvas.create_window((0, 0), window=inner, anchor="nw")

        def _on_configure(e):
            canvas.configure(scrollregion=canvas.bbox("all"))
        def _on_resize(e):
            canvas.itemconfig(window_id, width=e.width)

        inner.bind("<Configure>", _on_configure)
        canvas.bind("<Configure>", _on_resize)

        # mousewheel scroll
        def _scroll(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _scroll)

        panel = {"inner": inner, "accent": accent_color, "labels": {}}

        for section, fields in STAT_GROUPS.items():
            sec_frame = self._frame(inner, bg=SURFACE)
            sec_frame.pack(fill="x", padx=16, pady=(14, 2))

            self._label(sec_frame, section, FONT_SECTION, fg=accent_color, bg=SURFACE).pack(anchor="w")
            self._divider(sec_frame, accent_color).pack(fill="x", pady=(3, 0))

            for display_name, key in fields:
                row_f = self._frame(inner, bg=SURFACE)
                row_f.pack(fill="x", padx=16, pady=2)

                self._label(row_f, display_name, FONT_LABEL, fg=TEXT_SEC, bg=SURFACE).pack(side="left")

                val_lbl = self._label(row_f, "—", FONT_VALUE, fg=TEXT_PRI, bg=SURFACE)
                val_lbl.pack(side="right")

                panel["labels"][key] = val_lbl

        return panel

    # ── actions ──────────────────────────────────────────────────────────────

    def _browse_csv(self):
        path = filedialog.askopenfilename(
            title="Select IPL CSV File",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        )
        if path:
            self.csv_path_var.set(path)

    def _compare_players(self):
        csv_path    = self.csv_path_var.get().strip()
        player1     = self.player1_var.get().strip()
        player2     = self.player2_var.get().strip()

        if not csv_path:
            messagebox.showerror("Missing File", "Please select the IPL CSV file.")
            return
        if not player1 or not player2:
            messagebox.showerror("Missing Player Name", "Please enter both player names.")
            return

        self.compare_btn.configure(text="Loading…", state="disabled")
        self.root.update_idletasks()

        try:
            self.dataframe = load_ipl_data(csv_path)
            s1 = get_full_player_stats(self.dataframe, player1)
            s2 = get_full_player_stats(self.dataframe, player2)

            self._populate_panel(self.p1_panel, s1)
            self._populate_panel(self.p2_panel, s2)

        except Exception as err:
            messagebox.showerror("Error", f"Something went wrong:\n{err}")
        finally:
            self.compare_btn.configure(text="⚡  Compare Players", state="normal")

    def _populate_panel(self, panel, stats):
        accent = panel["accent"]
        for key, lbl in panel["labels"].items():
            val = stats.get(key, "—")
            lbl.configure(text=str(val), fg=accent)


if __name__ == "__main__":
    root = tk.Tk()
    app  = IPLComparatorApp(root)
    root.mainloop()