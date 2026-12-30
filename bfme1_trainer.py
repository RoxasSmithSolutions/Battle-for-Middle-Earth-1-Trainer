"""
The Lord of the Rings: The Battle for Middle-earth I (Patch 2.22v7.0.24) Trainer
One Ring Smoked-Glass Theme

Hotkeys:
  F1  - Increase Resources (+100,000)
  F2  - Increase Command Point Limit (+100)
  F3  - Increase Power Points (+20)
  F4  - Immortality (Toggle — maximizes health when hit)
  F5  - Instant Units and Upgrades (Toggle)
  F6  - Instant Buildings (Toggle)
  F7  - Instant Special Powers and Abilities (Toggle)
  F8  - Instant Maximum Veterancy (Toggle)
  F12 - Restore All
"""

import ctypes
import os
import sys
import threading
import time
import tkinter as tk
import winsound

from PIL import Image, ImageDraw, ImageTk

from bfme1_memory import BFME1Memory

# Win32 Virtual-Key Codes
VK_F1 = 0x70
VK_F2 = 0x71
VK_F3 = 0x72
VK_F4 = 0x73
VK_F5 = 0x74
VK_F6 = 0x75
VK_F7 = 0x76
VK_F8 = 0x77
VK_F12 = 0x7B

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32


def resource_path(filename: str) -> str:
    """Resolve bundled asset path for both PyInstaller --onefile and source runs."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)


def is_admin() -> bool:
    try:
        return bool(shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    """Relaunch this script with UAC elevation so OpenProcess works on elevated lotrbfme.exe."""
    params = " ".join(f'"{arg}"' for arg in sys.argv)
    exe = sys.executable
    ret = shell32.ShellExecuteW(None, "runas", exe, params, os.getcwd(), 1)
    if ret > 32:
        sys.exit(0)


# One Ring Molten-Gold & Parchment Palette (Slim Compact Layout)
WIN_W, WIN_H = 476, 468
PANEL_X1, PANEL_Y1, PANEL_X2, PANEL_Y2 = 10, 10, 466, 458

BG_FALLBACK = "#0F0B07"
BG_ENTRY = "#18110A"
GOLD = "#F5A623"
GOLD_BRIGHT = "#FFD26A"
GOLD_DIM = "#A87424"
EMBER = "#FF7B1C"
TEXT_MAIN = "#F5EAD4"
TEXT_DIM = "#B8A586"
GREEN = "#64D97B"
RED = "#E85D5D"
BLUE = "#7BB8FF"
ROW_OUTLINE = "#5C3F18"
ROW_ON_OUTLINE = "#F5A623"


def build_themed_background(width: int, height: int):
    """Crop bg_ring.jpg to frame the glowing One Ring and composite smoked-glass panel."""
    img_path = resource_path("bg_ring.jpg")
    if os.path.exists(img_path):
        bg = Image.open(img_path).convert("RGBA")
        bw, bh = bg.size
        # Crop right-center portion so both dark map & glowing One Ring fill the slim window
        crop_w = int(bh * (width / height))
        x0 = max(0, bw - crop_w)
        bg = bg.crop((x0, 0, bw, bh)).resize((width, height), Image.LANCZOS)
    else:
        bg = Image.new("RGBA", (width, height), (15, 11, 7, 255))

    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Main smoked-glass panel (translucent so the glowing Ring shines through)
    draw.rounded_rectangle(
        [PANEL_X1, PANEL_Y1, PANEL_X2, PANEL_Y2],
        radius=10,
        fill=(14, 9, 5, 168),
        outline=(212, 146, 46, 175),
        width=1,
    )

    # Status card glass strip inside panel
    draw.rounded_rectangle(
        [PANEL_X1 + 10, PANEL_Y1 + 42, PANEL_X2 - 10, PANEL_Y1 + 86],
        radius=7,
        fill=(24, 15, 8, 190),
        outline=(140, 96, 34, 145),
        width=1,
    )

    composited = Image.alpha_composite(bg, overlay).convert("RGB")
    return composited


class BFME1TrainerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("BFME1 Trainer — Version 1.03")
        self.root.geometry(f"{WIN_W}x{WIN_H}")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_FALLBACK)

        ico_path = resource_path("ring_icon.ico")
        if os.path.exists(ico_path):
            try:
                self.root.iconbitmap(ico_path)
            except Exception:
                pass

        self.mem = BFME1Memory()
        self.sound_enabled = True
        self.res_delta = tk.IntVar(value=100000)
        self.cp_delta = tk.IntVar(value=100)
        self.pp_delta = tk.IntVar(value=20)

        self._running = True
        self._prev_keys = {}
        self.toggle_items = {}   # hook_key -> dict of canvas item ids
        self.oneshot_items = {}  # key_id -> title text item id

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Global hotkey thread (works in DirectX fullscreen)
        self._hk_thread = threading.Thread(target=self._hotkey_loop, daemon=True)
        self._hk_thread.start()

        self._poll_game()

    def _build_ui(self):
        self.canvas = tk.Canvas(
            self.root, width=WIN_W, height=WIN_H,
            bg=BG_FALLBACK, highlightthickness=0, bd=0
        )
        self.canvas.pack(fill="both", expand=True)

        # Render background image + smoked glass
        self._bg_pil = build_themed_background(WIN_W, WIN_H)
        self._bg_tk = ImageTk.PhotoImage(self._bg_pil)
        self.canvas.create_image(0, 0, anchor="nw", image=self._bg_tk)

        cx = (PANEL_X1 + PANEL_X2) // 2

        # Header
        self.canvas.create_text(
            cx, PANEL_Y1 + 16,
            text="BATTLE FOR MIDDLE-EARTH I",
            font=("Georgia", 13, "bold"), fill=GOLD_BRIGHT
        )
        self.canvas.create_text(
            cx, PANEL_Y1 + 32,
            text="Version 1.03  •  Local-Player-Only Trainer",
            font=("Segoe UI", 8), fill=TEXT_DIM
        )

        # Status Bar inside glass card
        sy = PANEL_Y1 + 55
        self.status_dot = self.canvas.create_text(
            PANEL_X1 + 20, sy, text="●", font=("Segoe UI", 10), fill=RED, anchor="w"
        )
        self.status_lbl = self.canvas.create_text(
            PANEL_X1 + 34, sy, text="Waiting for lotrbfme.exe...",
            font=("Segoe UI", 8, "bold"), fill=TEXT_MAIN, anchor="w"
        )

        # Sound toggle pill
        self.sound_txt = self.canvas.create_text(
            PANEL_X2 - 20, sy, text="🔊 ON",
            font=("Segoe UI", 8, "bold"), fill=GOLD_BRIGHT, anchor="e"
        )
        self.canvas.tag_bind(self.sound_txt, "<Button-1>", lambda _e: self._toggle_sound())
        self.canvas.tag_bind(self.sound_txt, "<Enter>", lambda _e: self.canvas.config(cursor="hand2"))
        self.canvas.tag_bind(self.sound_txt, "<Leave>", lambda _e: self.canvas.config(cursor=""))

        # Live Stats Strip
        ly = PANEL_Y1 + 74
        self.lbl_res = self.canvas.create_text(
            PANEL_X1 + 20, ly, text="Resources: —",
            font=("Consolas", 8, "bold"), fill=GOLD_BRIGHT, anchor="w"
        )
        self.lbl_cp = self.canvas.create_text(
            cx + 8, ly, text="CP: — / —",
            font=("Consolas", 8, "bold"), fill=BLUE, anchor="center"
        )
        self.lbl_pp = self.canvas.create_text(
            PANEL_X2 - 20, ly, text="Power Pts: —",
            font=("Consolas", 8, "bold"), fill=GREEN, anchor="e"
        )

        # Section 1: Economy & Points
        y = PANEL_Y1 + 98
        self.canvas.create_text(
            PANEL_X1 + 14, y, text="ECONOMY & POINTS  (PRESS TO ADD)",
            font=("Segoe UI", 8, "bold"), fill=GOLD, anchor="w"
        )
        y += 10

        econ_rows = [
            ("F1", "INCREASE RESOURCES", self.res_delta, self.do_resources, "res"),
            ("F2", "INCREASE COMMAND POINT LIMIT", self.cp_delta, self.do_cp, "cp"),
            ("F3", "INCREASE POWER POINTS", self.pp_delta, self.do_pp, "pp"),
        ]
        for hk, title, var, cmd, key_id in econ_rows:
            self._draw_oneshot_row(y, hk, title, var, cmd, key_id)
            y += 32

        # Section 2: Toggles
        y += 6
        self.canvas.create_text(
            PANEL_X1 + 14, y, text="COMBAT, PRODUCTION & ABILITIES  (TOGGLE)",
            font=("Segoe UI", 8, "bold"), fill=GOLD, anchor="w"
        )
        y += 10

        toggles = [
            ("F4", "IMMORTALITY  (MAX HEALTH ON HIT)", "immortality"),
            ("F5", "INSTANT UNITS AND UPGRADES", "instant_units"),
            ("F6", "INSTANT BUILDINGS", "instant_buildings"),
            ("F7", "INSTANT SPECIAL POWERS AND ABILITIES", "instant_powers"),
            ("F8", "INSTANT MAXIMUM VETERANCY", "instant_veterancy"),
        ]
        for hk, title, hook_key in toggles:
            self._draw_toggle_row(y, hk, title, hook_key)
            y += 31

        # F12 Restore All + About Button Row
        y += 6
        bx1, by1, bx2, by2 = PANEL_X1 + 12, y, PANEL_X2 - 96, y + 30
        self.f12_rect = self.canvas.create_rectangle(
            bx1, by1, bx2, by2, fill="#451914", outline=EMBER, width=1
        )
        self.f12_text = self.canvas.create_text(
            (bx1 + bx2) // 2, (by1 + by2) // 2, text="[ F12 ]   RESTORE ALL",
            font=("Segoe UI", 9, "bold"), fill=GOLD_BRIGHT
        )
        for item in (self.f12_rect, self.f12_text):
            self.canvas.tag_bind(item, "<Button-1>", lambda _e: self.do_restore_all())
            self.canvas.tag_bind(item, "<Enter>", lambda _e: (
                self.canvas.itemconfig(self.f12_rect, fill="#63221A"),
                self.canvas.config(cursor="hand2")
            ))
            self.canvas.tag_bind(item, "<Leave>", lambda _e: (
                self.canvas.itemconfig(self.f12_rect, fill="#451914"),
                self.canvas.config(cursor="")
            ))

        ax1, ay1, ax2, ay2 = PANEL_X2 - 88, y, PANEL_X2 - 12, y + 30
        self.about_rect = self.canvas.create_rectangle(
            ax1, ay1, ax2, ay2, fill="#24190C", outline=GOLD_DIM, width=1
        )
        self.about_text = self.canvas.create_text(
            (ax1 + ax2) // 2, (ay1 + ay2) // 2, text="ABOUT",
            font=("Segoe UI", 9, "bold"), fill=GOLD_BRIGHT
        )
        for item in (self.about_rect, self.about_text):
            self.canvas.tag_bind(item, "<Button-1>", lambda _e: self.show_about())
            self.canvas.tag_bind(item, "<Enter>", lambda _e: (
                self.canvas.itemconfig(self.about_rect, fill="#382610", outline=GOLD),
                self.canvas.config(cursor="hand2")
            ))
            self.canvas.tag_bind(item, "<Leave>", lambda _e: (
                self.canvas.itemconfig(self.about_rect, fill="#24190C", outline=GOLD_DIM),
                self.canvas.config(cursor="")
            ))

        # Footer Toast
        self.toast_lbl = self.canvas.create_text(
            cx, PANEL_Y2 - 12,
            text="F1–F8 in-game or click row  •  F12 Restore All",
            font=("Segoe UI", 8), fill=TEXT_DIM
        )

    def _draw_oneshot_row(self, y: int, hotkey: str, title: str, var: tk.IntVar, cmd, key_id: str):
        x1, x2 = PANEL_X1 + 12, PANEL_X2 - 12
        h = 28
        cy = y + h // 2
        tag = f"oneshot_{key_id}"

        self.canvas.create_rectangle(
            x1, y, x2, y + h, fill="#1E140B", outline=ROW_OUTLINE, width=1, tags=(tag,)
        )
        # Hotkey pill
        self.canvas.create_rectangle(
            x1 + 5, y + 4, x1 + 40, y + h - 4, fill=GOLD, outline="", tags=(tag,)
        )
        self.canvas.create_text(
            x1 + 22, cy, text=hotkey, font=("Consolas", 8, "bold"), fill="#140C05", tags=(tag,)
        )
        # Title
        title_id = self.canvas.create_text(
            x1 + 48, cy, text=title, font=("Segoe UI", 8, "bold"), fill=TEXT_MAIN, anchor="w", tags=(tag,)
        )
        self.oneshot_items[key_id] = title_id

        # "+" label and editable Entry
        self.canvas.create_text(
            x2 - 114, cy, text="+", font=("Consolas", 8, "bold"), fill=GOLD_DIM
        )
        entry = tk.Entry(
            self.root, textvariable=var, width=7, font=("Consolas", 8, "bold"),
            bg=BG_ENTRY, fg=GOLD_BRIGHT, insertbackground=GOLD,
            relief="flat", justify="right", highlightthickness=1,
            highlightbackground=ROW_OUTLINE, highlightcolor=GOLD
        )
        self.canvas.create_window(x2 - 78, cy, window=entry, width=56, height=19)

        # ADD button
        add_tag = f"addbtn_{key_id}"
        btn_rect = self.canvas.create_rectangle(
            x2 - 44, y + 4, x2 - 5, y + h - 4, fill=GOLD, outline="", tags=(add_tag,)
        )
        self.canvas.create_text(
            x2 - 24, cy, text="ADD", font=("Segoe UI", 8, "bold"), fill="#140C05", tags=(add_tag,)
        )

        self.canvas.tag_bind(add_tag, "<Button-1>", lambda _e: cmd())
        self.canvas.tag_bind(tag, "<Button-1>", lambda _e: cmd())
        self.canvas.tag_bind(add_tag, "<Enter>", lambda _e: (
            self.canvas.itemconfig(btn_rect, fill=GOLD_BRIGHT),
            self.canvas.config(cursor="hand2")
        ))
        self.canvas.tag_bind(add_tag, "<Leave>", lambda _e: (
            self.canvas.itemconfig(btn_rect, fill=GOLD),
            self.canvas.config(cursor="")
        ))

    def _draw_toggle_row(self, y: int, hotkey: str, title: str, hook_key: str):
        x1, x2 = PANEL_X1 + 12, PANEL_X2 - 12
        h = 27
        cy = y + h // 2
        tag = f"tog_{hook_key}"

        bg_rect = self.canvas.create_rectangle(
            x1, y, x2, y + h, fill="#1E140B", outline=ROW_OUTLINE, width=1, tags=(tag,)
        )
        # Hotkey pill
        hk_rect = self.canvas.create_rectangle(
            x1 + 5, y + 4, x1 + 40, y + h - 4, fill=GOLD, outline="", tags=(tag,)
        )
        self.canvas.create_text(
            x1 + 22, cy, text=hotkey, font=("Consolas", 8, "bold"), fill="#140C05", tags=(tag,)
        )
        # Title
        title_id = self.canvas.create_text(
            x1 + 48, cy, text=title, font=("Segoe UI", 8, "bold"), fill=TEXT_MAIN, anchor="w", tags=(tag,)
        )
        # Status Badge
        badge_rect = self.canvas.create_rectangle(
            x2 - 48, y + 4, x2 - 5, y + h - 4, fill="#120C06", outline=ROW_OUTLINE, width=1, tags=(tag,)
        )
        badge_txt = self.canvas.create_text(
            x2 - 26, cy, text="OFF", font=("Consolas", 8, "bold"), fill=TEXT_DIM, tags=(tag,)
        )

        self.toggle_items[hook_key] = {
            "bg": bg_rect,
            "hk": hk_rect,
            "title": title_id,
            "badge_bg": badge_rect,
            "badge_txt": badge_txt,
        }

        self.canvas.tag_bind(tag, "<Button-1>", lambda _e, k=hook_key: self.do_toggle(k))
        self.canvas.tag_bind(tag, "<Enter>", lambda _e, k=hook_key: self._on_toggle_hover(k, True))
        self.canvas.tag_bind(tag, "<Leave>", lambda _e, k=hook_key: self._on_toggle_hover(k, False))

    def _on_toggle_hover(self, hook_key: str, entering: bool):
        self.canvas.config(cursor="hand2" if entering else "")
        items = self.toggle_items[hook_key]
        active = self.mem.is_hook_active(hook_key)
        if entering:
            self.canvas.itemconfig(items["bg"], fill="#33220E" if active else "#291C0F")
        else:
            self.canvas.itemconfig(items["bg"], fill="#2C1D0B" if active else "#1E140B")

    def _toggle_sound(self):
        self.sound_enabled = not self.sound_enabled
        self.canvas.itemconfig(
            self.sound_txt,
            text="🔊 ON" if self.sound_enabled else "🔇 OFF",
            fill=GOLD_BRIGHT if self.sound_enabled else TEXT_DIM
        )

    # --- Audio & Visual Feedback ---
    def _beep(self, kind: str):
        if not self.sound_enabled:
            return
        def _play():
            try:
                if kind == "on":
                    winsound.Beep(880, 75)
                elif kind == "off":
                    winsound.Beep(520, 75)
                elif kind == "add":
                    winsound.Beep(1046, 60)
                elif kind == "restore":
                    winsound.Beep(660, 60)
                    winsound.Beep(440, 90)
                elif kind == "err":
                    winsound.Beep(260, 110)
            except Exception:
                pass
        threading.Thread(target=_play, daemon=True).start()

    def _toast(self, msg: str, color: str = GOLD_BRIGHT):
        self.canvas.itemconfig(self.toast_lbl, text=msg, fill=color)

    def _flash_oneshot(self, key_id: str):
        item = self.oneshot_items.get(key_id)
        if not item:
            return
        self.canvas.itemconfig(item, fill=GREEN)
        self.root.after(240, lambda: self.canvas.itemconfig(item, fill=TEXT_MAIN))

    # --- Cheat Actions ---
    def _safe_int(self, var: tk.IntVar, default: int) -> int:
        try:
            v = int(var.get())
            return v if v > 0 else default
        except Exception:
            return default

    def do_resources(self):
        if not self.mem.is_attached:
            self._beep("err")
            self._toast("Game not attached!", RED)
            return
        delta = self._safe_int(self.res_delta, 100000)
        if self.mem.add_resources(delta):
            self._beep("add")
            self._flash_oneshot("res")
            self._toast(f"Added +{delta:,} Resources", GREEN)
        else:
            self._beep("err")
            self._toast("Start a match / skirmish first!", RED)

    def do_cp(self):
        if not self.mem.is_attached:
            self._beep("err")
            self._toast("Game not attached!", RED)
            return
        delta = self._safe_int(self.cp_delta, 100)
        if self.mem.add_command_points(delta):
            self._beep("add")
            self._flash_oneshot("cp")
            self._toast(f"Increased Command Point Limit by +{delta:,}", GREEN)
        else:
            self._beep("err")
            self._toast("Start a match / skirmish first!", RED)

    def do_pp(self):
        if not self.mem.is_attached:
            self._beep("err")
            self._toast("Game not attached!", RED)
            return
        delta = self._safe_int(self.pp_delta, 20)
        if self.mem.add_power_points(delta):
            self._beep("add")
            self._flash_oneshot("pp")
            self._toast(f"Added +{delta:,} Power Points", GREEN)
        else:
            self._beep("err")
            self._toast("Start a match / skirmish first!", RED)

    def do_toggle(self, hook_key: str):
        if not self.mem.is_attached or not self.mem.verified:
            self._beep("err")
            self._toast(self.mem.last_error or "Game not attached!", RED)
            return
        state = self.mem.toggle_hook(hook_key)
        if state is None:
            self._beep("err")
            self._toast(f"Hook failed: {self.mem.last_error}", RED)
            return
        self._update_toggle_visual(hook_key, state)
        self._beep("on" if state else "off")
        label = hook_key.replace("_", " ").upper()
        self._toast(f"{label}: {'ENABLED' if state else 'DISABLED'}", GREEN if state else TEXT_DIM)

    def do_restore_all(self):
        self.mem.restore_all()
        for key in self.toggle_items:
            self._update_toggle_visual(key, False)
        self._beep("restore")
        self._toast("F12 — All cheats disabled and original game bytes restored.", GOLD_BRIGHT)

    def show_about(self):
        if getattr(self, "_about_win", None) and self._about_win.winfo_exists():
            self._about_win.lift()
            return

        win = tk.Toplevel(self.root)
        self._about_win = win
        win.title("About — BFME1 Trainer")
        win.geometry("440x430")
        win.resizable(False, False)
        win.configure(bg="#120C07")
        win.transient(self.root)
        win.grab_set()

        ico_path = resource_path("ring_icon.ico")
        if os.path.exists(ico_path):
            try:
                win.iconbitmap(ico_path)
            except Exception:
                pass

        # Header
        tk.Label(
            win, text="BFME1 TRAINER", font=("Georgia", 13, "bold"),
            fg=GOLD_BRIGHT, bg="#120C07"
        ).pack(pady=(14, 2))
        tk.Label(
            win, text="For Battle for Middle-earth I  •  Version 1.03",
            font=("Segoe UI", 8, "bold"), fg=GOLD, bg="#120C07"
        ).pack(pady=(0, 10))

        # About Card
        about_card = tk.Frame(win, bg="#1C130A", highlightbackground=ROW_OUTLINE, highlightthickness=1, padx=12, pady=8)
        about_card.pack(fill="x", padx=14, pady=(0, 8))

        tk.Label(
            about_card, text="ABOUT THIS TRAINER", font=("Segoe UI", 8, "bold"),
            fg=GOLD, bg="#1C130A", anchor="w"
        ).pack(fill="x")
        tk.Label(
            about_card,
            text=(
                "A lightweight, local-player-only memory trainer built specifically for "
                "The Lord of the Rings: The Battle for Middle-earth I (Version 1.03, "
                "lotrbfme.exe / game.dat). Supports F1–F8 hotkeys for Resources, "
                "Power Points, Immortality, Instant Units/Upgrades, Instant Buildings, "
                "Instant Special Powers/Abilities, and Instant Maximum Veterancy, with full "
                "original-byte restoration on F12 or exit."
            ),
            font=("Segoe UI", 8), fg=TEXT_MAIN, bg="#1C130A",
            justify="left", wraplength=386
        ).pack(fill="x", pady=(4, 0))

        # Terms & Conditions Card
        tc_card = tk.Frame(win, bg="#1C130A", highlightbackground=ROW_OUTLINE, highlightthickness=1, padx=12, pady=8)
        tc_card.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        tk.Label(
            tc_card, text="TERMS & CONDITIONS", font=("Segoe UI", 8, "bold"),
            fg=GOLD, bg="#1C130A", anchor="w"
        ).pack(fill="x")

        tc_text = (
            "Developed by Roxas Smith Solutions.\n"
            "Contact: RoxasSmithSolutions@proton.me\n\n"
            "1. Single-Player Use Only: This software is intended strictly for offline, "
            "single-player campaign and skirmish play. Do not use in online multiplayer.\n"
            "2. No Warranty: Provided \"as is\" without warranty of any kind. Roxas Smith "
            "Solutions is not responsible for game crashes, corrupted saves, account "
            "penalties, or any damages resulting from use.\n"
            "3. Affiliation: Independent third-party utility; not affiliated with or "
            "endorsed by EA, Middle-earth Enterprises, or the Patch 2.22 team."
        )
        tk.Label(
            tc_card, text=tc_text, font=("Segoe UI", 8), fg=TEXT_DIM, bg="#1C130A",
            justify="left", wraplength=386
        ).pack(fill="x", pady=(4, 0))

        # Footer Buttons
        btn_bar = tk.Frame(win, bg="#120C07")
        btn_bar.pack(fill="x", padx=14, pady=(0, 12))

        def _copy_email():
            self.root.clipboard_clear()
            self.root.clipboard_append("RoxasSmithSolutions@proton.me")
            copy_btn.config(text="EMAIL COPIED!")
            win.after(1500, lambda: copy_btn.config(text="COPY EMAIL") if copy_btn.winfo_exists() else None)

        copy_btn = tk.Button(
            btn_bar, text="COPY EMAIL", font=("Segoe UI", 8, "bold"),
            fg="#140C05", bg=GOLD, activebackground=GOLD_BRIGHT, activeforeground="#140C05",
            relief="flat", padx=12, pady=4, cursor="hand2", command=_copy_email
        )
        copy_btn.pack(side="left")

        tk.Button(
            btn_bar, text="CLOSE", font=("Segoe UI", 8, "bold"),
            fg=TEXT_MAIN, bg="#2C1D0E", activebackground="#422B14", activeforeground=GOLD_BRIGHT,
            relief="flat", padx=16, pady=4, cursor="hand2", command=win.destroy
        ).pack(side="right")

    def _update_toggle_visual(self, hook_key: str, active: bool):
        items = self.toggle_items[hook_key]
        if active:
            self.canvas.itemconfig(items["bg"], fill="#2C1D0B", outline=ROW_ON_OUTLINE)
            self.canvas.itemconfig(items["hk"], fill=GOLD_BRIGHT)
            self.canvas.itemconfig(items["title"], fill=GOLD_BRIGHT)
            self.canvas.itemconfig(items["badge_bg"], fill=GREEN, outline="")
            self.canvas.itemconfig(items["badge_txt"], text="ON", fill="#0E140B")
        else:
            self.canvas.itemconfig(items["bg"], fill="#1E140B", outline=ROW_OUTLINE)
            self.canvas.itemconfig(items["hk"], fill=GOLD)
            self.canvas.itemconfig(items["title"], fill=TEXT_MAIN)
            self.canvas.itemconfig(items["badge_bg"], fill="#120C06", outline=ROW_OUTLINE)
            self.canvas.itemconfig(items["badge_txt"], text="OFF", fill=TEXT_DIM)

    # --- Background Polling ---
    def _poll_game(self):
        if not self._running:
            return
        if not self.mem.is_attached:
            if self.mem.active_hooks:
                self.mem.active_hooks.clear()
                for key in self.toggle_items:
                    self._update_toggle_visual(key, False)
            self.mem.attach()

        if self.mem.is_attached and self.mem.verified:
            self.canvas.itemconfig(self.status_dot, fill=GREEN)
            self.canvas.itemconfig(
                self.status_lbl,
                text=f"Attached: {self.mem.proc_name} (PID {self.mem.pid}) — Verified OK"
            )
            stats = self.mem.get_player_stats()
            if stats:
                self.canvas.itemconfig(self.lbl_res, text=f"Resources: {stats['resources']:,}")
                self.canvas.itemconfig(self.lbl_cp, text=f"CP: {stats['cp_used']} / {stats['cp_limit']}")
                self.canvas.itemconfig(self.lbl_pp, text=f"Power Pts: {stats['power_points']}")
            else:
                self.canvas.itemconfig(self.lbl_res, text="Resources: (in menu)")
                self.canvas.itemconfig(self.lbl_cp, text="CP: — / —")
                self.canvas.itemconfig(self.lbl_pp, text="Power Pts: —")
        elif self.mem.is_attached:
            self.canvas.itemconfig(self.status_dot, fill=GOLD)
            self.canvas.itemconfig(
                self.status_lbl, text=f"Attached (PID {self.mem.pid}) — {self.mem.last_error}"
            )
        else:
            self.canvas.itemconfig(self.status_dot, fill=RED)
            self.canvas.itemconfig(
                self.status_lbl, text=self.mem.last_error or "Waiting for lotrbfme.exe..."
            )
            self.canvas.itemconfig(self.lbl_res, text="Resources: —")
            self.canvas.itemconfig(self.lbl_cp, text="CP: — / —")
            self.canvas.itemconfig(self.lbl_pp, text="Power Pts: —")

        self.root.after(400, self._poll_game)

    def _hotkey_loop(self):
        key_map = [
            (VK_F1, self.do_resources),
            (VK_F2, self.do_cp),
            (VK_F3, self.do_pp),
            (VK_F4, lambda: self.do_toggle("immortality")),
            (VK_F5, lambda: self.do_toggle("instant_units")),
            (VK_F6, lambda: self.do_toggle("instant_buildings")),
            (VK_F7, lambda: self.do_toggle("instant_powers")),
            (VK_F8, lambda: self.do_toggle("instant_veterancy")),
            (VK_F12, self.do_restore_all),
        ]
        while self._running:
            for vk, action in key_map:
                down = bool(user32.GetAsyncKeyState(vk) & 0x8000)
                was_down = self._prev_keys.get(vk, False)
                if down and not was_down:
                    self.root.after(0, action)
                self._prev_keys[vk] = down
            time.sleep(0.03)

    def _on_close(self):
        self._running = False
        self.mem.detach(restore=True)
        self.root.destroy()


def main():
    if not is_admin() and "--no-elevate" not in sys.argv:
        relaunch_as_admin()
    root = tk.Tk()
    BFME1TrainerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
