# subscription.py
import json
import os
import random
import hashlib
import re
from datetime import date, datetime, timedelta

BASE_DIR = os.getenv("FLET_APP_STORAGE_DATA", ".")
USERS_FILE = os.path.join(BASE_DIR, "users.json")
SESSION_FILE = os.path.join(BASE_DIR, "session.json")
PROGRESS_FILE = os.path.join(BASE_DIR, "progress.json")   # для миграции старых данных
LICENSE_FILE = os.path.join(BASE_DIR, "license.json")     # для миграции старых данных

TIERS = {
    "free": {"name": "Бесплатный", "icon": "🆓", "price": 0, "limit": 30},
    "plus": {"name": "Плюс", "icon": "⭐", "price": 199, "limit": 500},
    "premium": {"name": "Премиум", "icon": "👑", "price": 499, "limit": None},
}

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _load_json(path, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, (dict, list)) else default
    except Exception:
        return default


def _save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000).hex()


def _default_progress():
    return {
        "seen": [], "known": [], "favorites": [],
        "streak": 0, "last_active": None, "theme_mode": "light",
        "quiz_history": [], "transactions": [],
        "last_section": None, "last_subsection": None,
    }


def _default_license():
    # Для новых пользователей и гостя — 7 дней пробного Plus
    return {
        "tier": "plus",
        "expires": (date.today() + timedelta(days=7)).isoformat(),
        "trial": True,
        "daily_seen": {},
    }


def _merge_default(default, data):
    res = dict(default)
    if isinstance(data, dict):
        res.update(data)
    return res


class AppState:
    def __init__(self):
        if os.path.exists(USERS_FILE):
            self.users = self._load_users()
        else:
            self.users = {}
            self._migrate_legacy()
            self._save_users()

        self.current_user = None
        self.is_guest = False
        self.progress = _default_progress()
        self.license = _default_license()

        sess = _load_json(SESSION_FILE, {})
        if isinstance(sess, dict):
            u = sess.get("user")
            if u and u in self.users:
                self.bind_user(u, save_session=False)

    def _load_users(self):
        data = _load_json(USERS_FILE, {})
        return data if isinstance(data, dict) else {}

    def _save_users(self):
        _save_json(USERS_FILE, self.users)

    def _save_session(self):
        _save_json(SESSION_FILE, {"user": self.current_user})

    def _clear_session(self):
        try:
            if os.path.exists(SESSION_FILE):
                os.remove(SESSION_FILE)
        except Exception:
            pass

    def _migrate_legacy(self):
        if os.path.exists(PROGRESS_FILE) or os.path.exists(LICENSE_FILE):
            prog = _merge_default(_default_progress(), _load_json(PROGRESS_FILE, {}))
            lic = _merge_default(_default_license(), _load_json(LICENSE_FILE, {}))
            self.users["guest"] = {
                "email": "guest",
                "guest": True,
                "created": date.today().isoformat(),
                "progress": prog,
                "license": lic,
            }

    def bind_user(self, key, save_session=True):
        user = self.users.get(key)
        if not user:
            return False
        self.current_user = key
        self.is_guest = bool(user.get("guest"))
        self.progress = _merge_default(_default_progress(), user.get("progress", {}))
        self.license = _merge_default(_default_license(), user.get("license", {}))
        user["progress"] = self.progress
        user["license"] = self.license
        self._check_expiration()
        if save_session:
            self._save_session()
        self._save_users()
        return True

    def register(self, email, password, password2):
        email = (email or "").strip().lower()
        if not EMAIL_RE.match(email):
            return False, "Введите корректный email"
        if email == "guest":
            return False, "Этот email недоступен"
        if len(password or "") < 6:
            return False, "Пароль должен быть не короче 6 символов"
        if password != password2:
            return False, "Пароли не совпадают"
        if email in self.users:
            return False, "Пользователь с таким email уже существует"

        salt = os.urandom(16)
        self.users[email] = {
            "email": email,
            "salt": salt.hex(),
            "password_hash": _hash_password(password, salt),
            "created": date.today().isoformat(),
            "guest": False,
            "progress": _default_progress(),
            "license": _default_license(),
        }
        self._save_users()
        self.bind_user(email)
        return True, None

    def login(self, email, password):
        email = (email or "").strip().lower()
        user = self.users.get(email)
        if not user or user.get("guest"):
            return False, "Аккаунт не найден"
        salt_hex = user.get("salt")
        hash_hex = user.get("password_hash")
        if not salt_hex or not hash_hex:
            return False, "Аккаунт повреждён"
        try:
            salt = bytes.fromhex(salt_hex)
        except Exception:
            return False, "Аккаунт повреждён"
        if _hash_password(password or "", salt) != hash_hex:
            return False, "Неверный пароль"
        self.bind_user(email)
        return True, None

    def login_guest(self):
        if "guest" not in self.users:
            self.users["guest"] = {
                "email": "guest",
                "guest": True,
                "created": date.today().isoformat(),
                "progress": _default_progress(),
                "license": _default_license(),
            }
            self._save_users()
        self.bind_user("guest")
        return True, None

    def logout(self):
        self.current_user = None
        self.is_guest = False
        self.progress = _default_progress()
        self.license = _default_license()
        self._clear_session()

    def display_name(self):
        if not self.current_user:
            return "Не авторизован"
        if self.is_guest:
            return "Гость"
        return self.current_user

    def _save_current(self):
        if self.current_user and self.current_user in self.users:
            self.users[self.current_user]["progress"] = self.progress
            self.users[self.current_user]["license"] = self.license
            self._save_users()

    def _check_expiration(self):
        if self.license.get("tier") != "free":
            try:
                exp = date.fromisoformat(self.license["expires"])
                if exp < date.today():
                    self.license["tier"] = "free"
                    self.save_license()
            except Exception:
                pass

    def save_progress(self):
        self.progress["seen"] = list(set(self.progress["seen"]))
        self.progress["known"] = list(set(self.progress["known"]))
        self.progress["favorites"] = list(set(self.progress["favorites"]))
        self.progress.setdefault("quiz_history", [])
        self.progress.setdefault("transactions", [])
        self._save_current()

    def save_license(self):
        self._save_current()

    def record_activity(self):
        today = date.today()
        last = self.progress.get("last_active")
        last_date = None
        if last:
            try:
                last_date = date.fromisoformat(last)
            except Exception:
                last_date = None
        if last_date == today:
            return
        if last_date and (today - last_date).days == 1:
            self.progress["streak"] = self.progress.get("streak", 0) + 1
        else:
            self.progress["streak"] = 1
        self.progress["last_active"] = today.isoformat()
        self.save_progress()

    def set_theme(self, mode: str):
        self.progress["theme_mode"] = mode
        self.save_progress()

    def set_last_opened(self, section: str, subsection: str):
        self.progress["last_section"] = section
        self.progress["last_subsection"] = subsection
        self.save_progress()

    def can_see_more(self):
        limit = TIERS[self.license["tier"]]["limit"]
        if limit is None:
            return True
        today = date.today().isoformat()
        seen_today = self.license.get("daily_seen", {}).get(today, 0)
        return seen_today < limit

    def add_seen(self):
        today = date.today().isoformat()
        self.license.setdefault("daily_seen", {})
        self.license["daily_seen"][today] = self.license["daily_seen"].get(today, 0) + 1
        self.save_license()

    def add_transaction(self, amount, tier, method, status="success", promo=None):
        txn = {
            "date": datetime.now().isoformat(timespec="seconds"),
            "amount": amount,
            "tier": tier,
            "method": method,
            "status": status,
            "promo": promo,
            "txn_id": f"TX{random.randint(100000, 999999)}",
        }
        self.progress.setdefault("transactions", [])
        self.progress["transactions"].append(txn)
        self.progress["transactions"] = self.progress["transactions"][-50:]
        self.save_progress()
        return txn


state = AppState()
