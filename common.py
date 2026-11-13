"""Wspólne funkcje: wczytanie klucza, token, zapytania do API (tylko biblioteki wbudowane)."""
import json
import os
import time
import urllib.error
import urllib.request

BASE = "https://personal.connectapi.garmin.com"
TOKEN_URL = BASE + "/personalapitoken-service/personal-api/personal-api-key/token"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
TOKEN_FILE = os.path.join(DATA_DIR, "token.json")
MAX_TOKEN_AGE = 20 * 3600  # sekundy


def load_key():
    path = os.path.join(HERE, ".env.local")
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if line.startswith("GARMIN_PERSONAL_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def request_new_token(key):
    req = urllib.request.Request(
        TOKEN_URL, data=b"", method="POST",
        headers={"Authorization": "ApiKey " + key},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8").strip()


def get_token():
    os.makedirs(DATA_DIR, exist_ok=True)
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, encoding="utf-8") as f:
                saved = json.load(f)
            if time.time() - saved["saved_at"] < MAX_TOKEN_AGE:
                return saved["token"]
        except Exception:
            pass
    key = load_key()
    if not key:
        raise SystemExit("Klucz w .env.local jest pusty (GARMIN_PERSONAL_API_KEY=). Wklej go i zapisz plik.")
    try:
        token = request_new_token(key)
    except urllib.error.HTTPError as e:
        raise SystemExit(
            f"Garmin odrzucił klucz (HTTP {e.code}). Sprawdź .env.local: "
            "klucz brakuje, ma literówkę, spacje/cudzysłowy albo wygasł."
        )
    except urllib.error.URLError as e:
        raise SystemExit(f"Brak połączenia z Garminem: {e.reason}")
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump({"token": token, "saved_at": time.time()}, f)
    return token


def api_get(path, token, retries=4):
    """GET z ponawianiem przy 429/502/503. Błąd 500 zgłasza wyżej (za duża odpowiedź)."""
    for attempt in range(retries):
        req = urllib.request.Request(
            BASE + path, headers={"Authorization": "Bearer " + token}
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read().decode("utf-8")
                return json.loads(body) if body.strip() else None
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503) and attempt < retries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            raise
    return None
