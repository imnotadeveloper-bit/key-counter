import tkinter as tk
import json
import os
import ctypes
from collections import Counter
from pynput import keyboard, mouse

DATA_FILE = os.path.expanduser("~/.keycounter.json")
U = 30

user32 = ctypes.windll.user32

ROWS = [
    [("Esc", 1.25), ("", 0.5), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("", 0.5),
     ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("", 0.5), ("F9", 1), ("F10", 1),
     ("F11", 1), ("F12", 1), ("", 0.75), ("PrtSc", 1), ("ScrLk", 1), ("Pause", 1)],
    [("\u00b0", 1), ("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1), ("6", 1),
     ("7", 1), ("8", 1), ("9", 1), ("0", 1), ("'", 1), ("\u00bf", 1), ("Backspace", 2),
     ("", 0.5), ("Ins", 1), ("Home", 1), ("PgUp", 1),
     ("", 0.5), ("NumLk", 1), ("/", 1), ("*", 1), ("-", 1)],
    [("Tab", 1.5), ("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1), ("Y", 1),
     ("U", 1), ("I", 1), ("O", 1), ("P", 1), ("\u00b4", 1), ("+", 1), ("Enter", 1.5),
     ("", 0.5), ("Del", 1), ("End", 1), ("PgDn", 1),
     ("", 0.5), ("7", 1), ("8", 1), ("9", 1), ("+", 1)],
    [("Caps", 1.75), ("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1),
     ("H", 1), ("J", 1), ("K", 1), ("L", 1), ("\u00d1", 1), ("\u00a8", 1), ("\\", 2.25),
     ("", 0.5), ("", 0.5), ("", 0.5), ("", 0.5), ("", 0.5), ("", 0.5), ("", 0.5), ("", 0.5),
     ("4", 1), ("5", 1), ("6", 1), ("+", 1)],
    [("Shift", 2.25), ("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1),
     ("N", 1), ("M", 1), (",", 1), (".", 1), ("-", 1), ("Shift", 2.75),
     ("", 0.5), ("", 1), ("\u2191", 1), ("", 0.5), ("", 1),
     ("1", 1), ("2", 1), ("3", 1), ("Enter", 1)],
    [("Ctrl", 1.25), ("Win", 1.25), ("Alt", 1.25), ("Space", 6.25),
     ("Alt", 1.25), ("Win", 1.25), ("Menu", 1.25), ("Ctrl", 1.25),
     ("", 0.5), ("\u2190", 1), ("\u2193", 1), ("\u2192", 1),
     ("", 0.5), ("0", 2), (".", 1), ("Enter", 1)],
]

class KeyCounter:
    def __init__(self, root):
        self.root = root
        root.title("Key Counter")
        root.resizable(False, False)
        root.configure(bg="#07070a")
        root.protocol("WM_DELETE_WINDOW", self.hide_window)
        root.bind("<Map>", self.on_restore)

        self.counts = Counter()
        self.clicks = Counter()
        self.total = 0
        self.hidden = False
        self.rects = []
        self.label_to_rects = {}
        self._hotkeys = {"ctrl", "shift", "k"}
        self._pressed = set()
        self.load_data()

        main = tk.Frame(root, bg="#07070a", padx=10, pady=10)
        main.pack()

        header = tk.Frame(main, bg="#07070a")
        header.pack(fill="x", pady=(0, 6))

        mark = tk.Frame(header, width=38, height=38, bg="#b80f2f",
                        highlightbackground="#f7254f", highlightthickness=1)
        mark.pack(side="left", padx=(0, 10))
        mark.pack_propagate(False)
        tk.Label(mark, text="\u2328", font=("Segoe UI", 16),
                 fg="#f7eef0", bg="#b80f2f").pack(expand=True)

        tf = tk.Frame(header, bg="#07070a")
        tf.pack(side="left", fill="x", expand=True)
        tk.Label(tf, text="Key Counter", font=("Segoe UI", 16, "bold"),
                 fg="#f7eef0", bg="#07070a").pack(anchor="w")
        self.total_label = tk.Label(tf, text="Total: 0", font=("Segoe UI", 9),
                                    fg="#b9a5aa", bg="#07070a")
        self.total_label.pack(anchor="w")
        self.click_label = tk.Label(tf, text="", font=("Segoe UI", 8),
                                    fg="#b9a5aa", bg="#07070a")
        self.click_label.pack(anchor="w")

        board_bg = tk.Frame(main, bg="#171219",
                            highlightbackground="#4f0f1e", highlightthickness=1)
        board_bg.pack()

        inner = tk.Frame(board_bg, bg="#171219")
        inner.pack()

        self._canvas = tk.Canvas(inner, bg="#0a090c", highlightthickness=0)
        self._canvas.pack()
        self._build_keyboard()
        self._build_mouse()

        status_row = tk.Frame(main, bg="#07070a")
        status_row.pack(fill="x", pady=(6, 0))
        self.status = tk.Label(status_row, text="Listening...", font=("Segoe UI", 9),
                               fg="#b9a5aa", bg="#07070a")
        self.status.pack(side="left")
        tk.Button(status_row, text="Hide", font=("Segoe UI", 9),
                  bg="#111016", fg="#f7eef0", relief="flat", padx=12, pady=2,
                  activebackground="#1b1218", activeforeground="#fff",
                  command=self.hide_window).pack(side="right", padx=(4, 0))
        tk.Button(status_row, text="Reset", font=("Segoe UI", 9),
                  bg="#111016", fg="#f7eef0", relief="flat", padx=12, pady=2,
                  activebackground="#1b1218", activeforeground="#fff",
                  command=self.reset).pack(side="right", padx=(4, 0))
        tk.Button(status_row, text="Export", font=("Segoe UI", 9),
                  bg="#111016", fg="#f7eef0", relief="flat", padx=12, pady=2,
                  activebackground="#1b1218", activeforeground="#fff",
                  command=self.export).pack(side="right")

        self._update_ui()
        self.start_listeners()
        self.save_timer()

    def _build_keyboard(self):
        c = self._canvas
        gap, kh = 2, U - 3
        y, total_w = 6, 0
        for ri, row in enumerate(ROWS):
            x = 6
            max_h = 0
            for label, width in row:
                if not label:
                    x += width * U
                    continue
                w = width * U - gap
                rid = c.create_rectangle(x, y, x + w, y + kh, fill="#121016",
                                         outline="#45101d", width=1)
                fs = 7 if len(label) > 4 else 8
                tid = c.create_text(x + w / 2, y + kh / 2 - 5, text=label,
                                    font=("Segoe UI", fs, "bold"), fill="#f7254f")
                cid = c.create_text(x + w / 2, y + kh / 2 + 9, text="0",
                                    font=("Segoe UI", 7), fill="#b9a5aa")
                self.rects.append((label, rid, cid, tid))
                self.label_to_rects.setdefault(label, []).append((rid, cid, tid))
                x += w + gap
                max_h = max(max_h, kh)
            total_w = max(total_w, x)
            y += max_h + gap
        c.configure(width=total_w + 6, height=y + 6)

    def _build_mouse(self):
        c = self._canvas
        h = c.winfo_reqheight()
        c.configure(height=h + 55)
        x0, y0 = 10, h + 10
        c.create_oval(x0, y0, x0 + 36, y0 + 20, fill="#121016", outline="#45101d", width=1)
        c.create_line(x0 + 18, y0 + 20, x0 + 18, y0 + 36, fill="#45101d", width=2)
        c.create_line(x0 + 9, y0 + 29, x0 + 18, y0 + 36, fill="#45101d", width=1)
        c.create_line(x0 + 27, y0 + 29, x0 + 18, y0 + 36, fill="#45101d", width=1)
        c.create_text(x0 + 18, y0 - 4, text="Mouse", font=("Segoe UI", 7, "bold"), fill="#f7254f")
        self._mbtn_left = c.create_rectangle(x0 + 2, y0 + 2, x0 + 17, y0 + 10, fill="#1a0d10", outline="", width=0)
        self._mbtn_right = c.create_rectangle(x0 + 19, y0 + 2, x0 + 34, y0 + 10, fill="#1a0d10", outline="", width=0)
        self._mbtn_mid = c.create_oval(x0 + 12, y0 + 6, x0 + 24, y0 + 14, fill="#1a0d10", outline="", width=0)
        self._mclick_labels = {}
        x = x0 + 46
        for label, dx in [("Left", 0), ("Right", 50), ("Middle", 100)]:
            c.create_text(x + dx, y0 + 3, text=label, font=("Segoe UI", 7), fill="#b9a5aa", anchor="w")
            lbl = c.create_text(x + dx, y0 + 17, text="0", font=("Segoe UI", 9, "bold"), fill="#b9a5aa", anchor="w")
            self._mclick_labels[label] = lbl

    def _normalize(self, name):
        n = name.lower()
        table = {
            "esc": "Esc", "tab": "Tab", "backspace": "Backspace",
            "enter": "Enter", "caps_lock": "Caps",
            "shift": "Shift", "shift_r": "Shift",
            "ctrl": "Ctrl", "ctrl_r": "Ctrl",
            "alt": "Alt", "alt_r": "Alt", "alt_gr": "Alt",
            "cmd": "Win", "cmd_r": "Win",
            "menu": "Menu", "space": "Space",
            "\\`": "\u00b0", "'": "'", "\\-": "\u00bf",
            "\\[": "\u00b4", "[": "\u00b4",
            "\\]": "+", "]": "+",
            "\\;": "\u00a8", ";": "\u00a8",
            "\u00f1": "\u00d1",
            ",": ",", ".": ".", "-": "-", "/": "/", "*": "*", "\\": "\\",
            "delete": "Del", "insert": "Ins",
            "home": "Home", "end": "End",
            "page_up": "PgUp", "page_down": "PgDn",
            "print_screen": "PrtSc", "scroll_lock": "ScrLk",
            "pause": "Pause", "num_lock": "NumLk",
            "up": "\u2191", "down": "\u2193", "left": "\u2190", "right": "\u2192",
        }
        if n in table:
            return table[n]
        if len(n) == 1:
            return n.upper()
        return name.capitalize()

    def show_window(self):
        if self.hidden:
            self.hidden = False
            self.root.after(0, self._do_show)

    def _do_show(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self._update_ui()

    def start_listeners(self):
        def on_press(k):
            try:
                name = self._normalize(k.char)
            except:
                n = str(k).replace("Key.", "").lower()
                name = self._normalize(n)
            if name in self.label_to_rects:
                self.counts[name] += 1
                self.total += 1
                if not self.hidden:
                    self.root.after_idle(self._update_ui)
            key_name = name.lower() if name else ""
            self._pressed.add(key_name)
            if self.hidden and self._hotkeys.issubset(self._pressed):
                self.show_window()

        def on_release(k):
            try:
                name = self._normalize(k.char)
            except:
                n = str(k).replace("Key.", "").lower()
                name = self._normalize(n)
            self._pressed.discard(name.lower() if name else "")
            self._pressed.discard(str(k).replace("Key.", "").lower())

        kl = keyboard.Listener(on_press=on_press, on_release=on_release)
        kl.daemon = True
        kl.start()

        def on_click(x, y, button, pressed):
            if not pressed:
                return
            raw = str(button).replace("Button.", "")
            if raw in ("left", "right", "middle"):
                self.clicks[raw] += 1
                self.total += 1
                if not self.hidden:
                    self.root.after_idle(self._update_ui)

        ml = mouse.Listener(on_click=on_click)
        ml.daemon = True
        ml.start()

    def _update_ui(self):
        if not hasattr(self, 'rects') or not self.rects:
            return
        max_c = max(self.counts.values()) if self.counts else 1
        for label, rid, cid, tid in self.rects:
            c = self.counts.get(label, 0)
            self._canvas.itemconfig(cid, text=str(c) if c > 0 else "0")
            ratio = c / max_c if max_c else 0
            if ratio > 0.7:
                self._canvas.itemconfig(cid, fill="#f7254f")
                self._canvas.itemconfig(tid, fill="#f7eef0")
                intensity = int(60 + 50 * ratio)
                col = f"#{intensity:02x}{int(10+20*ratio):02x}{int(8+15*ratio):02x}"
                self._canvas.itemconfig(rid, fill=col, outline="#f7254f")
            elif ratio > 0.3:
                self._canvas.itemconfig(cid, fill="#f7eef0")
                self._canvas.itemconfig(tid, fill="#f7254f")
                intensity = int(25 + 30 * ratio)
                col = f"#{intensity:02x}{int(14+10*ratio):02x}{int(12+8*ratio):02x}"
                self._canvas.itemconfig(rid, fill=col, outline="#f7254f")
            else:
                self._canvas.itemconfig(cid, fill="#b9a5aa")
                self._canvas.itemconfig(tid, fill="#f7254f")
                self._canvas.itemconfig(rid, fill="#121016", outline="#45101d")

        self.total_label.configure(text=f"Total: {self.total:,}")
        click_map = {"left": "Left", "right": "Right", "middle": "Middle"}
        parts = [f"{click_map.get(k,k)}: {v}" for k, v in self.clicks.items() if v > 0]
        self.click_label.config(text=" | ".join(parts) if parts else "")
        for label, lbl_id in self._mclick_labels.items():
            key = {"Left": "left", "Right": "right", "Middle": "middle"}
            k = key.get(label, label)
            c = self.clicks.get(k, 0)
            self._canvas.itemconfig(lbl_id, text=str(c) if c > 0 else "0")
            self._canvas.itemconfig(lbl_id, fill="#f7254f" if c > 0 else "#b9a5aa")
        left = self.clicks.get("left", 0)
        right = self.clicks.get("right", 0)
        mid = self.clicks.get("middle", 0)
        self._canvas.itemconfig(self._mbtn_left, fill="#3a0f18" if left > 0 else "#1a0d10")
        self._canvas.itemconfig(self._mbtn_right, fill="#3a0f18" if right > 0 else "#1a0d10")
        self._canvas.itemconfig(self._mbtn_mid, fill="#3a0f18" if mid > 0 else "#1a0d10")

    def load_data(self):
        try:
            with open(DATA_FILE) as f:
                data = json.load(f)
                self.counts = Counter(data.get("counts", {}))
                self.clicks = Counter(data.get("clicks", {}))
                self.total = data.get("total", 0)
        except:
            pass

    def save_data(self):
        try:
            with open(DATA_FILE, "w") as f:
                json.dump({"counts": dict(self.counts), "clicks": dict(self.clicks), "total": self.total}, f)
        except:
            pass

    def save_timer(self):
        self.save_data()
        self.root.after(10000, self.save_timer)

    def reset(self):
        self.counts.clear()
        self.clicks.clear()
        self.total = 0
        self.save_data()
        self._update_ui()
        self.status.config(text="Reset.")

    def export(self):
        top = self.counts.most_common(10)
        lines = [f"Total keys: {self.total:,}", ""]
        click_map = {"left": "Left", "right": "Right", "middle": "Middle"}
        if self.clicks:
            parts = [f"{click_map.get(k,k)}: {v}" for k, v in self.clicks.items()]
            lines.append(f"Clicks: {' | '.join(parts)}")
            lines.append("")
        if top:
            lines.append(f"'{top[0][0]}' dominates your life with {top[0][1]:,} presses.")
            lines.append("")
            for name, count in top:
                pct = count / self.total * 100 if self.total else 0
                lines.append(f"  {name:14s} {count:>8,}  ({pct:.1f}%)")
        self.root.clipboard_clear()
        self.root.clipboard_append("\n".join(lines))
        self.status.config(text="Exported to clipboard.")

    def hide_window(self):
        self.save_data()
        self.root.withdraw()
        self.hidden = True

    def on_restore(self, event=None):
        self.hidden = False
        self._update_ui()

if __name__ == "__main__":
    hwnd = user32.FindWindowW(None, "Key Counter")
    if hwnd:
        user32.ShowWindowAsync(hwnd, 9)
        user32.SetForegroundWindow(hwnd)
    else:
        root = tk.Tk()
        app = KeyCounter(root)
        root.mainloop()
