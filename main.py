"""Морской бой — настольная игра против компьютера.
Python 3.10+, стандартные библиотеки Tkinter и SQLite3.
"""
from __future__ import annotations
import random
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "battleship.db"
SIZE = 10
FLEET = [4, 3, 3, 2, 2, 2, 1, 1, 1, 1]
LETTERS = "АБВГДЕЖЗИК"

# Палитра интерфейса
NAVY = "#10243A"
PANEL = "#18344F"
OCEAN = "#DCEAF4"
GRID = "#8DAFC5"
SHIP = "#526D82"
HIT = "#D94F4F"
MISS = "#F5F7FA"
ACCENT = "#35B6A4"
TEXT = "#F4F8FC"


def db_init():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS games (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            result TEXT NOT NULL,
            shots INTEGER NOT NULL,
            duration INTEGER NOT NULL,
            finished_at TEXT NOT NULL
        )""")


def db_save(result: str, shots: int, duration: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("INSERT INTO games(result, shots, duration, finished_at) VALUES(?,?,?,?)",
                    (result, shots, duration, datetime.now().strftime("%d.%m.%Y %H:%M")))


def empty_board():
    return [[None for _ in range(SIZE)] for _ in range(SIZE)]


def can_place(board, row, col, length, horizontal):
    cells = [(row, col + i) if horizontal else (row + i, col) for i in range(length)]
    for r, c in cells:
        if not (0 <= r < SIZE and 0 <= c < SIZE) or board[r][c] is not None:
            return False
        for rr in range(max(0, r - 1), min(SIZE, r + 2)):
            for cc in range(max(0, c - 1), min(SIZE, c + 2)):
                if board[rr][cc] is not None:
                    return False
    return True


def put_ship(board, row, col, length, horizontal, ship_id):
    cells = [(row, col + i) if horizontal else (row + i, col) for i in range(length)]
    for r, c in cells:
        board[r][c] = ship_id
    return cells


def random_fleet():
    board = empty_board()
    ships = {}
    for ship_id, length in enumerate(FLEET):
        options = [(r, c, h) for r in range(SIZE) for c in range(SIZE) for h in (True, False)
                   if can_place(board, r, c, length, h)]
        if not options:
            return random_fleet()
        r, c, h = random.choice(options)
        ships[ship_id] = put_ship(board, r, c, length, h, ship_id)
    return board, ships


class BattleshipApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Морской бой — игра против компьютера")
        self.configure(bg=NAVY)
        self.geometry("1120x760")
        self.minsize(1000, 700)
        db_init()
        self.player_board = empty_board()
        self.player_ships = {}
        self.enemy_board, self.enemy_ships = random_fleet()
        self.player_shots = set()
        self.enemy_shots = set()
        self.shots = 0
        self.start_time = None
        self.elapsed = 0
        self.timer_job = None
        self.orientation = True
        self.placing = True
        self.fleet_index = 0
        self.game_over = False
        self.player_hits = set()
        self.enemy_hits = set()
        self._build_ui()
        self._refresh_all()
        self._set_status("Расставьте корабли: выберите клетку на своём поле. Можно повернуть корабль.")

    def _build_ui(self):
        header = tk.Frame(self, bg=NAVY)
        header.pack(fill="x", padx=24, pady=(18, 10))
        tk.Label(header, text="МОРСКОЙ БОЙ", bg=NAVY, fg=TEXT,
                 font=("Arial", 24, "bold")).pack(side="left")
        tk.Label(header, text="  /  ПРОТИВ КОМПЬЮТЕРА", bg=NAVY, fg="#8FAFC7",
                 font=("Arial", 11, "bold")).pack(side="left", pady=(10, 0))
        controls = tk.Frame(header, bg=NAVY)
        controls.pack(side="right")
        self.new_btn = self._button(controls, "Новая игра", self.new_game, ACCENT)
        self.new_btn.pack(side="left", padx=4)
        self.random_btn = self._button(controls, "Авторасстановка", self.auto_place, "#315A78")
        self.random_btn.pack(side="left", padx=4)
        self.stats_btn = self._button(controls, "Статистика", self.show_stats, "#315A78")
        self.stats_btn.pack(side="left", padx=4)

        info = tk.Frame(self, bg=PANEL, highlightthickness=1, highlightbackground="#2B4A65")
        info.pack(fill="x", padx=24, pady=(0, 12))
        self.status_var = tk.StringVar()
        tk.Label(info, textvariable=self.status_var, bg=PANEL, fg=TEXT,
                 font=("Arial", 11), anchor="w", padx=14, pady=10).pack(side="left", fill="x", expand=True)
        self.shots_var = tk.StringVar(value="Выстрелы: 0")
        self.time_var = tk.StringVar(value="Время: 00:00")
        tk.Label(info, textvariable=self.shots_var, bg=PANEL, fg="#B8D4E8",
                 font=("Arial", 10, "bold"), padx=10).pack(side="left")
        tk.Label(info, textvariable=self.time_var, bg=PANEL, fg="#B8D4E8",
                 font=("Arial", 10, "bold"), padx=14).pack(side="left")

        boards = tk.Frame(self, bg=NAVY)
        boards.pack(fill="both", expand=True, padx=24, pady=4)
        self.player_frame = tk.Frame(boards, bg=PANEL, padx=14, pady=12)
        self.player_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.enemy_frame = tk.Frame(boards, bg=PANEL, padx=14, pady=12)
        self.enemy_frame.pack(side="left", fill="both", expand=True, padx=(8, 0))
        tk.Label(self.player_frame, text="ВАШ ФЛОТ", bg=PANEL, fg=TEXT,
                 font=("Arial", 13, "bold")).pack(anchor="w")
        tk.Label(self.player_frame, text="Поле игрока · размещение кораблей", bg=PANEL, fg="#9BB9CE",
                 font=("Arial", 9)).pack(anchor="w", pady=(2, 8))
        tk.Label(self.enemy_frame, text="ПОЛЕ ПРОТИВНИКА", bg=PANEL, fg=TEXT,
                 font=("Arial", 13, "bold")).pack(anchor="w")
        tk.Label(self.enemy_frame, text="Выбирайте клетку для выстрела", bg=PANEL, fg="#9BB9CE",
                 font=("Arial", 9)).pack(anchor="w", pady=(2, 8))
        self.player_grid = tk.Frame(self.player_frame, bg=PANEL)
        self.player_grid.pack(expand=True)
        self.enemy_grid = tk.Frame(self.enemy_frame, bg=PANEL)
        self.enemy_grid.pack(expand=True)
        self.player_buttons = []
        self.enemy_buttons = []
        self._make_grid(self.player_grid, self.player_buttons, self.on_player_cell)
        self._make_grid(self.enemy_grid, self.enemy_buttons, self.on_enemy_cell)

        bottom = tk.Frame(self, bg=NAVY)
        bottom.pack(fill="x", padx=24, pady=(8, 18))
        self.rotate_btn = self._button(bottom, "Повернуть корабль: горизонтально", self.rotate, "#315A78")
        self.rotate_btn.pack(side="left")
        self.finish_btn = self._button(bottom, "Начать сражение", self.finish_placement, ACCENT)
        self.finish_btn.pack(side="left", padx=8)
        self.fleet_var = tk.StringVar()
        tk.Label(bottom, textvariable=self.fleet_var, bg=NAVY, fg="#B8D4E8",
                 font=("Arial", 10)).pack(side="right")

    def _button(self, parent, text, command, color):
        return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                         activebackground="#4A7898", activeforeground="white",
                         relief="flat", bd=0, padx=13, pady=8,
                         font=("Arial", 9, "bold"), cursor="hand2")

    def _make_grid(self, parent, collection, callback):
        tk.Label(parent, text="", bg=PANEL, width=2).grid(row=0, column=0)
        for c in range(SIZE):
            tk.Label(parent, text=LETTERS[c], bg=PANEL, fg="#B8D4E8",
                     font=("Arial", 8, "bold"), width=3).grid(row=0, column=c+1)
        for r in range(SIZE):
            tk.Label(parent, text=str(r+1), bg=PANEL, fg="#B8D4E8",
                     font=("Arial", 8, "bold"), width=2).grid(row=r+1, column=0)
            row_buttons = []
            for c in range(SIZE):
                b = tk.Button(parent, text="", width=2, height=1, bg=OCEAN,
                              activebackground="#B8D4E8", relief="flat", bd=1,
                              highlightthickness=1, highlightbackground=GRID,
                              command=lambda rr=r, cc=c: callback(rr, cc), cursor="hand2")
                b.grid(row=r+1, column=c+1, padx=1, pady=1, sticky="nsew")
                row_buttons.append(b)
            collection.append(row_buttons)

    def _set_status(self, value):
        self.status_var.set(value)

    def _refresh_all(self):
        for r in range(SIZE):
            for c in range(SIZE):
                # Player field
                b = self.player_buttons[r][c]
                if (r, c) in self.enemy_shots:
                    if self.player_board[r][c] is not None:
                        b.configure(bg=HIT, text="×", fg="white", state="disabled")
                    else:
                        b.configure(bg=MISS, text="·", fg="#61788A", state="disabled")
                elif self.player_board[r][c] is not None:
                    b.configure(bg=SHIP, text="", state="normal" if self.placing else "disabled")
                else:
                    b.configure(bg=OCEAN, text="", state="normal" if self.placing else "disabled")
                # Enemy field
                e = self.enemy_buttons[r][c]
                if (r, c) in self.player_shots:
                    if self.enemy_board[r][c] is not None:
                        e.configure(bg=HIT, text="×", fg="white", state="disabled")
                    else:
                        e.configure(bg=MISS, text="·", fg="#61788A", state="disabled")
                else:
                    e.configure(bg=OCEAN, text="", state="normal" if (not self.placing and not self.game_over) else "disabled")
        remaining = FLEET[self.fleet_index] if self.fleet_index < len(FLEET) else 0
        self.fleet_var.set(f"Кораблей осталось разместить: {len(FLEET)-self.fleet_index} · следующий: {remaining if remaining else '—'}")

    def on_player_cell(self, r, c):
        if not self.placing or self.fleet_index >= len(FLEET):
            return
        length = FLEET[self.fleet_index]
        if not can_place(self.player_board, r, c, length, self.orientation):
            self._set_status("Так разместить корабль нельзя: проверьте границы и расстояние до других кораблей.")
            return
        ship_id = self.fleet_index
        self.player_ships[ship_id] = put_ship(self.player_board, r, c, length, self.orientation, ship_id)
        self.fleet_index += 1
        self._refresh_all()
        if self.fleet_index == len(FLEET):
            self._set_status("Все корабли размещены. Нажмите «Начать сражение».")
        else:
            self._set_status(f"Размещён корабль длиной {length}. Следующий корабль: {FLEET[self.fleet_index]} палуб(ы).")

    def rotate(self):
        self.orientation = not self.orientation
        self.rotate_btn.configure(text="Повернуть корабль: " + ("горизонтально" if self.orientation else "вертикально"))

    def auto_place(self):
        if not self.placing:
            return
        self.player_board, self.player_ships = random_fleet()
        self.fleet_index = len(FLEET)
        self._refresh_all()
        self._set_status("Корабли автоматически расставлены. Нажмите «Начать сражение».")

    def finish_placement(self):
        if not self.placing:
            return
        if self.fleet_index < len(FLEET):
            messagebox.showwarning("Расстановка не завершена", "Разместите все 10 кораблей или используйте авторасстановку.")
            return
        self.placing = False
        self.start_time = datetime.now()
        self.timer_job = self.after(1000, self._tick)
        self._refresh_all()
        self._set_status("Ваш ход. Выберите клетку на поле противника.")

    def _tick(self):
        if self.game_over or self.start_time is None:
            return
        self.elapsed = int((datetime.now() - self.start_time).total_seconds())
        self.time_var.set(f"Время: {self.elapsed//60:02d}:{self.elapsed%60:02d}")
        self.timer_job = self.after(1000, self._tick)

    def on_enemy_cell(self, r, c):
        if self.placing or self.game_over or (r, c) in self.player_shots:
            return
        self.player_shots.add((r, c))
        self.shots += 1
        if self.enemy_board[r][c] is not None:
            self.player_hits.add((r, c))
            sid = self.enemy_board[r][c]
            if all(cell in self.player_hits for cell in self.enemy_ships[sid]):
                self._set_status("Попадание! Корабль противника уничтожен.")
            else:
                self._set_status("Попадание! Теперь ход компьютера.")
        else:
            self._set_status("Мимо. Теперь ход компьютера.")
        self.shots_var.set(f"Выстрелы: {self.shots}")
        self._refresh_all()
        if len(self.player_hits) == sum(FLEET):
            self._finish("Победа")
            return
        self.after(450, self.bot_turn)

    def bot_turn(self):
        if self.game_over:
            return
        available = [(r, c) for r in range(SIZE) for c in range(SIZE) if (r, c) not in self.enemy_shots]
        if not available:
            return
        r, c = random.choice(available)
        self.enemy_shots.add((r, c))
        if self.player_board[r][c] is not None:
            self.enemy_hits.add((r, c))
            self._set_status(f"Компьютер попал в клетку {LETTERS[c]}{r+1}. Ваш ход.")
        else:
            self._set_status(f"Компьютер промахнулся ({LETTERS[c]}{r+1}). Ваш ход.")
        self._refresh_all()
        if len(self.enemy_hits) == sum(FLEET):
            self._finish("Поражение")

    def _finish(self, result):
        self.game_over = True
        self.elapsed = int((datetime.now() - self.start_time).total_seconds()) if self.start_time else 0
        if self.timer_job:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        db_save(result, self.shots, self.elapsed)
        self._refresh_all()
        self._set_status(f"Игра завершена: {result}! Выстрелов: {self.shots}. Время: {self.elapsed//60:02d}:{self.elapsed%60:02d}.")
        messagebox.showinfo("Игра завершена", f"{result}!\nКоличество выстрелов: {self.shots}\nВремя: {self.elapsed} сек.\nРезультат сохранён в статистику.")

    def new_game(self):
        if self.timer_job:
            self.after_cancel(self.timer_job)
        self.player_board = empty_board()
        self.player_ships = {}
        self.enemy_board, self.enemy_ships = random_fleet()
        self.player_shots = set()
        self.enemy_shots = set()
        self.player_hits = set()
        self.enemy_hits = set()
        self.shots = 0
        self.elapsed = 0
        self.start_time = None
        self.timer_job = None
        self.orientation = True
        self.placing = True
        self.fleet_index = 0
        self.game_over = False
        self.shots_var.set("Выстрелы: 0")
        self.time_var.set("Время: 00:00")
        self.rotate_btn.configure(text="Повернуть корабль: горизонтально")
        self._refresh_all()
        self._set_status("Новая игра. Расставьте корабли или нажмите «Авторасстановка».")

    def show_stats(self):
        win = tk.Toplevel(self)
        win.title("Статистика игр")
        win.configure(bg=PANEL)
        win.geometry("650x360")
        tk.Label(win, text="ИСТОРИЯ ИГР", bg=PANEL, fg=TEXT,
                 font=("Arial", 16, "bold")).pack(anchor="w", padx=18, pady=14)
        cols = ("result", "shots", "duration", "date")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=11)
        for col, title, width in [("result", "Результат", 130), ("shots", "Выстрелы", 100),
                                  ("duration", "Время, сек.", 110), ("date", "Дата", 180)]:
            tree.heading(col, text=title)
            tree.column(col, width=width, anchor="center")
        tree.pack(fill="both", expand=True, padx=18, pady=(0, 12))
        with sqlite3.connect(DB_PATH) as con:
            rows = con.execute("SELECT result, shots, duration, finished_at FROM games ORDER BY id DESC LIMIT 100").fetchall()
        for row in rows:
            tree.insert("", "end", values=row)
        self._button(win, "Закрыть", win.destroy, ACCENT).pack(pady=(0, 14))


if __name__ == "__main__":
    app = BattleshipApp()
    app.mainloop()
