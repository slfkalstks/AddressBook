import os
import re
import unicodedata
from datetime import datetime


class QuitSignal(Exception):
    """Ctrl+D / Ctrl+C 로 프로그램을 빠져나갈 때 사용하는 신호."""


# ── 화면 ──────────────────────────────────────────────────

def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def safe_input(prompt=""):
    """EOF(Ctrl+D)·인터럽트(Ctrl+C)를 QuitSignal 로 변환하는 input."""
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        raise QuitSignal


def press_enter():
    try:
        safe_input("\n  Enter를 누르면 계속...")
    except QuitSignal:
        raise


def print_header(title):
    clear_screen()
    print("=" * 50)
    print(f"  {title}")
    print("=" * 50)


def print_divider():
    print("-" * 50)


# ── 검증 ──────────────────────────────────────────────────

def validate_phone(text):
    if not text:
        return True
    digits = re.sub(r"\D", "", text)
    return len(digits) >= 9


def validate_email(text):
    if not text:
        return True
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", text))


def validate_date(text):
    """YYYY-MM-DD 형식이며 실제 존재하는 날짜인지 검증한다."""
    if not text:
        return True
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        return False
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# ── 포맷 ──────────────────────────────────────────────────

def format_phone(text):
    if not text:
        return text
    d = re.sub(r"\D", "", text)
    if len(d) == 11:
        return f"{d[:3]}-{d[3:7]}-{d[7:]}"
    if len(d) == 10:
        if d.startswith("02"):
            return f"{d[:2]}-{d[2:6]}-{d[6:]}"
        return f"{d[:3]}-{d[3:6]}-{d[6:]}"
    if len(d) == 9 and d.startswith("02"):
        return f"{d[:2]}-{d[2:5]}-{d[5:]}"
    return text


def _disp_width(text):
    w = 0
    for c in text:
        eaw = unicodedata.east_asian_width(c)
        w += 2 if eaw in ("W", "F") else 1
    return w


def ljust_display(text, width):
    """동아시아 전각 문자 폭을 고려해 좌측 정렬한다."""
    text = str(text)
    pad = max(0, width - _disp_width(text))
    return text + " " * pad


def rjust_display(text, width):
    text = str(text)
    pad = max(0, width - _disp_width(text))
    return " " * pad + text


def format_contact(row):
    fav = "★" if row["is_favorite"] else " "
    group = row["group_name"] if row["group_name"] else "-"
    phone = row["phone"] if row["phone"] else "-"
    name_col = ljust_display(row["name"], 12)
    phone_col = ljust_display(phone, 16)
    return f"  {fav} [{row['contact_id']:3d}] {name_col} {phone_col} {group}"
