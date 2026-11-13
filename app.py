import os
import json
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("BTD_SECRET_KEY", os.urandom(32))
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Dane logowania z zmiennych środowiskowych (hasło hashowane w pamięci algorytmem PBKDF2-SHA256)
ADMIN_USER = os.environ.get("BTD_USERNAME", "damian")
RAW_PASS = os.environ.get("BTD_PASSWORD", "btd2026")
ADMIN_HASH = generate_password_hash(RAW_PASS, method="pbkdf2:sha256")

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized - zaloguj się, aby pobrać dane."}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

LOGIN_HTML = """<!doctype html>
<html lang="pl">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTD Performance OS — Logowanie</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; height: 100vh; display: flex; justify-content: center; align-items: center;
    background: radial-gradient(circle at 50% 45%, #00423A 0%, #112222 60%, #0E1B1C 100%);
    font-family: 'Inter', sans-serif; color: #F7F6F2;
  }
  .login-card {
    background: #142425; border: 1px solid #294138; border-top: 4px solid #D4B297;
    padding: 38px 34px; width: 100%; max-width: 390px;
    box-shadow: 0 20px 40px rgba(0,0,0,0.55);
  }
  .logo { text-align: center; font-family: Georgia, serif; font-size: 54px; color: #D4B297; margin: 0 0 6px; letter-spacing: -2px; }
  .sub { text-align: center; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #9EA0A4; margin-bottom: 28px; font-weight: 700; }
  label { display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #D4B297; margin-bottom: 6px; }
  input {
    width: 100%; padding: 12px 14px; margin-bottom: 18px; background: #0E1B1C;
    border: 1px solid #294138; color: #FFFFFF; font: inherit; outline: none;
  }
  input:focus { border-color: #D4B297; }
  button {
    width: 100%; padding: 13px; background: #D4B297; color: #0E1B1C;
    border: none; font-weight: 800; text-transform: uppercase; letter-spacing: 1px; cursor: pointer;
  }
  button:hover { opacity: 0.92; }
  .err { background: rgba(244,63,94,0.15); border-left: 3px solid #F43F5E; padding: 10px 12px; font-size: 12.5px; margin-bottom: 16px; color: #FDA4AF; }
</style>
</head>
<body>
  <form class="login-card" method="POST" action="/login">
    <div class="logo">btd</div>
    <div class="sub">Personal Performance OS</div>
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    <label>Użytkownik</label>
    <input type="text" name="username" required autofocus>
    <label>Hasło dostępu</label>
    <input type="password" name="password" required>
    <button type="submit">Zaloguj do systemu</button>
  </form>
</body>
</html>"""

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        if u == ADMIN_USER and check_password_hash(ADMIN_HASH, p):
            session["logged_in"] = True
            session["user"] = u
            return redirect(url_for("dashboard"))
        error = "Nieprawidłowy login lub hasło."
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/data")
@login_required
def api_data():
    """Zabezpieczony endpoint API — zwraca dane Garmin tylko po weryfikacji sesji na serwerze."""
    import btd
    return jsonify(btd.D)

@app.route("/")
@login_required
def dashboard():
    """Renderuje dashboard BTD tylko dla zalogowanego użytkownika."""
    import btd
    # Wstrzykujemy pasek wylogowania i pobieramy dane z autoryzowanego sesją skryptu
    html = btd.TEMPLATE.replace("__DATA__", json.dumps(btd.D, ensure_ascii=False).replace("</", "<\\/")).replace("__LOGO_B64__", btd.LOGO_B64)
    logout_btn = '<a href="/logout" style="display:block; text-align:center; padding:8px; margin-top:6px; font-size:11.5px; color:var(--text-dim); text-decoration:none; border:1px solid var(--ln);">Wyloguj się</a>'
    html = html.replace('id="theme-btn"', 'id="theme-btn"')
    html = html.replace('</aside>', f'<div style="padding:0 12px 12px;">{logout_btn}</div></aside>', 1)
    return html

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
