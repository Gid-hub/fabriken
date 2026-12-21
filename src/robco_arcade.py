from __future__ import annotations

import argparse
import array
import json
import math
import os
from pathlib import Path
import random
import time

import pygame

ROOT_DIR = Path(__file__).resolve().parent.parent
WORDLIST_CANDIDATES = [
    ROOT_DIR / "src" / "svenska_vanligaste_ord.txt",
    ROOT_DIR / "src" / "google-10000-english-usa-no-swears.txt",
    ROOT_DIR / "venv" / "google-10000-english-usa-no-swears.txt",
]
SOUND_DIR = ROOT_DIR / "src" / "sound"
HIGHSCORES_PATH = ROOT_DIR / "data" / "highscores.json"
ASSETS_DIR = ROOT_DIR / "assets"
_ENDING_SPLASH_CACHE: dict[tuple[str, int, int], pygame.Surface] = {}

BG_COLOR = (12, 8, 2)
CRT_PANEL = (20, 13, 4)
CRT_BRIGHT = (255, 176, 0)
CRT_MID = (195, 128, 0)
CRT_DIM = (105, 68, 0)
AMBER_WARN = (255, 220, 110)
RED_LOCK = (255, 72, 72)

TIMEOUT_SECONDS = 30.0
HIGHSCORE_DISPLAY_SECONDS = 10.0
USERS_VISIBLE_ROWS = 14

BOOT_LINES = [
    "High Quantum Industries (TM) Boot Agent v2.3",
    "Copyright 1917 High Quantum Industries",
    "Developed for Västerås Steam Power Plant",
    "",
    "System BIOS v4.2 initializing...",
    "Performing POST... [OK]",
    "Memory check: 8192MB OK",
    "CPU: QuantumCore QX-99 detected",
    "Configuring system bus... [OK]",
    "Loading kernel modules... [OK]",
    "Initializing sound subsystem... [OK]",
    "Initializing Quantum Entanglement Link... [OK]",
    "Monitoring boiler pressure gradients... [OK]",
    "Validating heat exchanger efficiency... [OK]",
    "Initializing steam flow regulators... [OK]",
    "Calibrating quantum thermal actuators... [OK]",
    "Insinuating Unit4 is better than Visma... [FAILED]",
    "Accepting this is why we cannot have nice things... [OK]",
    "Loading operational software...",
]

AUTHORIZED_USERS: list[tuple[str, str]] = [
    ("P.Pfeiffer", "mot0r_pump"),
    ("R.Bergström", "vent1l_5kruv"),
    ("G.Betts", "tryck_s3nsor"),
    ("A.Blomqist", "ledning_r0r"),
    ("E.Hornedal", "kr4ft_box"),
    ("H.Nilsson", "sign4l_kab3l"),
    ("K.Johansson", "lag3r_hjul"),
    ("O.Pfeiffer", "sp4k_4rm"),
    ("R.Olsson", "skiva_pl4tt"),
    ("T.Bergquist", "bryt4re_lju5"),
    ("S.Gustafsson", "skruv_mejs3l"),
    ("E.Löfgren", "plint_koppl1ng"),
    ("V.Fridlund", "k0ntakt_stift"),
    ("G.Eriksson", "k4b3l_trumm4"),
    ("L.Andersson", "r4tt_ax3l"),
    ("G.Albertsson", "skydd_luck4"),
    ("G.Wahlström", "bult_mutt3r"),
    ("O.Hagström", "plugg_hyls4"),
    ("Å.Karlsson", "ventil_fj3d3r"),
    ("S.Jonasson", "sp0le_kyld"),
    ("B.Jonsson", "kylare_r0r"),
    ("R.Ryden", "mot0r_skydd"),
    ("I.Eriksson", "kabel_slang"),
    ("C.Forslund", "kontakt_bryt4r"),
    ("J.Jonsson", "plint_skr1v"),
    ("P.O.Nilsson", "l3dning_koppl1ng"),
    ("L.Anehag", "r4tt_hjul"),
    ("B.Hellgren", "bu17_skruv"),
    ("B.Larsson", "plu66_lucka"),
    ("G.Stålgren", "sp0le_trumma"),
    ("E.Nord", "skiva_4x3l"),
    ("T.Bäckman", "kraft_pl1nt"),
    ("Å.Tjäder", "signal_b0x"),
    ("M.Zangelin", "l4ger_4rm"),
    ("A.Franzén", "ledning_fj3d3r"),
    ("L.Björkman", "m0t0r_kylning"),
    ("A.Liljeborg", "k0ntakt_slang"),
    ("S.Hallberg", "bryt4re_stift"),
    ("H.Pettersson", "spak_pl4tt"),
    ("R.Westerlund", "5kydd_hju1"),
    ("H.Bokvist", "r4tt_mutt3r"),
    ("E.Bokgren", "sp0le_skruv"),
    ("N.Dahlbäck", "plint_hyl54"),
    ("B.Eriksson", "bult_koppl1ng"),
    ("N.Wegemo", "kr4f7_lucka"),
    ("E.Zettergren", "signal_trumma"),
    ("M.Centerskog", "sp013_b0x"),
    ("H.Backéus", "skruv_fj3d3r"),
    ("B.Björk", "ledning_mejs3l"),
    ("G.Rönngren", "kontakt_r0r"),
    ("S.Lindberg", "m0t0r_stif7"),
    ("A.Lind", "kr4f7_hyl54"),
    ("L.Björk", "p1u66_5kydd"),
    ("T.Danielsson", "bu17_ky1"),
    ("I.Gradin", "r4tt_b0x"),
    ("O.Jakobsson", "5p4k_luck4"),
]

MENU_OPTIONS = [
    "> Systemstatus",
    "> Utför underhållskontroller",
    "> Visa systemhändelser",
    "> Visa auktoriserad användardata",
    "> Starta om systemet",
    "> Logga ut",
]

INITIAL_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZÅÄÖ"

DEFAULT_HIGHSCORES: list[dict] = [
    {"name": "P.PFEIFFER", "score": 4500, "level": 3},
    {"name": "R.BERGSTRÖM", "score": 3100, "level": 2},
    {"name": "E.HORNEDAL", "score": 2200, "level": 2},
    {"name": "Å.TJÄDER", "score": 1400, "level": 1},
    {"name": "H.BOKVIST", "score": 800, "level": 1},
]

ANOMALOUS_PASSWORDS = [
    "c0ld_play",
    "k4ff3_paus",
    "d1sc0_1917",
    "sn0_gubbe",
    "k4tt_mat",
    "b4n4n_kaka",
]

ANOMALOUS_LOG_TEMPLATES = [
    "[{ts}] ???  - Obehörig koppling från {next_room} ({user})",
    "[{ts}] ???  - Manuell spjällöppning mot {next_room} ({user})",
    "[{ts}] ???  - Nattlig överstyrning i {next_room} ({user})",
]

LEVELS: list[dict] = [
    {"name": "ÅNGPANNAN", "subtitle": "Kontrollterminal till ångpannan", "word_len": 5, "secret_in": "USERS"},
    {"name": "TURBINHALLEN", "subtitle": "Nedre turbinhallen — Spärrad sektion", "word_len": 5, "secret_in": "LOGS"},
    {"name": "KOLKROSSEN", "subtitle": "Kolkrossen — Nattskiftets manöverbord", "word_len": 6, "secret_in": "STATUS"},
    {"name": "TRANSFORMATORVALVET", "subtitle": "Transformatorvalvet — Högspänningszon", "word_len": 6, "secret_in": "USERS"},
    {"name": "KYLVATTENTUNNELN", "subtitle": "Kylvattentunneln — Djupnivå", "word_len": 6, "secret_in": "LOGS"},
    {"name": "AKUSTIKKAMMAREN", "subtitle": "Akustikkammaren — Oregistrerad sektion", "word_len": 7, "secret_in": "STATUS"},
    {"name": "MAGNETSPOLEN", "subtitle": "Magnetspolen — Klassificerad fältmodul", "word_len": 7, "secret_in": "USERS"},
    {"name": "FASKAMMAREN", "subtitle": "Faskammaren — Subatomär stabilisering", "word_len": 7, "secret_in": "LOGS"},
    {"name": "TIDSANKARET", "subtitle": "Tidsankaret — Kronosynk 1917", "word_len": 8, "secret_in": "STATUS"},
    {"name": "KVANTKÄRNAN", "subtitle": "Kvantkärnan — Utomdimensionell nod", "word_len": 8, "secret_in": "FINAL"},
]

ENDING_VARIANTS: list[dict[str, str]] = [
    {
        "subtitle": "ARKIV 1917 — DEN FRUSNA SEKUNDEN",
        "intro": "Spåret från {user} ledde ända ner till kraftverkets djup.",
        "quote": "\"Ångturbinen i Västerås drivs inte av kol — den fångar en frusen sekund från november 1917 via QuantumCore QX-99 och Graviton-stabilisatorn.\"",
        "image": "ending_splash.jpg",
    },
    {
        "subtitle": "ARKIV 1917 — ÖVERHETEN PÅ GÅNGBRON",
        "intro": "{user} försökte stänga av kryokylningen, men något annat tog över skiftet.",
        "quote": "\"Nattskiftet på gångbron är inte mänskligt. Vi överlämnade manuella ventiler till våra mekaniska överherrar redan vintern 1917.\"",
        "image": "ending_overlord.jpg",
    },
    {
        "subtitle": "ARKIV 1917 — KRONOSYNK-LÄCKAN",
        "intro": "Genom {user}s hemliga koppling hittade du var all förlorad tid tar vägen.",
        "quote": "\"Varje gång ChronoSync-modulen kalibreras försvinner tre sekunder ur stadens klockor och lagras som ren ånga i pannrummet.\"",
        "image": "ending_chronosync.jpg",
    },
    {
        "subtitle": "ARKIV 1917 — MÄSSINGSNANITERNA",
        "intro": "I {user}s personalliggare låg nyckeln till varför rören aldrig rostar.",
        "quote": "\"Nanitsvärmen från High Quantum Industries reparerar inte bara pannan — den håller sakta på att bygga om hela Västerås underifrån.\"",
        "image": "ending_nanites.jpg",
    },
    {
        "subtitle": "ARKIV 1917 — UNIT4-INCIDENTEN",
        "intro": "Bakom {user}s konto gömde sig den verkliga orsaken till nödstoppet.",
        "quote": "\"Någon påstod i systemkärnan att Unit4 var bättre än Visma. Graviton-stabilisatorn slog bakut och låste hela kammaren till 1917.\"",
        "image": "ending_unit4.jpg",
    },
]

FALLBACK_WORDS = [
    "PANNA", "ÅNGA", "VENTIL", "TRYCK", "KRAFT", "KABEL", "SKRUV",
    "LAGER", "BRYTARE", "SIGNAL", "LEDNING", "KYLARE", "TURBIN",
    "GNISTA", "KOLV", "AXEL", "MUTTER", "KOPPLING", "SEKTOR", "SYSTEM",
]


class TerminalAudio:
    """Loads original .wav sounds with synthesized fallback."""

    def __init__(self) -> None:
        self.muted = False
        self.enabled = False
        self.blip: pygame.mixer.Sound | None = None
        self.good: pygame.mixer.Sound | None = None
        self.bad: pygame.mixer.Sound | None = None
        self.dud: pygame.mixer.Sound | None = None
        self.reset: pygame.mixer.Sound | None = None
        self.tick: pygame.mixer.Sound | None = None
        self.hum: pygame.mixer.Sound | None = None
        self.hum_channel: pygame.mixer.Channel | None = None

    def init(self) -> None:
        if os.environ.get("SDL_AUDIODRIVER") == "dummy":
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            self.blip = self._tone(340.0, 0.025, 0.09)
            self.good = self._load_wav("passgood.wav") or self._chord([523.25, 659.25, 783.99], 0.22, 0.18)
            self.bad = self._load_wav("passbad.wav") or self._tone(160.0, 0.18, 0.20, square=True)
            self.dud = self._load_wav("passdud.wav") or self._tone(440.0, 0.09, 0.15)
            self.reset = self._load_wav("passreset.wav") or self._chord([440.0, 587.33], 0.16, 0.16)
            self.tick = self._tone(280.0, 0.022, 0.08, square=False)
            self.hum = self._generator_hum(dur_s=2.0, vol=0.10)
            self.hum_channel = self.hum.play(loops=-1)
            self.enabled = True
        except Exception:
            self.enabled = False

    def toggle_mute(self) -> None:
        self.muted = not self.muted
        if self.hum_channel is not None:
            try:
                self.hum_channel.set_volume(0.0 if self.muted else 1.0)
            except Exception:
                pass

    def stop(self) -> None:
        if self.hum_channel is not None:
            try:
                self.hum_channel.stop()
            except Exception:
                pass

    @staticmethod
    def _generator_hum(dur_s: float = 2.0, vol: float = 0.10) -> pygame.mixer.Sound:
        rate = 22050
        n = max(1, int(rate * dur_s))
        buf = array.array("h")
        rng = random.Random(1917)
        lp1 = 0.0
        lp2 = 0.0
        for i in range(n):
            t = i / rate
            # Deep 36 Hz underground generator drone + 54 Hz sub-fifth + subtle 72 Hz warmth
            mod = 0.86 + 0.14 * math.sin(2.0 * math.pi * 0.5 * t)
            wave = (
                0.70 * math.sin(2.0 * math.pi * 36.0 * t)
                + 0.22 * math.sin(2.0 * math.pi * 54.0 * t)
                + 0.08 * math.sin(2.0 * math.pi * 72.0 * t)
            )
            # 2-stage deep low-pass filtered boiler rumble (zero high-frequency hiss)
            lp1 = lp1 * 0.992 + rng.uniform(-1.0, 1.0) * 0.008
            lp2 = lp2 * 0.985 + lp1 * 0.015
            sample = (wave * mod + lp2 * 0.9) * vol * 32767
            buf.append(int(max(-32767, min(32767, sample))))
        return pygame.mixer.Sound(buffer=buf)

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


def _pick_related_words(pool: list[str], num_words: int) -> tuple[list[str], str]:
    unique = list(dict.fromkeys(pool))
    if len(unique) <= num_words:
        chosen = list(unique)
        random.shuffle(chosen)
        return chosen, random.choice(chosen)

    password = random.choice(unique)
    others = [w for w in unique if w != password]
    random.shuffle(others)

    tier2: list[str] = []
    tier1: list[str] = []
    tier0: list[str] = []
    for w in others:
        likes = sum(1 for a, b in zip(w, password) if a == b)
        if likes >= 2:
            tier2.append(w)
        elif likes == 1:
            tier1.append(w)
        else:
            tier0.append(w)

    picked = [password] + (tier2 + tier1 + tier0)[: max(0, num_words - 1)]
    random.shuffle(picked)
    return picked, password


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


def load_highscores() -> list[dict]:
    if HIGHSCORES_PATH.is_file():
        try:
            loaded = json.loads(HIGHSCORES_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, list) and loaded:
                loaded.sort(key=lambda x: int(x.get("score", 0)), reverse=True)
                return loaded[:5]
        except Exception:
            pass
    return [dict(item) for item in DEFAULT_HIGHSCORES]


def qualifies_for_highscore(score: int) -> bool:
    if score <= 0:
        return False
    board = load_highscores()
    if len(board) < 5:
        return True
    return score > int(board[-1].get("score", 0))


def insert_highscore(initials: str, score: int, level_reached: int) -> list[dict]:
    board = load_highscores()
    board.append({"name": initials, "score": int(score), "level": int(level_reached)})
    board.sort(key=lambda x: int(x.get("score", 0)), reverse=True)
    board = board[:5]
    try:
        HIGHSCORES_PATH.parent.mkdir(parents=True, exist_ok=True)
        HIGHSCORES_PATH.write_text(json.dumps(board, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return board


class FabrikenTerminal:
    """Authentic Västerås Ångkraftverk terminal with silent scoring & Förslag A secret progression."""

    ROWS = 16
    COLS_PER_SIDE = 12
    TOTAL_CELLS = ROWS * COLS_PER_SIDE * 2  # 384

    def __init__(self) -> None:
        self.words_by_len = load_words_by_length()
        self.silent_score = 0
        self.level = 1  # 1=Ångpannan, 2=Pannrum 0 (Bokgren), 3=Källarvalv 0

        self.screen = "BOOT"  # BOOT | HACK | LOCKED | MENU | DOSSIER | ENDING | REBOOTING
        self.boot_idx = 0
        self.next_boot_t = time.monotonic() + 0.12

        # Hack state
        self.address = 0xF000
        self.attempts = 4
        self.word_length = 5
        self.num_words = 12
        self.cells: list[str] = []
        self.word_starts: list[int] = []
        self.password = ""
        self.used_bonuses: set[int] = set()
        self.side_log: list[str] = []
        self.cur_col = 0
        self.cur_row = 0
        self.locked_until = 0.0

        # Menu & subviews
        self.menu_sel = 0
        self.submenu = "INDEX"  # INDEX | STATUS | MAINTENANCE | LOGS | USERS
        self.menu_entry_t = 0.0
        self.menu_time_bonus = 0.0
        self.menu_compensated: set[str] = set()
        self.maintenance_start_t: float | None = None
        self.maintenance_done_str: str | None = None
        self.maintenance_hint: str = ""
        self.logs_start_t = 0.0
        self.log_sel = 0
        self.user_sel = 0
        self.user_scroll = 0
        self.user_notice = ""
        self.status_sel = 0
        self.level_secret_in: str = "USERS"
        self._last_tick_sec: int = -1

        # Secret dossier / ending / highscore entry
        self.dossier_kind = ""  # BOKGREN | LOG0 | ARKIV
        self.dossier_sel = 0
        self.secrets_found: set[str] = set()
        self.reboot_until = 0.0
        self.hs_initials = ["A", "A", "A"]
        self.hs_slot = 0
        self.hs_board: list[dict] = load_highscores()
        self.hs_saved_name = ""
        self.hs_board_until = 0.0
        self.ending_variant: dict[str, str] = ENDING_VARIANTS[0]

        # Per-run randomized secrets & live time-based score
        self.run_users: list[tuple[str, str]] = []
        self.secret_user_name = "Bokgren"
        self.secret_user_pwd = "c0ld_play"
        self.secret_log_entry = ""
        self.secret_log_pos = 4
        self.level_start_t = time.monotonic()
        self._randomize_run_secrets()

    def current_level_info(self) -> dict:
        idx = (self.level - 1) % len(LEVELS)
        return LEVELS[idx]

    def next_room_name(self) -> str:
        return LEVELS[self.level % len(LEVELS)]["name"]

    def _randomize_run_secrets(self) -> None:
        users = list(AUTHORIZED_USERS)
        idx = random.randrange(len(users))
        orig_name, _ = users[idx]
        stripped_name = orig_name.split(".", 1)[-1] if "." in orig_name else orig_name
        weird_pwd = random.choice(ANOMALOUS_PASSWORDS)
        users[idx] = (stripped_name, weird_pwd)
        self.run_users = users
        self.secret_user_name = stripped_name
        self.secret_user_pwd = weird_pwd

        ts = f"{random.randint(1, 4):02d}:{random.randint(0, 59):02d}:{random.randint(0, 59):02d}"
        tmpl = random.choice(ANOMALOUS_LOG_TEMPLATES)
        self.secret_log_entry = tmpl.format(ts=ts, user=self.secret_user_name, next_room=self.next_room_name())
        self.secret_log_pos = random.randint(1, 4)

    def live_time_bonus(self) -> int:
        if self.screen not in ("HACK", "MENU"):
            return 0
        elapsed = max(0.0, time.monotonic() - self.level_start_t)
        return max(0, int(500 - elapsed * 8.0))

    def menu_timeout_seconds(self) -> float:
        return max(5.0, TIMEOUT_SECONDS - (self.level - 1) * 2.0)

    def effective_menu_timeout(self) -> float:
        return self.menu_timeout_seconds() + self.menu_time_bonus

    def current_display_score(self) -> int:
        return self.silent_score + self.live_time_bonus()

    def start_new_run(self) -> None:
        self.silent_score = 0
        self.level = 1
        self.secrets_found.clear()
        self.maintenance_start_t = None
        self.maintenance_done_str = None
        self._randomize_run_secrets()
        self.boot_idx = 0
        self.next_boot_t = time.monotonic() + 0.10
        self.screen = "BOOT"

    def init_hack_level(self, level: int) -> None:
        self.level = max(1, level)
        self.level_start_t = time.monotonic()
        self._randomize_run_secrets()
        lvl_info = self.current_level_info()
        self.word_length = int(lvl_info["word_len"])
        if lvl_info["secret_in"] == "FINAL":
            self.level_secret_in = "FINAL"
        else:
            self.level_secret_in = random.choice(["USERS", "LOGS", "STATUS"])
        self.maintenance_hint = ""

        available = [k for k, v in self.words_by_len.items() if len(v) >= self.num_words]
        if self.word_length not in available and available:
            self.word_length = min(available, key=lambda k: abs(k - self.word_length))

        pool = self.words_by_len.get(self.word_length, FALLBACK_WORDS)
        chosen, self.password = _pick_related_words(pool, self.num_words)

        junk = list("!@#$%^&*()-_=+|;:,.?/")
        self.cells = [random.choice(junk) for _ in range(self.TOTAL_CELLS)]
        self.word_starts = []

        slots = self.ROWS * 2
        chosen_rows = sorted(random.sample(range(slots), min(len(chosen), slots)))
        occupied_rows: set[int] = set(chosen_rows)
        for word, row_slot in zip(chosen, chosen_rows):
            side_offset = 0 if row_slot < self.ROWS else 192
            local_row = row_slot % self.ROWS
            start_in_row = random.randint(0, max(0, self.COLS_PER_SIDE - len(word)))
            idx = side_offset + local_row * self.COLS_PER_SIDE + start_in_row
            for i, ch in enumerate(word):
                self.cells[idx + i] = ch
            if word != self.password:
                self.word_starts.append(idx)

        # Guarantee 3-5 matching bracket pairs on free rows
        free_rows = [r for r in range(slots) if r not in occupied_rows]
        random.shuffle(free_rows)
        bracket_pairs = [("(", ")"), ("[", "]"), ("{", "}"), ("<", ">")]
        for r_slot in free_rows[: random.randint(3, 5)]:
            side_offset = 0 if r_slot < self.ROWS else 192
            local_row = r_slot % self.ROWS
            span = random.randint(2, 5)
            start_c = random.randint(0, self.COLS_PER_SIDE - span - 1)
            base = side_offset + local_row * self.COLS_PER_SIDE + start_c
            op, cl = random.choice(bracket_pairs)
            self.cells[base] = op
            self.cells[base + span] = cl

        self.address = random.randint(0x1000, 0xFE00) & ~0xF
        self.attempts = 4
        self.used_bonuses.clear()
        sec_label = lvl_info["name"]
        self.side_log = [f"SEKTOR: {sec_label}", "INVÄNTAR LÖSEN...", ""]
        self.cur_col = 0
        self.cur_row = 0
        self.screen = "HACK"

    def enter_menu(self) -> None:
        self.screen = "MENU"
        self.submenu = "INDEX"
        self.menu_sel = 0
        self.menu_entry_t = time.monotonic()
        self.menu_time_bonus = 0.0
        self.menu_compensated.clear()
        self.user_sel = 0
        self.user_scroll = 0
        self.user_notice = ""
        self.log_sel = 0
        self.status_sel = 0

    def cursor_index(self) -> int:
        if self.cur_col < self.COLS_PER_SIDE:
            return self.cur_row * self.COLS_PER_SIDE + self.cur_col
        return 192 + self.cur_row * self.COLS_PER_SIDE + (self.cur_col - self.COLS_PER_SIDE)

    def _set_cursor_from_index(self, idx: int) -> None:
        if idx < 192:
            self.cur_row = idx // self.COLS_PER_SIDE
            self.cur_col = idx % self.COLS_PER_SIDE
        else:
            rem = idx - 192
            self.cur_row = rem // self.COLS_PER_SIDE
            self.cur_col = self.COLS_PER_SIDE + (rem % self.COLS_PER_SIDE)

    def jump_to_next_token(self) -> bool:
        """Jump cursor to next word or unused bracket pair."""
        cur_idx = self.cursor_index()
        cur_indices, _ = self.get_selection()
        skip_until = max(cur_indices) if cur_indices else cur_idx

        pairs = {"(": ")", "[": "]", "{": "}", "<": ">"}
        candidates: list[int] = []
        i = 0
        while i < self.TOTAL_CELLS:
            ch = self.cells[i]
            row_end = ((i // self.COLS_PER_SIDE) + 1) * self.COLS_PER_SIDE
            if ch.isupper():
                candidates.append(i)
                while i < row_end and self.cells[i].isupper():
                    i += 1
                continue
            if ch in pairs and i not in self.used_bonuses:
                cl = pairs[ch]
                found_end = -1
                for j in range(i + 1, row_end):
                    if self.cells[j].isupper():
                        break
                    if self.cells[j] == cl:
                        found_end = j
                        break
                if found_end != -1:
                    candidates.append(i)
                    i = found_end + 1
                    continue
            i += 1

        if not candidates:
            return False
        after = [c for c in candidates if c > skip_until]
        target = after[0] if after else candidates[0]
        self._set_cursor_from_index(target)
        return True

    def get_selection(self) -> tuple[list[int], str]:
        idx = self.cursor_index()
        ch = self.cells[idx]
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
        self.side_log.append(line)
        if len(self.side_log) > 14:
            self.side_log = self.side_log[-14:]

    def _log_entries(self) -> list[tuple[str, bool]]:
        t_acc = time.strftime("%H:%M:%S", time.localtime(time.time()))
        entries: list[tuple[str, bool]] = [
            ("[03:01:15] INFO - Pannans temperatur stabil vid 85°C", False),
            ("[05:03:42] VARN - Tryckvariation upptäckt, ventiler justeras automatiskt", False),
            (f"[{t_acc}] VARN - Flertalet obehöriga åtkomstförsök avvärjda", False),
            (f"[{t_acc}] INFO - Administratörsåtkomst beviljad under tidbegränsning", False),
        ]
        if self.maintenance_done_str:
            entries.append((f"[{self.maintenance_done_str}] INFO - Underhållskontroll slutförd", False))
        if self.level_secret_in == "LOGS":
            pos = min(self.secret_log_pos, len(entries))
            entries.insert(pos, (self.secret_log_entry, True))
        return entries

    def finish_run(self) -> None:
        if qualifies_for_highscore(self.silent_score):
            self.hs_initials = ["A", "A", "A"]
            self.hs_slot = 0
            self.hs_saved_name = ""
            self.screen = "HIGHSCORE_ENTRY"
        else:
            self.hs_board = load_highscores()
            self.hs_saved_name = ""
            self.hs_board_until = time.monotonic() + HIGHSCORE_DISPLAY_SECONDS
            self.screen = "HIGHSCORE_BOARD"

    def handle_action(self, act: str, sfx: TerminalAudio) -> bool:
        """Returns False if game should exit completely."""
        if self.screen == "BOOT":
            if act == "SELECT":
                self.init_hack_level(1)
                sfx.play("blip")
            return True

        if self.screen == "LOCKED":
            if act == "SELECT":
                self.finish_run()
                sfx.play("reset")
            return True

        if self.screen == "REBOOTING":
            return True

        if self.screen == "HIGHSCORE_ENTRY":
            if act == "UP":
                idx = INITIAL_ALPHABET.find(self.hs_initials[self.hs_slot])
                self.hs_initials[self.hs_slot] = INITIAL_ALPHABET[(idx + 1) % len(INITIAL_ALPHABET)]
                sfx.play("blip")
            elif act == "DOWN":
                idx = INITIAL_ALPHABET.find(self.hs_initials[self.hs_slot])
                self.hs_initials[self.hs_slot] = INITIAL_ALPHABET[(idx - 1) % len(INITIAL_ALPHABET)]
                sfx.play("blip")
            elif act == "LEFT":
                if self.hs_slot > 0:
                    self.hs_slot -= 1
                    sfx.play("blip")
            elif act == "RIGHT":
                if self.hs_slot < 2:
                    self.hs_slot += 1
                    sfx.play("blip")
            elif act == "SELECT":
                if self.hs_slot < 2:
                    self.hs_slot += 1
                    sfx.play("blip")
                else:
                    initials = "".join(self.hs_initials)
                    self.hs_board = insert_highscore(initials, self.silent_score, self.level)
                    self.hs_saved_name = initials
                    self.hs_board_until = time.monotonic() + HIGHSCORE_DISPLAY_SECONDS
                    self.screen = "HIGHSCORE_BOARD"
                    sfx.play("good")
            return True

        if self.screen == "HIGHSCORE_BOARD":
            if act == "SELECT":
                self.start_new_run()
                sfx.play("reset")
            elif act == "BACK":
                return False
            return True

        if self.screen == "ENDING":
            if act in ("SELECT", "BACK"):
                self.finish_run()
                sfx.play("good")
            elif act == "CONTINUE":
                self.init_hack_level(self.level + 1)
                sfx.play("reset")
            return True

        if self.screen == "DOSSIER":
            if act in ("UP", "DOWN"):
                self.dossier_sel = 1 - self.dossier_sel
                sfx.play("blip")
            elif act == "BACK":
                self.enter_menu()
                sfx.play("blip")
            elif act == "SELECT":
                if self.dossier_sel == 0:
                    self.init_hack_level(self.level + 1)
                    sfx.play("reset")
                else:
                    self.enter_menu()
                    sfx.play("blip")
            return True

        if self.screen == "HACK":
            if act == "UP":
                self.cur_row = (self.cur_row - 1) % self.ROWS
                sfx.play("blip")
            elif act == "DOWN":
                self.cur_row = (self.cur_row + 1) % self.ROWS
                sfx.play("blip")
            elif act == "LEFT":
                self.cur_col = (self.cur_col - 1) % (self.COLS_PER_SIDE * 2)
                sfx.play("blip")
            elif act == "RIGHT":
                self.cur_col = (self.cur_col + 1) % (self.COLS_PER_SIDE * 2)
                sfx.play("blip")
            elif act == "JUMP":
                if self.jump_to_next_token():
                    sfx.play("blip")
            elif act == "SELECT":
                self._activate_hack(sfx)
            return True

        if self.screen == "MENU":
            return self._handle_menu_action(act, sfx)

        return True

    def _activate_hack(self, sfx: TerminalAudio) -> None:
        indices, token = self.get_selection()
        if not indices:
            return

        if self.cells[indices[0]].isupper():
            self._push_log(f">{token}")
            if token == self.password:
                self.silent_score += self.attempts * 200 + self.level * 300 + self.live_time_bonus()
                self.level_start_t = time.monotonic()
                self._push_log("Lösenord godkänt.")
                sfx.play("good")
                self.enter_menu()
                return

            likeness = sum(1 for a, b in zip(token, self.password) if a == b)
            self._push_log(">Åtkomst nekad.")
            self._push_log(f">Liknelse={likeness}")
            self.attempts -= 1
            sfx.play("bad")
            if self.attempts <= 0:
                self.screen = "LOCKED"
                self.locked_until = time.monotonic() + 6.0
            return

        if len(indices) > 1 and indices[0] not in self.used_bonuses:
            self.used_bonuses.add(indices[0])
            self._push_log(f">{token}")
            if self.word_starts and random.random() < 0.78:
                dud = random.choice(self.word_starts)
                self.word_starts.remove(dud)
                for i in range(self.word_length):
                    if dud + i < len(self.cells):
                        self.cells[dud + i] = "."
                self._push_log(">Blindgångare borttagen.")
                sfx.play("dud")
            else:
                self.attempts = 4
                self._push_log(">Försök återställda.")
                sfx.play("reset")
            return

        self._push_log(f">{token}")
        self._push_log(">Åtkomst nekad.")
        self.attempts -= 1
        sfx.play("bad")
        if self.attempts <= 0:
            self.screen = "LOCKED"
            self.locked_until = time.monotonic() + 6.0

    def _handle_menu_action(self, act: str, sfx: TerminalAudio) -> bool:
        if self.submenu == "INDEX":
            if act == "UP":
                self.menu_sel = (self.menu_sel - 1) % len(MENU_OPTIONS)
                sfx.play("blip")
            elif act == "DOWN":
                self.menu_sel = (self.menu_sel + 1) % len(MENU_OPTIONS)
                sfx.play("blip")
            elif act == "SELECT":
                if self.menu_sel == 0:
                    self.submenu = "STATUS"
                    self.status_sel = 0
                elif self.menu_sel == 1:
                    self.submenu = "MAINTENANCE"
                    self.maintenance_start_t = time.monotonic()
                    self.maintenance_done_str = time.strftime("%H:%M:%S", time.localtime())
                    if "MAINTENANCE" not in self.menu_compensated:
                        self.menu_compensated.add("MAINTENANCE")
                        self.menu_time_bonus += 2.0
                        self.silent_score += 250
                    hint_map = {
                        "USERS": "Avvikelse detekterad i personalliggaren (Användardata).",
                        "LOGS": "Okänd koppling spårad i systemhändelser (Loggar).",
                        "STATUS": "Dold energikanal aktiv under Systemstatus.",
                        "FINAL": "Kvantkärnans slutnod redo under Systemstatus.",
                    }
                    self.maintenance_hint = hint_map.get(self.level_secret_in, "")
                elif self.menu_sel == 2:
                    self.submenu = "LOGS"
                    self.logs_start_t = time.monotonic()
                    self.log_sel = 0
                    if "LOGS" not in self.menu_compensated:
                        self.menu_compensated.add("LOGS")
                        self.menu_time_bonus += 1.5
                elif self.menu_sel == 3:
                    self.submenu = "USERS"
                    self.user_notice = ""
                elif self.menu_sel == 4:
                    self.finish_run()
                elif self.menu_sel == 5:
                    self.finish_run()
                sfx.play("blip")
            return True

        if self.submenu == "USERS":
            max_vis = USERS_VISIBLE_ROWS
            if act == "UP":
                if self.user_sel > 0:
                    self.user_sel -= 1
                    if self.user_sel < self.user_scroll:
                        self.user_scroll = self.user_sel
                    self.user_notice = ""
                    sfx.play("blip")
            elif act == "DOWN":
                if self.user_sel < len(self.run_users) - 1:
                    self.user_sel += 1
                    if self.user_sel >= self.user_scroll + max_vis:
                        self.user_scroll = self.user_sel - max_vis + 1
                    self.user_notice = ""
                    sfx.play("blip")
            elif act == "BACK":
                self.submenu = "INDEX"
                sfx.play("blip")
            elif act == "SELECT":
                user, _ = self.run_users[self.user_sel]
                secret_in = self.level_secret_in
                if secret_in == "USERS" and user == self.secret_user_name:
                    key = f"LVL_{self.level}"
                    if key not in self.secrets_found:
                        self.secrets_found.add(key)
                        self.silent_score += 800 + self.level * 250 + self.live_time_bonus()
                        self.level_start_t = time.monotonic()
                    self.dossier_kind = "USERS"
                    self.dossier_sel = 0
                    self.screen = "DOSSIER"
                    sfx.play("good")
                else:
                    self.user_notice = f"Konto {user}: Standardbehörighet verifierad."
                    sfx.play("blip")
            return True

        if self.submenu == "LOGS":
            entries = self._log_entries()
            is_logs_secret = self.level_secret_in == "LOGS"
            if is_logs_secret and act == "UP":
                self.log_sel = max(0, self.log_sel - 1)
                sfx.play("blip")
            elif is_logs_secret and act == "DOWN":
                self.log_sel = min(len(entries) - 1, self.log_sel + 1)
                sfx.play("blip")
            elif act == "BACK":
                self.submenu = "INDEX"
                sfx.play("blip")
            elif act == "SELECT":
                if is_logs_secret and entries[self.log_sel][1]:
                    key = f"LVL_{self.level}"
                    if key not in self.secrets_found:
                        self.secrets_found.add(key)
                        self.silent_score += 800 + self.level * 250 + self.live_time_bonus()
                        self.level_start_t = time.monotonic()
                    self.dossier_kind = "LOGS"
                    self.dossier_sel = 0
                    self.screen = "DOSSIER"
                    sfx.play("good")
                else:
                    self.submenu = "INDEX"
                    sfx.play("blip")
            return True

        if self.submenu == "STATUS":
            secret_in = self.level_secret_in
            has_status_opt = secret_in in ("STATUS", "FINAL")
            if has_status_opt and act in ("UP", "DOWN"):
                self.status_sel = 1 - self.status_sel
                sfx.play("blip")
            elif act == "BACK":
                self.submenu = "INDEX"
                sfx.play("blip")
            elif act == "SELECT":
                if has_status_opt and self.status_sel == 0:
                    key = f"LVL_{self.level}"
                    if key not in self.secrets_found:
                        self.secrets_found.add(key)
                        self.silent_score += 800 + self.level * 250 + self.live_time_bonus()
                        self.level_start_t = time.monotonic()
                    if secret_in == "FINAL":
                        self.ending_variant = random.choice(ENDING_VARIANTS)
                        self.screen = "ENDING"
                    else:
                        self.dossier_kind = "STATUS"
                        self.dossier_sel = 0
                        self.screen = "DOSSIER"
                    sfx.play("good")
                else:
                    self.submenu = "INDEX"
                    sfx.play("blip")
            return True

        if self.submenu == "MAINTENANCE":
            if act in ("SELECT", "BACK"):
                self.submenu = "INDEX"
                sfx.play("blip")
            return True

        return True

    def tick(self) -> None:
        now = time.monotonic()
        if self.screen == "BOOT":
            if now >= self.next_boot_t:
                self.boot_idx += 1
                self.next_boot_t = now + (0.55 if self.boot_idx >= len(BOOT_LINES) else 0.11)
                if self.boot_idx > len(BOOT_LINES):
                    self.init_hack_level(1)
        elif self.screen == "LOCKED":
            if now >= self.locked_until:
                self.finish_run()
        elif self.screen == "MENU":
            if now - self.menu_entry_t >= self.effective_menu_timeout():
                self.finish_run()
        elif self.screen == "HIGHSCORE_BOARD":
            if now >= self.hs_board_until:
                self.screen = "REBOOTING"
                self.reboot_until = now + 2.0
        elif self.screen == "REBOOTING":
            if now >= self.reboot_until:
                self.start_new_run()


def parse_resolution(value: str | None, fallback: tuple[int, int] = (1280, 720)) -> tuple[int, int]:
    if not value:
        return fallback
    try:
        w_str, h_str = value.lower().split("x")
        return max(640, int(w_str)), max(480, int(h_str))
    except Exception:
        return fallback


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="FABRIKEN - Västerås Ångkraftverk")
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
    game = FabrikenTerminal()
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
                elif ev.button == 1:  # K2
                    actions.append("CONTINUE" if game.screen == "ENDING" else "JUMP")
                elif ev.button in (2, 7):  # K3 or K8
                    actions.append("BACK")
                elif ev.button == 5:  # K6
                    sfx.toggle_mute()
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_q and (ev.mod & pygame.KMOD_CTRL):
                    running = False
                    break
                elif ev.key == pygame.K_ESCAPE:
                    if game.screen in ("BOOT", "HACK"):
                        running = False
                        break
                    actions.append("BACK")
                elif ev.key == pygame.K_m:
                    sfx.toggle_mute()
                elif ev.key == pygame.K_TAB:
                    actions.append("JUMP")
                elif ev.key == pygame.K_c:
                    actions.append("CONTINUE")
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
            if not game.handle_action(act, sfx):
                running = False
                break
        if not running:
            break

        game.tick()
        if game.screen == "MENU":
            rem_s = max(0.0, game.effective_menu_timeout() - (time.monotonic() - game.menu_entry_t))
            if 0.0 < rem_s < 5.0:
                sec_int = int(rem_s)
                if sec_int != game._last_tick_sec:
                    game._last_tick_sec = sec_int
                    sfx.play("tick")
            else:
                game._last_tick_sec = -1

        # Render CRT terminal
        w, h = surface.get_size()
        surface.fill(BG_COLOR)

        margin = max(14, int(min(w, h) * 0.024))
        bezel = pygame.Rect(margin, margin, w - margin * 2, h - margin * 2)
        pygame.draw.rect(surface, CRT_PANEL, bezel, border_radius=16)

        # Crisis CRT bezel pulse when 1 attempt left or <5s in menu
        is_crisis = (game.screen == "HACK" and game.attempts == 1) or (
            game.screen == "MENU"
            and (game.effective_menu_timeout() - (time.monotonic() - game.menu_entry_t)) < 5.0
        )
        if is_crisis and (now_ms // 280) % 2 == 0:
            border_col = RED_LOCK
        else:
            border_col = CRT_DIM
        pygame.draw.rect(surface, border_col, bezel, width=3, border_radius=16)

        font_sz = max(16, min(int(bezel.h * 0.039), int(bezel.w * 0.022)))
        font = load_mono_font(font_sz)
        font_sm = load_mono_font(max(13, int(font_sz * 0.80)))
        char_w = font.size("M")[0]
        line_h = max(font.get_height() + 4, int((bezel.h - 145) / 20))

        px = bezel.x + max(20, int(bezel.w * 0.032))
        py = bezel.y + max(16, int(bezel.h * 0.028))

        _draw_screen(surface, game, bezel, px, py, font, font_sm, char_w, line_h, now_ms, sfx.muted)

        # Subtle CRT scanlines
        if scanlines_cache is None or scanlines_cache[0] != (w, h):
            sl = pygame.Surface((w, h), pygame.SRCALPHA)
            for y in range(0, h, 3):
                pygame.draw.line(sl, (0, 0, 0, 42), (0, y), (w, y))
            scanlines_cache = ((w, h), sl)
        surface.blit(scanlines_cache[1], (0, 0))

        pygame.display.flip()
        clock.tick(60)

    sfx.stop()
    pygame.quit()
    return 0


def _draw_screen(
    surface: pygame.Surface,
    game: FabrikenTerminal,
    bezel: pygame.Rect,
    px: int,
    py: int,
    font: pygame.font.Font,
    font_sm: pygame.font.Font,
    char_w: int,
    line_h: int,
    now_ms: int,
    muted: bool,
) -> None:
    if game.screen == "BOOT":
        visible = BOOT_LINES[: game.boot_idx]
        max_rows = max(6, (bezel.h - 90) // line_h)
        for ln in visible[-max_rows:]:
            surface.blit(font_sm.render(ln, True, CRT_MID), (px, py))
            py += font_sm.get_height() + 3
        _draw_footer(surface, bezel, px, font_sm, muted, "K1 / K7: Hoppa över boot   •   K7+K8: Avsluta")
        return

    if game.screen == "REBOOTING":
        t = font.render("STARTAR OM SYSTEMET...", True, CRT_BRIGHT)
        surface.blit(t, (bezel.centerx - t.get_width() // 2, bezel.centery - t.get_height() // 2))
        return

    if game.screen == "LOCKED":
        cy = bezel.centery - line_h * 2
        t1 = font.render("KOMMANDOTERMINAL LÅST", True, RED_LOCK)
        t2 = font.render("KONTAKTA SYSTEMADMINISTRATÖR", True, RED_LOCK)
        t3 = font_sm.render("TRYCK K1 / K7 FÖR OMSTART", True, AMBER_WARN)
        surface.blit(t1, (bezel.centerx - t1.get_width() // 2, cy))
        surface.blit(t2, (bezel.centerx - t2.get_width() // 2, cy + line_h))
        surface.blit(t3, (bezel.centerx - t3.get_width() // 2, cy + line_h * 3))
        _draw_footer(surface, bezel, px, font_sm, muted, "K1/K7: Starta om   •   K7+K8: Avsluta till meny")
        return

    if game.screen == "HACK":
        surface.blit(font.render("Manöverkontrollsystem för Västerås ångkraftverk", True, CRT_BRIGHT), (px, py))
        py += line_h
        surface.blit(font.render("För tillträde krävs lösenord.", True, CRT_MID), (px, py))
        py += line_h + 4
        blocks = " ".join(["█"] * game.attempts)
        att_col = RED_LOCK if game.attempts <= 1 else CRT_BRIGHT
        surface.blit(font.render(f"Försök kvar: {blocks}", True, att_col), (px, py))
        py += int(line_h * 1.4)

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

        max_log_w = max(120, bezel.right - log_x - 20)
        wrapped_log: list[str] = []
        for raw_ln in game.side_log:
            wrapped_log.extend(_wrap_mono(raw_ln, font_sm, max_log_w))
        log_row_h = font_sm.get_height() + 4
        max_log_rows = max(4, (bezel.bottom - 52 - py) // log_row_h)
        for i, ln in enumerate(wrapped_log[-max_log_rows:]):
            surface.blit(font_sm.render(ln, True, CRT_MID), (log_x, py + i * log_row_h))

        blink = "█" if (now_ms // 450) % 2 == 0 else " "
        prompt_y = py + (game.ROWS - 1) * line_h
        if log_x < bezel.right - 120:
            surface.blit(font.render(f">{sel_token}{blink}", True, CRT_BRIGHT), (log_x, prompt_y))

        _draw_score_corner(surface, bezel, font_sm, game.current_display_score())
        _draw_footer(surface, bezel, px, font_sm, muted, "SPAK: Flytta   •   K1/K7: Välj   •   K2: Hoppa   •   K7+K8: Avsluta")
        return

    if game.screen == "DOSSIER":
        surface.blit(font.render("SEKRETESSBELAGD AKT // VÄSTERÅS ÅNGKRAFTVERK", True, AMBER_WARN), (px, py))
        py += line_h * 2
        next_room = game.next_room_name()
        if game.dossier_kind == "USERS":
            lines = [
                "AVVIKELSE UPPTÄCKT I PERSONALLIGGAREN:",
                f"  KONTO     : {game.secret_user_name} (saknar förnamnsinitial)",
                f"  LÖSENORD  : {game.secret_user_pwd}",
                f"  BEHÖRIGHET: {next_room} — SPÄRRAD SEKTION",
                "",
                "Notering: Oregistrerat konto använt nattetid för att öppna",
                f"tillträde vidare mot {next_room}.",
            ]
        elif game.dossier_kind == "LOGS":
            lines = [
                "AVVIKELSE UPPTÄCKT I SYSTEMHÄNDELSER:",
                f"  LOGGPOST  : {game.secret_log_entry}",
                f"  KÄLLA     : {next_room} (spårad via {game.secret_user_name})",
                "",
                f"Notering: Okänd signalkanal aktiv från {next_room}.",
            ]
        else:
            lines = [
                "AVVIKELSE UPPTÄCKT I SYSTEMSTATUS:",
                f"  SEKTION   : {next_room}",
                f"  SIGNATUR  : {game.secret_user_name} // KRONOSYNK 1917",
                "",
                f"Notering: Djupare energikanal lokaliserad under {next_room}.",
            ]
        opts = [f"> Öppna {next_room}", "> Återgå till administratörsindex"]

        max_w = max(200, bezel.right - px - 24)
        for ln in lines:
            if not ln:
                py += line_h
                continue
            wrapped = _wrap_mono(ln, font, max_w)
            for idx_w, wln in enumerate(wrapped):
                if idx_w > 0 and ln.startswith("  "):
                    wln = "              " + wln
                surface.blit(font.render(wln, True, CRT_BRIGHT), (px, py))
                py += line_h
        py += line_h
        for i, opt in enumerate(opts):
            if i == game.dossier_sel:
                pygame.draw.rect(surface, CRT_BRIGHT, (px - 4, py, font.size(opt)[0] + 12, font.get_height() + 2))
                surface.blit(font.render(opt, True, BG_COLOR), (px, py))
            else:
                surface.blit(font.render(opt, True, CRT_MID), (px, py))
            py += line_h + 4

        _draw_score_corner(surface, bezel, font_sm, game.current_display_score())
        _draw_footer(surface, bezel, px, font_sm, muted, "↑/↓: Välj   •   K1/K7: Öppna   •   K8: Tillbaka")
        return

    if game.screen == "HIGHSCORE_ENTRY":
        surface.blit(font.render("NYTT REKORD // PERSONALLIGGARE VÄSTERÅS", True, AMBER_WARN), (px, py))
        py += line_h * 2
        surface.blit(font.render(f"UPPNÅDD POÄNG: {game.silent_score}   (SEKTOR {game.level})", True, CRT_BRIGHT), (px, py))
        py += line_h * 2
        surface.blit(font.render("ANGE DINA INITIALER:", True, CRT_MID), (px, py))
        py += line_h * 2

        slot_w = char_w * 5
        start_x = px + 16
        for i in range(3):
            sx = start_x + i * (slot_w + 22)
            rect = pygame.Rect(sx, py, slot_w, font.get_height() + 24)
            is_cur = i == game.hs_slot
            if is_cur:
                pygame.draw.rect(surface, CRT_BRIGHT, rect, border_radius=4)
                ch_surf = font.render(game.hs_initials[i], True, BG_COLOR)
                if (now_ms // 400) % 2 == 0:
                    pygame.draw.rect(surface, AMBER_WARN, (sx - 3, py - 3, slot_w + 6, rect.h + 6), width=2, border_radius=6)
            else:
                pygame.draw.rect(surface, CRT_DIM, rect, width=2, border_radius=4)
                ch_surf = font.render(game.hs_initials[i], True, CRT_BRIGHT)
            surface.blit(ch_surf, (rect.centerx - ch_surf.get_width() // 2, rect.y + 9))

        py += font.get_height() + 44
        hint = "K1: SPARA REKORD" if game.hs_slot == 2 else "K1: NÄSTA BOKSTAV"
        surface.blit(font_sm.render(f"SPAK ↑/↓: Välj bokstav   •   ←/→: Flytta   •   {hint}", True, CRT_MID), (px, py))
        _draw_footer(surface, bezel, px, font_sm, muted, "↑/↓ Bokstav   •   ←/→ Position   •   K1 Nästa/Spara")
        return

    if game.screen == "HIGHSCORE_BOARD":
        surface.blit(font.render("TOPP 5 // VÄSTERÅS ÅNGKRAFTVERK", True, AMBER_WARN), (px, py))
        py += line_h * 2
        for rank, item in enumerate(game.hs_board, start=1):
            name = str(item.get("name", "???"))
            sc = int(item.get("score", 0))
            lvl = int(item.get("level", 1))
            is_new = game.hs_saved_name and name == game.hs_saved_name and sc == game.silent_score
            row_str = f"  {rank}. {name:<14} {sc:>6}   (Nivå {lvl})"
            if is_new:
                pygame.draw.rect(surface, CRT_BRIGHT, (px - 4, py, char_w * 42, font.get_height() + 2))
                surface.blit(font.render(row_str, True, BG_COLOR), (px, py))
            else:
                surface.blit(font.render(row_str, True, CRT_BRIGHT), (px, py))
            py += line_h + 6

        py += line_h
        surface.blit(font_sm.render("TRYCK K1 / K7 FÖR NY RUNDA   •   K7+K8: AVSLUTA TILL LAUNCHER", True, CRT_MID), (px, py))
        rem = max(0.0, game.hs_board_until - time.monotonic())
        t_surf = font_sm.render(f"AUTOMATISK OMSTART OM {rem:.1f} SEKUNDER", True, AMBER_WARN)
        surface.blit(t_surf, (bezel.right - t_surf.get_width() - 24, bezel.bottom - t_surf.get_height() - 36))
        _draw_footer(surface, bezel, px, font_sm, muted, "K1/K7: Spela igen   •   K8 / K7+K8: Avsluta")
        return

    if game.screen == "ENDING":
        cycle = (game.level - 1) // len(LEVELS) + 1
        inner_w = bezel.w - (px - bezel.x) * 2
        banner = pygame.Rect(px, py, inner_w, line_h * 2 + 12)
        pygame.draw.rect(surface, CRT_BRIGHT, banner, width=2, border_radius=6)
        b_title = font.render("GAME OVER  //  MYSTERIET LÖST", True, AMBER_WARN)
        b_sub = font_sm.render(game.ending_variant["subtitle"], True, CRT_BRIGHT)
        surface.blit(b_title, (banner.centerx - b_title.get_width() // 2, banner.y + 8))
        surface.blit(b_sub, (banner.centerx - b_sub.get_width() // 2, banner.y + line_h + 6))

        body_top = banner.bottom + line_h
        footer_y = bezel.bottom - font_sm.get_height() - 18
        avail_h = max(160, footer_y - body_top - 10)

        art_w = int(inner_w * 0.42)
        art_h = min(avail_h, int(art_w * 0.78))
        art_rect = pygame.Rect(banner.right - art_w, body_top, art_w, art_h)
        splash = _get_ending_splash(game.ending_variant.get("image", "ending_splash.jpg"), (art_rect.w - 6, art_rect.h - 6))
        if splash is not None:
            pygame.draw.rect(surface, CRT_MID, art_rect, width=2, border_radius=6)
            surface.blit(splash, (art_rect.x + 3, art_rect.y + 3))
            text_max_w = inner_w - art_w - 24
        else:
            text_max_w = inner_w

        paragraphs = [
            game.ending_variant["intro"].format(user=game.secret_user_name),
            "Bakom tio säkerhetsnivåer låg sanningen om High Quantum Industries:",
            "",
            game.ending_variant["quote"],
        ]
        ty = body_top
        for p in paragraphs:
            if not p:
                ty += line_h // 2
                continue
            for ln in _wrap_mono(p, font_sm, text_max_w):
                surface.blit(font_sm.render(ln, True, CRT_BRIGHT), (px, ty))
                ty += font_sm.get_height() + 5

        ty += line_h // 2
        score_s = font.render(f"SLUTPOÄNG: {game.silent_score:,}".replace(",", " "), True, AMBER_WARN)
        surface.blit(score_s, (px, ty))
        ty += line_h + 6
        opt_s = font_sm.render(f"K1 / K7: REGISTRERA POÄNG   •   K2: FORTSÄTT CYKEL {cycle + 1}", True, AMBER_WARN)
        surface.blit(opt_s, (px, ty))

        _draw_footer(surface, bezel, px, font_sm, muted, f"K1/K7: Highscore   •   K2: Cykel {cycle + 1}   •   K7+K8: Avsluta")
        return

    # MENU + subviews
    surface.blit(font.render("Manöverkontrollsystem för Västerås ångkraftverk", True, CRT_BRIGHT), (px, py))
    py += line_h
    cycle = (game.level - 1) // len(LEVELS) + 1
    sub_hdr = game.current_level_info()["subtitle"] + (f" (Cykel {cycle})" if cycle > 1 else "")
    surface.blit(font.render(sub_hdr, True, CRT_MID), (px, py))
    py += line_h + 4
    surface.blit(font.render("Du är inloggad som administratör", True, CRT_BRIGHT), (px, py))
    py += line_h + 8

    if game.submenu == "INDEX":
        surface.blit(font.render("Vänligen välj en kommandomanöver", True, CRT_MID), (px, py))
        py += int(line_h * 1.4)
        for i, opt in enumerate(MENU_OPTIONS):
            if i == game.menu_sel:
                pygame.draw.rect(surface, CRT_BRIGHT, (px - 4, py, bezel.w - 80, font.get_height() + 2))
                surface.blit(font.render(opt, True, BG_COLOR), (px, py))
            else:
                surface.blit(font.render(opt, True, CRT_BRIGHT), (px, py))
            py += line_h + 2
    elif game.submenu == "STATUS":
        surface.blit(font.render("> Systemstatus:", True, CRT_BRIGHT), (px, py))
        py += line_h + 4
        for ln in (
            "Alla system fungerar.",
            "Inga fel upptäckta.",
            "Senaste underhållskontroll: Nominell",
        ):
            surface.blit(font.render(ln, True, CRT_MID), (px, py))
            py += line_h
        if game.level_secret_in in ("STATUS", "FINAL"):
            py += line_h
            if game.level_secret_in == "FINAL":
                secret_opt = "> [SEKRETESS] Öppna Arkiv 1917 — Kvantkärnan"
            else:
                secret_opt = f"> [SEKRETESS] Spåra kanal mot {game.next_room_name()}"
            ret_opt = "> Återgå till indexet"
            for idx, opt in enumerate((secret_opt, ret_opt)):
                if idx == game.status_sel:
                    pygame.draw.rect(surface, CRT_BRIGHT, (px - 4, py, font.size(opt)[0] + 12, font.get_height() + 2))
                    surface.blit(font.render(opt, True, BG_COLOR), (px, py))
                else:
                    surface.blit(font.render(opt, True, AMBER_WARN if idx == 0 else CRT_MID), (px, py))
                py += line_h + 4
        else:
            py += line_h
            surface.blit(font_sm.render("Tryck K1 / K8 för att återgå till indexet.", True, CRT_MID), (px, py))
    elif game.submenu == "MAINTENANCE":
        elapsed = time.monotonic() - (game.maintenance_start_t or time.monotonic())
        surface.blit(font.render("> Underhållsläge:", True, CRT_BRIGHT), (px, py))
        py += line_h + 4
        if elapsed < 1.0:
            surface.blit(font.render("Utför rutinmässiga kontroller...", True, CRT_MID), (px, py))
        else:
            surface.blit(font.render("Utför rutinmässiga kontroller... Klar.", True, CRT_BRIGHT), (px, py))
            py += line_h
            surface.blit(font.render("Alla system fungerar inom normala parametrar.", True, CRT_MID), (px, py))
            if game.maintenance_hint:
                py += line_h
                surface.blit(font.render(f"DIAGNOS: {game.maintenance_hint}", True, AMBER_WARN), (px, py))
            py += line_h * 2
            surface.blit(font_sm.render("Tryck K1 / K8 för att återgå till indexet.", True, CRT_MID), (px, py))
    elif game.submenu == "LOGS":
        surface.blit(font.render("> Systemhändelser:", True, CRT_BRIGHT), (px, py))
        py += line_h + 4
        entries = game._log_entries()
        is_logs_secret = game.level_secret_in == "LOGS"
        elapsed = time.monotonic() - game.logs_start_t
        max_log_w = max(200, bezel.right - px - 24)
        for i, (ln, is_secret) in enumerate(entries):
            if elapsed < i * 0.15:
                break
            col = AMBER_WARN if is_secret else CRT_MID
            wrapped = _wrap_mono(ln, font_sm, max_log_w)
            row_block_h = len(wrapped) * (font_sm.get_height() + 3) + 2
            if is_logs_secret and i == game.log_sel:
                pygame.draw.rect(surface, CRT_BRIGHT, (px - 4, py, max_log_w + 8, row_block_h))
                for wln in wrapped:
                    surface.blit(font_sm.render(wln, True, BG_COLOR), (px, py))
                    py += font_sm.get_height() + 3
                py += 3
            else:
                for wln in wrapped:
                    surface.blit(font_sm.render(wln, True, col), (px, py))
                    py += font_sm.get_height() + 3
                py += 3
        py += line_h
        hint = "↑/↓ + K1: Inspektera loggrad   •   K8: Tillbaka" if is_logs_secret else "Tryck K1 / K8 för att återgå till indexet."
        surface.blit(font_sm.render(hint, True, CRT_MID), (px, py))
    elif game.submenu == "USERS":
        max_vis = USERS_VISIBLE_ROWS
        end_idx = min(game.user_scroll + max_vis, len(game.run_users))
        rng_str = f"[{game.user_scroll + 1}-{end_idx}/{len(game.run_users)}]"
        surface.blit(font.render(f"> Visar auktoriserad användardata {rng_str}", True, CRT_BRIGHT), (px, py))
        py += line_h + 4
        surface.blit(font.render("  Användare            Lösenord", True, CRT_MID), (px, py))
        py += line_h
        if game.user_scroll > 0:
            surface.blit(font_sm.render("▲", True, CRT_BRIGHT), (px - 16, py))
        for i in range(game.user_scroll, end_idx):
            u, p = game.run_users[i]
            row_txt = f"  {u:<20} {p}"
            if i == game.user_sel:
                pygame.draw.rect(surface, CRT_BRIGHT, (px, py, char_w * 38, font.get_height() + 2))
                surface.blit(font.render(row_txt, True, BG_COLOR), (px, py))
            else:
                surface.blit(font.render(row_txt, True, CRT_BRIGHT), (px, py))
            py += line_h
        if end_idx < len(game.run_users):
            surface.blit(font_sm.render("▼", True, CRT_BRIGHT), (px - 16, py - line_h))
        if game.user_notice:
            py += 4
            surface.blit(font_sm.render(game.user_notice, True, AMBER_WARN), (px, py))

    # 30-second countdown (scaled by level + animation compensation) at bottom right & live score at top right
    _draw_score_corner(surface, bezel, font_sm, game.current_display_score())
    time_left = max(0.0, game.effective_menu_timeout() - (time.monotonic() - game.menu_entry_t))
    t_str = f"AUTOMATISK OMSTART OM {time_left:.1f} SEKUNDER"
    t_surf = font_sm.render(t_str, True, RED_LOCK if time_left < 7.0 else AMBER_WARN)
    surface.blit(t_surf, (bezel.right - t_surf.get_width() - 24, bezel.bottom - t_surf.get_height() - 36))

    _draw_footer(surface, bezel, px, font_sm, muted, "SPAK: Välj   •   K1/K7: Öppna   •   K8: Tillbaka   •   K7+K8: Avsluta")


def _get_ending_splash(filename: str, size: tuple[int, int]) -> pygame.Surface | None:
    w, h = max(32, size[0]), max(32, size[1])
    key = (filename, w, h)
    if key in _ENDING_SPLASH_CACHE:
        return _ENDING_SPLASH_CACHE[key]
    path = ASSETS_DIR / filename
    if not path.is_file():
        path = ASSETS_DIR / "ending_splash.jpg"
    if not path.is_file():
        return None
    try:
        img = pygame.image.load(str(path))
        if pygame.display.get_surface() is not None:
            img = img.convert()
        scaled = pygame.transform.smoothscale(img, (w, h))
        _ENDING_SPLASH_CACHE[key] = scaled
        return scaled
    except Exception:
        return None


def _wrap_mono(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    words = text.split(" ")
    if not words:
        return [""]
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if font.size(cand)[0] <= max_width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def _draw_score_corner(surface: pygame.Surface, bezel: pygame.Rect, font_sm: pygame.font.Font, score: int) -> None:
    txt = f"POÄNG: {score:,}".replace(",", " ")
    s = font_sm.render(txt, True, CRT_DIM)
    surface.blit(s, (bezel.right - s.get_width() - 24, bezel.y + 18))


def _draw_footer(
    surface: pygame.Surface,
    bezel: pygame.Rect,
    px: int,
    font_sm: pygame.font.Font,
    muted: bool,
    legend: str,
) -> None:
    mute_lbl = "LJUD: AV" if muted else "LJUD: PÅ"
    foot = font_sm.render(f"{legend}   •   K6: {mute_lbl}", True, CRT_DIM)
    surface.blit(foot, (px, bezel.bottom - foot.get_height() - 12))


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
