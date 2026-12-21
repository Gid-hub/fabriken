from __future__ import annotations

import argparse
import array
import math
import os
from pathlib import Path
import random
import string
import sys
import time

import pygame

ROOT_DIR = Path(__file__).resolve().parent.parent
WORDLIST_CANDIDATES = [
    ROOT_DIR / "src" / "svenska_vanligaste_ord.txt",
    ROOT_DIR / "src" / "google-10000-english-usa-no-swears.txt",
    ROOT_DIR / "venv" / "google-10000-english-usa-no-swears.txt",
]
SOUND_DIR = ROOT_DIR / "src" / "sound"

BG_COLOR = (12, 8, 2)
CRT_PANEL = (20, 13, 4)
CRT_BRIGHT = (255, 176, 0)
CRT_MID = (195, 128, 0)
CRT_DIM = (105, 68, 0)
AMBER_WARN = (255, 220, 110)
RED_LOCK = (255, 72, 72)

FALLBACK_WORDS = [
    "ACCESS", "SYSTEM", "SERVER", "SECURE", "MEMORY", "BUFFER", "KERNEL",
    "CIPHER", "TERMIN", "MODULE", "SIGNAL", "VECTOR", "MATRIX", "SOCKET",
    "PACKET", "ROUTER", "BINARY", "STATUS", "DEVICE", "PORTAL", "BRIDGE",
    "FILTER", "SCRIPT", "DAEMON", "THREAD", "FORMAT", "OUTPUT", "SYNTAX",
    "BUNKERS", "VAULTS", "ROBCO", "LASER", "POWER", "ATOMIC", "FUSION",
    "REACTOR", "CONSOLE", "MONITOR", "COMMAND", "EXECUTE", "CONTROL",
]


class TerminalAudio:
    """Synthesized retro CRT terminal sound effects."""

    def __init__(self) -> None:
        self.muted = False
        self.enabled = False
        self.blip: pygame.mixer.Sound | None = None
        self.good: pygame.mixer.Sound | None = None
        self.bad: pygame.mixer.Sound | None = None
        self.dud: pygame.mixer.Sound | None = None
        self.reset: pygame.mixer.Sound | None = None

    def init(self) -> None:
        if os.environ.get("SDL_AUDIODRIVER") == "dummy":
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.blip = self._tone(680.0, 0.025, 0.10)
            self.good = self._load_wav("passgood.wav") or self._chord([523.25, 659.25, 783.99], 0.22, 0.18)
            self.bad = self._load_wav("passbad.wav") or self._tone(160.0, 0.18, 0.20, square=True)
            self.dud = self._load_wav("passdud.wav") or self._tone(440.0, 0.09, 0.15)
            self.reset = self._load_wav("passreset.wav") or self._chord([440.0, 587.33], 0.16, 0.16)
            self.enabled = True
        except Exception:
            self.enabled = False

    @staticmethod
    def _load_wav(filename: str) -> pygame.mixer.Sound | None:
        wav_path = SOUND_DIR / filename
        if wav_path.is_file():
            try:
                return pygame.mixer.Sound(str(wav_path))
            except Exception:
                return None
        return None

    @staticmethod
    def _tone(freq: float, dur_s: float, vol: float, square: bool = False) -> pygame.mixer.Sound:
        rate = 22050
        n = max(1, int(rate * dur_s))
        buf = array.array("h")
        for i in range(n):
            env = 1.0 - (i / n)
            s = math.sin(2.0 * math.pi * freq * (i / rate))
            if square:
                s = 1.0 if s >= 0 else -1.0
            buf.append(int(max(-32767, min(32767, s * env * vol * 32767))))
        return pygame.mixer.Sound(buffer=buf)

    @staticmethod
    def _chord(freqs: list[float], dur_s: float, vol: float) -> pygame.mixer.Sound:
        rate = 22050
        n = max(1, int(rate * dur_s))
        buf = array.array("h")
        for i in range(n):
            env = 1.0 - (i / n)
            val = sum(math.sin(2.0 * math.pi * f * (i / rate)) for f in freqs) / max(1, len(freqs))
            buf.append(int(max(-32767, min(32767, val * env * vol * 32767))))
        return pygame.mixer.Sound(buffer=buf)

    def play(self, name: str) -> None:
        if self.muted or not self.enabled:
            return
        snd = getattr(self, name, None)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass


def load_words_by_length() -> dict[int, list[str]]:
    by_len: dict[int, list[str]] = {}
    words: list[str] = []
    for cand in WORDLIST_CANDIDATES:
        if cand.is_file():
            try:
                with cand.open("r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        w = line.strip().upper()
                        if w.isalpha() and 4 <= len(w) <= 10:
                            words.append(w)
                if len(words) >= 60:
                    break
            except OSError:
                words = []

    if len(words) < 60:
        words = list(FALLBACK_WORDS)

    for w in words:
        by_len.setdefault(len(w), []).append(w)
    return by_len


class RobCoTerminal:
    """Fallout-style RobCo Termlink hacking minigame for Pygame & DragonRise K1-K8."""

    ROWS = 16
    COLS_PER_SIDE = 12
    TOTAL_CELLS = ROWS * COLS_PER_SIDE * 2  # 384

    def __init__(self) -> None:
        self.words_by_len = load_words_by_length()
        self.terminals_hacked = 0
        self.score = 0
        self.word_length = 5
        self.num_words = 12

        self.address = 0xF000
        self.attempts = 4
        self.state = "PLAYING"  # PLAYING | GRANTED | LOCKED
        self.cells: list[str] = []
        self.word_starts: list[int] = []
        self.password = ""
        self.used_bonuses: set[int] = set()
        self.side_log: list[str] = []

        # Cursor in grid coordinates: col 0..23 (0..11 left, 12..23 right), row 0..15
        self.cur_col = 0
        self.cur_row = 0

        self.new_terminal(reset_difficulty=False)

    def new_terminal(self, reset_difficulty: bool = False) -> None:
        if reset_difficulty:
            self.word_length = 5
            self.score = 0
            self.terminals_hacked = 0

        available_lengths = [k for k, v in self.words_by_len.items() if len(v) >= self.num_words]
        if self.word_length not in available_lengths and available_lengths:
            self.word_length = min(available_lengths, key=lambda k: abs(k - self.word_length))

        pool = self.words_by_len.get(self.word_length, FALLBACK_WORDS)
        chosen = random.sample(pool, min(self.num_words, len(pool)))
        random.shuffle(chosen)
        self.password = random.choice(chosen)

        junk = list("!@#$%^&*()-_=+[]{}|;:,.<>?/")
        self.cells = [random.choice(junk) for _ in range(self.TOTAL_CELLS)]
        self.word_starts = []

        # Distribute words cleanly across the 384-char memory dump without crossing row boundaries
        slots_per_col = (self.ROWS * 2)
        chosen_rows = sorted(random.sample(range(slots_per_col), min(len(chosen), slots_per_col)))
        for word, row_slot in zip(chosen, chosen_rows):
            side_offset = 0 if row_slot < self.ROWS else 192
            local_row = row_slot % self.ROWS
            max_start = self.COLS_PER_SIDE - len(word)
            start_in_row = random.randint(0, max(0, max_start))
            idx = side_offset + local_row * self.COLS_PER_SIDE + start_in_row
            for i, ch in enumerate(word):
                self.cells[idx + i] = ch
            if word != self.password:
                self.word_starts.append(idx)

        self.address = random.randint(0x1000, 0xFE00) & ~0xF
        self.attempts = 4
        self.state = "PLAYING"
        self.used_bonuses.clear()
        self.side_log = ["HIGH QUANTUM IND.", "VÄSTERÅS 1917", ""]
        self.cur_col = 0
        self.cur_row = 0

    def cursor_index(self) -> int:
        if self.cur_col < self.COLS_PER_SIDE:
            return self.cur_row * self.COLS_PER_SIDE + self.cur_col
        return 192 + self.cur_row * self.COLS_PER_SIDE + (self.cur_col - self.COLS_PER_SIDE)

    def move_cursor(self, dx: int, dy: int) -> None:
        if self.state != "PLAYING":
            return
        self.cur_row = (self.cur_row + dy) % self.ROWS
        self.cur_col = (self.cur_col + dx) % (self.COLS_PER_SIDE * 2)

    def get_selection(self) -> tuple[list[int], str]:
        idx = self.cursor_index()
        ch = self.cells[idx]

        # Contiguous uppercase word on the same 12-char row
        if ch.isupper():
            row_start = (idx // self.COLS_PER_SIDE) * self.COLS_PER_SIDE
            row_end = row_start + self.COLS_PER_SIDE
            left = idx
            while left > row_start and self.cells[left - 1].isupper():
                left -= 1
            right = idx
            while right + 1 < row_end and self.cells[right + 1].isupper():
                right += 1
            indices = list(range(left, right + 1))
            return indices, "".join(self.cells[i] for i in indices)

        # Matching bracket pair on the same 12-char row
        pairs = {"(": ")", "[": "]", "{": "}", "<": ">"}
        if ch in pairs:
            close_ch = pairs[ch]
            row_end = ((idx // self.COLS_PER_SIDE) + 1) * self.COLS_PER_SIDE
            for end_idx in range(idx + 1, row_end):
                if self.cells[end_idx].isupper():
                    break
                if self.cells[end_idx] == close_ch:
                    indices = list(range(idx, end_idx + 1))
                    return indices, "".join(self.cells[i] for i in indices)

        return [idx], ch

    def _push_log(self, line: str) -> None:
        self.side_log.append(line[:18])
        if len(self.side_log) > 14:
            self.side_log = self.side_log[-14:]

    def activate_selection(self, sfx: TerminalAudio) -> None:
        if self.state == "GRANTED":
            self.word_length = min(8, self.word_length + 1)
            self.new_terminal(reset_difficulty=False)
            sfx.play("blip")
            return
        if self.state == "LOCKED":
            self.new_terminal(reset_difficulty=True)
            sfx.play("reset")
            return

        indices, token = self.get_selection()
        if not indices:
            return

        # Word guess
        if self.cells[indices[0]].isupper():
            self._push_log(f">{token}")
            if token == self.password:
                self.state = "GRANTED"
                self.terminals_hacked += 1
                self.score += self.attempts * 250 + self.word_length * 100
                self._push_log("ACCESS GRANTED.")
                sfx.play("good")
                return

            likeness = sum(1 for a, b in zip(token, self.password) if a == b)
            self._push_log(">Entry denied.")
            self._push_log(f">Likeness={likeness}")
            self.attempts -= 1
            sfx.play("bad")
            if self.attempts <= 0:
                self.state = "LOCKED"
            return

        # Bracket bonus
        if len(indices) > 1 and indices[0] not in self.used_bonuses:
            self.used_bonuses.add(indices[0])
            self._push_log(f">{token}")
            if self.word_starts and random.random() < 0.78:
                dud = random.choice(self.word_starts)
                self.word_starts.remove(dud)
                for i in range(self.word_length):
                    if dud + i < len(self.cells):
                        self.cells[dud + i] = "."
                self._push_log(">Dud removed.")
                sfx.play("dud")
            else:
                self.attempts = 4
                self._push_log(">Tries reset.")
                sfx.play("reset")
            return

        # Single junk char
        self._push_log(f">{token}")
        self._push_log(">Entry denied.")
        self.attempts -= 1
        sfx.play("bad")
        if self.attempts <= 0:
            self.state = "LOCKED"


def parse_resolution(value: str | None, fallback: tuple[int, int] = (1280, 720)) -> tuple[int, int]:
    if not value:
        return fallback
    try:
        w_str, h_str = value.lower().split("x")
        return max(640, int(w_str)), max(480, int(h_str))
    except Exception:
        return fallback


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="ROBCO TERMLINK - Arcade Edition")
    p.add_argument("--arcade", action="store_true", help="Arkadkabinettsläge")
    p.add_argument("--keypad6", action="store_true", help="6-knappars keypad")
    p.add_argument("--windowed", action="store_true", help="Fönsterläge")
    p.add_argument("--resolution", type=str, default=None, help="Upplösning WxH")
    return p.parse_args(argv)


def init_joysticks() -> list[pygame.joystick.Joystick]:
    if not pygame.joystick.get_init():
        pygame.joystick.init()
    joys: list[pygame.joystick.Joystick] = []
    for i in range(pygame.joystick.get_count()):
        try:
            j = pygame.joystick.Joystick(i)
            j.init()
            joys.append(j)
        except pygame.error:
            continue
    return joys


def k7_k8_exit_held(joys: list[pygame.joystick.Joystick]) -> bool:
    for j in joys:
        try:
            if j.get_numbuttons() >= 8 and j.get_button(6) and j.get_button(7):
                return True
        except pygame.error:
            continue
    return False


def read_joy_dirs(joys: list[pygame.joystick.Joystick], deadzone: float = 0.45) -> set[str]:
    dirs: set[str] = set()
    for j in joys:
        try:
            if j.get_numaxes() >= 2:
                x, y = j.get_axis(0), j.get_axis(1)
                if x < -deadzone:
                    dirs.add("LEFT")
                elif x > deadzone:
                    dirs.add("RIGHT")
                if y < -deadzone:
                    dirs.add("UP")
                elif y > deadzone:
                    dirs.add("DOWN")
            if j.get_numhats() > 0:
                hx, hy = j.get_hat(0)
                if hx < 0:
                    dirs.add("LEFT")
                elif hx > 0:
                    dirs.add("RIGHT")
                if hy > 0:
                    dirs.add("UP")
                elif hy < 0:
                    dirs.add("DOWN")
        except pygame.error:
            continue
    return dirs


def load_mono_font(size: int) -> pygame.font.Font:
    for name in ("consolas", "dejavusansmono", "liberationmono", "couriernew"):
        path = pygame.font.match_font(name, bold=True)
        if path:
            return pygame.font.Font(path, max(12, size))
    return pygame.font.SysFont("monospace", max(12, size), bold=True)


def run(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    pygame.init()
    sfx = TerminalAudio()
    sfx.init()

    use_fullscreen = not args.windowed
    if args.resolution:
        size = parse_resolution(args.resolution)
    elif use_fullscreen:
        info = pygame.display.Info()
        size = (info.current_w or 1280, info.current_h or 720)
    else:
        size = (1280, 720)

    flags = pygame.FULLSCREEN if use_fullscreen else pygame.RESIZABLE
    surface = pygame.display.set_mode(size, flags)
    pygame.display.set_caption("FABRIKEN - VÄSTERÅS ÅNGKRAFTVERK")
    pygame.mouse.set_visible(not use_fullscreen)

    joys = init_joysticks()
    game = RobCoTerminal()
    clock = pygame.time.Clock()

    held_dirs: dict[str, int] = {}
    prev_joy_dirs: set[str] = set()
    repeat_delay = 240
    repeat_interval = 85

    scanlines_cache: tuple[tuple[int, int], pygame.Surface] | None = None
    running = True

    while running:
        now_ms = pygame.time.get_ticks()
        events = pygame.event.get()
        actions: list[str] = []

        for ev in events:
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.VIDEORESIZE and not use_fullscreen:
                surface = pygame.display.set_mode((max(640, ev.w), max(480, ev.h)), pygame.RESIZABLE)
            elif ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
                joys = init_joysticks()
            elif ev.type == pygame.JOYBUTTONDOWN:
                if k7_k8_exit_held(joys):
                    running = False
                    break
                if ev.button in (0, 6):  # K1 or K7
                    actions.append("SELECT")
                elif ev.button == 5:  # K6
                    sfx.muted = not sfx.muted
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE or (ev.key == pygame.K_q and (ev.mod & pygame.KMOD_CTRL)):
                    running = False
                    break
                elif ev.key == pygame.K_m:
                    sfx.muted = not sfx.muted
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    actions.append("SELECT")
                elif ev.key in (pygame.K_UP, pygame.K_w):
                    actions.append("UP")
                    held_dirs["UP"] = now_ms + repeat_delay
                elif ev.key in (pygame.K_DOWN, pygame.K_s):
                    actions.append("DOWN")
                    held_dirs["DOWN"] = now_ms + repeat_delay
                elif ev.key in (pygame.K_LEFT, pygame.K_a):
                    actions.append("LEFT")
                    held_dirs["LEFT"] = now_ms + repeat_delay
                elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                    actions.append("RIGHT")
                    held_dirs["RIGHT"] = now_ms + repeat_delay
                elif args.keypad6:
                    if ev.key in (pygame.K_2, pygame.K_KP2):
                        actions.append("UP")
                    elif ev.key in (pygame.K_5, pygame.K_KP5):
                        actions.append("DOWN")
                    elif ev.key in (pygame.K_4, pygame.K_KP4):
                        actions.append("LEFT")
                    elif ev.key in (pygame.K_6, pygame.K_KP6):
                        actions.append("RIGHT")
                    elif ev.key in (pygame.K_1, pygame.K_KP1, pygame.K_3, pygame.K_KP3):
                        actions.append("SELECT")

        if not running or k7_k8_exit_held(joys):
            break

        cur_joy_dirs = read_joy_dirs(joys)
        for d in cur_joy_dirs - prev_joy_dirs:
            actions.append(d)
            held_dirs[d] = now_ms + repeat_delay
        prev_joy_dirs = cur_joy_dirs

        keys = pygame.key.get_pressed()
        kb_map = {
            "UP": keys[pygame.K_UP] or keys[pygame.K_w],
            "DOWN": keys[pygame.K_DOWN] or keys[pygame.K_s],
            "LEFT": keys[pygame.K_LEFT] or keys[pygame.K_a],
            "RIGHT": keys[pygame.K_RIGHT] or keys[pygame.K_d],
        }
        for d in list(held_dirs.keys()):
            if d not in cur_joy_dirs and not kb_map.get(d, False):
                held_dirs.pop(d, None)
            elif now_ms >= held_dirs[d]:
                actions.append(d)
                held_dirs[d] = now_ms + repeat_interval

        for act in actions:
            if act == "UP":
                game.move_cursor(0, -1)
                sfx.play("blip")
            elif act == "DOWN":
                game.move_cursor(0, 1)
                sfx.play("blip")
            elif act == "LEFT":
                game.move_cursor(-1, 0)
                sfx.play("blip")
            elif act == "RIGHT":
                game.move_cursor(1, 0)
                sfx.play("blip")
            elif act == "SELECT":
                game.activate_selection(sfx)

        # Render CRT terminal
        w, h = surface.get_size()
        surface.fill(BG_COLOR)

        margin = max(20, int(min(w, h) * 0.04))
        bezel = pygame.Rect(margin, margin, w - margin * 2, h - margin * 2)
        pygame.draw.rect(surface, CRT_PANEL, bezel, border_radius=16)
        pygame.draw.rect(surface, CRT_DIM, bezel, width=3, border_radius=16)

        font_sz = max(14, int(bezel.h * 0.032))
        font = load_mono_font(font_sz)
        font_sm = load_mono_font(max(11, int(font_sz * 0.78)))
        char_w = font.size("M")[0]
        line_h = font.get_height() + 4

        px = bezel.x + max(24, int(bezel.w * 0.04))
        py = bezel.y + max(20, int(bezel.h * 0.04))

        # Header
        surface.blit(font.render("MANÖVERKONTROLLSYSTEM - VÄSTERÅS ÅNGKRAFTVERK", True, CRT_BRIGHT), (px, py))
        py += line_h
        stats = f"TERMINALER: {game.terminals_hacked}   POÄNG: {game.score}   ORDLÄNGD: {game.word_length}"
        surface.blit(font_sm.render(stats, True, CRT_MID), (px, py))
        py += line_h + 4

        blocks = " ".join(["█"] * game.attempts)
        att_col = RED_LOCK if game.attempts <= 1 else CRT_BRIGHT
        surface.blit(font.render(f"ATTEMPTS REMAINING: {blocks}", True, att_col), (px, py))
        py += int(line_h * 1.4)

        if game.state == "PLAYING":
            sel_indices, sel_token = game.get_selection()
            sel_set = set(sel_indices)

            col1_x = px
            col2_x = px + char_w * 21
            log_x = px + char_w * 42

            for row in range(game.ROWS):
                ry = py + row * line_h
                addr1 = f"0x{game.address + row * 12:04X}"
                addr2 = f"0x{game.address + 192 + row * 12:04X}"
                surface.blit(font.render(addr1, True, CRT_MID), (col1_x, ry))
                surface.blit(font.render(addr2, True, CRT_MID), (col2_x, ry))

                for c in range(game.COLS_PER_SIDE):
                    idx1 = row * game.COLS_PER_SIDE + c
                    cx1 = col1_x + (7 + c) * char_w
                    if idx1 in sel_set:
                        pygame.draw.rect(surface, CRT_BRIGHT, (cx1, ry, char_w, font.get_height()))
                        surface.blit(font.render(game.cells[idx1], True, BG_COLOR), (cx1, ry))
                    else:
                        surface.blit(font.render(game.cells[idx1], True, CRT_BRIGHT), (cx1, ry))

                    idx2 = 192 + row * game.COLS_PER_SIDE + c
                    cx2 = col2_x + (7 + c) * char_w
                    if idx2 in sel_set:
                        pygame.draw.rect(surface, CRT_BRIGHT, (cx2, ry, char_w, font.get_height()))
                        surface.blit(font.render(game.cells[idx2], True, BG_COLOR), (cx2, ry))
                    else:
                        surface.blit(font.render(game.cells[idx2], True, CRT_BRIGHT), (cx2, ry))

            # Side terminal log
            for i, ln in enumerate(game.side_log[-14:]):
                if log_x + font.size(ln)[0] < bezel.right - 16:
                    surface.blit(font.render(ln, True, CRT_MID), (log_x, py + i * line_h))

            blink = "█" if (now_ms // 450) % 2 == 0 else " "
            prompt_y = py + (game.ROWS - 1) * line_h
            if log_x < bezel.right - 120:
                surface.blit(font.render(f">{sel_token}{blink}", True, CRT_BRIGHT), (log_x, prompt_y))
        elif game.state == "GRANTED":
            cy = bezel.centery - line_h * 2
            t1 = font.render("PASSWORD ACCEPTED - ACCESS GRANTED", True, CRT_BRIGHT)
            t2 = font.render(f"POÄNG: {game.score}  •  TRYCK K1 / K7 FÖR NÄSTA TERMINAL", True, AMBER_WARN)
            surface.blit(t1, (bezel.centerx - t1.get_width() // 2, cy))
            surface.blit(t2, (bezel.centerx - t2.get_width() // 2, cy + line_h * 2))
        else:
            cy = bezel.centery - line_h * 2
            t1 = font.render("TERMINAL LOCKED", True, RED_LOCK)
            t2 = font.render("PLEASE CONTACT ADMINISTRATOR", True, RED_LOCK)
            t3 = font_sm.render(f"LÖSENORD VAR: {game.password}  •  K1 / K7 = STARTA OM", True, AMBER_WARN)
            surface.blit(t1, (bezel.centerx - t1.get_width() // 2, cy))
            surface.blit(t2, (bezel.centerx - t2.get_width() // 2, cy + line_h))
            surface.blit(t3, (bezel.centerx - t3.get_width() // 2, cy + line_h * 3))

        # Footer controls strip
        mute_lbl = "LJUD: AV" if sfx.muted else "LJUD: PÅ"
        foot = font_sm.render(
            f"SPAK: Flytta   •   K1/K7: Välj   •   K6: {mute_lbl}   •   K7+K8: Avsluta till meny",
            True,
            CRT_MID,
        )
        surface.blit(foot, (px, bezel.bottom - foot.get_height() - 14))

        # Subtle CRT scanlines
        if scanlines_cache is None or scanlines_cache[0] != (w, h):
            sl = pygame.Surface((w, h), pygame.SRCALPHA)
            for y in range(0, h, 3):
                pygame.draw.line(sl, (0, 0, 0, 42), (0, y), (w, y))
            scanlines_cache = ((w, h), sl)
        surface.blit(scanlines_cache[1], (0, 0))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
