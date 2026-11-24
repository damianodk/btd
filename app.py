import os
import sys
import json
import subprocess
import urllib.request
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
load_dotenv(".env.local")

HERE = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.secret_key = os.environ.get("BTD_SECRET_KEY", os.urandom(32))
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

ADMIN_USER = os.environ.get("BTD_USERNAME", "damian")
RAW_PASS = os.environ.get("BTD_PASSWORD", "btd2026")
ADMIN_HASH = generate_password_hash(RAW_PASS, method="pbkdf2:sha256")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
ENV_GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()


def sb_request(path, method="GET", payload=None, extra_headers=None):
    if not SUPABASE_URL or not SUPABASE_KEY:
        return None
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=6) as res:
            body = res.read().decode("utf-8")
            return json.loads(body) if body else {"ok": True}
    except Exception as e:
        print(f"[Supabase Sync Error] {e}")
        return None


def sb_get_state(username):
    rows = sb_request(f"btd_user_state?username=eq.{username}&select=state")
    if isinstance(rows, list) and len(rows) > 0:
        return rows[0].get("state", {})
    return {}


def sb_save_state(username, state_dict):
    res = sb_request(
        "btd_user_state",
        method="POST",
        payload={"username": username, "state": state_dict},
        extra_headers={"Prefer": "resolution=merge-duplicates"},
    )
    return res is not None


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized"}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


LOGIN_HTML = """<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BTD Performance OS — Logowanie</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;600;700&family=Source+Serif+4:wght@600;700&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; height: 100vh; display: flex; justify-content: center; align-items: center; background: radial-gradient(circle at 50% 45%, #00423A 0%, #112222 60%, #0E1B1C 100%); font-family: 'IBM Plex Sans', sans-serif; color: #F7F6F2; }
  .login-card { background: #142425; border: 1px solid #294138; border-top: 4px solid #D4B297; padding: 38px 34px; width: 100%; max-width: 390px; box-shadow: 0 20px 40px rgba(0,0,0,0.55); border-radius: 12px; }
  .logo { text-align: center; font-family: 'Source Serif 4', Georgia, serif; font-size: 54px; color: #D4B297; margin: 0 0 6px; letter-spacing: -1px; }
  .sub { text-align: center; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #9EA0A4; margin-bottom: 28px; font-weight: 700; }
  label { display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #D4B297; margin-bottom: 6px; }
  input { width: 100%; padding: 12px 14px; margin-bottom: 18px; background: #0E1B1C; border: 1px solid #294138; border-radius: 8px; color: #FFFFFF; font: inherit; outline: none; }
  input:focus { border-color: #D4B297; }
  button { width: 100%; padding: 13px; background: #D4B297; color: #0E1B1C; border: none; border-radius: 8px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; cursor: pointer; }
  .err { background: rgba(244,63,94,0.15); border-left: 3px solid #F43F5E; padding: 10px 12px; font-size: 12.5px; margin-bottom: 16px; color: #FDA4AF; }
</style></head><body>
  <form class="login-card" method="POST" action="/login">
    {% if logo_b64 %}
    <div style="text-align:center;margin-bottom:10px;"><img src="{{ logo_b64 }}" alt="BTD" style="height:82px;width:auto;object-fit:contain;filter:brightness(0) invert(1) sepia(0.35) saturate(1.2) hue-rotate(340deg);"></div>
    {% else %}
    <div class="logo">btd</div>
    {% endif %}
    <div class="sub">Personal Performance OS</div>
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    <label>Użytkownik</label><input type="text" name="username" required autofocus>
    <label>Hasło dostępu</label><input type="password" name="password" required>
    <button type="submit">Zaloguj do systemu</button>
  </form>
</body></html>"""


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
    logo_b64 = ""
    try:
        import btd
        logo_b64 = getattr(btd, "LOGO_B64", "")
    except Exception:
        pass
    return render_template_string(LOGIN_HTML, error=error, logo_b64=logo_b64)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/manifest.json")
def pwa_manifest():
    return jsonify({
        "name": "BTD Performance OS",
        "short_name": "BTD OS",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0E1B1C",
        "theme_color": "#00423A",
        "orientation": "portrait-primary",
        "icons": [
            {
                "src": "data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 192 192'%3E%3Crect width='192' height='192' rx='36' fill='%2300423A'/%3E%3Ctext x='96' y='124' text-anchor='middle' fill='%23D4B297' font-family='Georgia,serif' font-size='84' font-weight='bold'%3Ebtd%3C/text%3E%3C/svg%3E",
                "sizes": "192x192",
                "type": "image/svg+xml"
            }
        ]
    })


@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok", "supabase_connected": bool(SUPABASE_URL and SUPABASE_KEY)})


@app.route("/api/sync-garmin", methods=["POST"])
@login_required
def api_sync_garmin():
    pull_script = os.path.join(HERE, "pull.py")
    if not os.path.exists(pull_script):
        return jsonify({"ok": False, "error": "Brak pliku pull.py w katalogu projektu."}), 404
    try:
        res = subprocess.run([sys.executable, pull_script], cwd=HERE, capture_output=True, text=True, timeout=300)
        if res.returncode != 0:
            return jsonify({"ok": False, "error": (res.stderr or res.stdout)[-400:]}), 500
        return jsonify({"ok": True, "log": (res.stdout or "Zsynchronizowano pomyślnie.")[-300:]})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/state", methods=["GET", "POST"])
@login_required
def api_state():
    user = session.get("user", ADMIN_USER)
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        existing = sb_get_state(user)
        if not isinstance(existing, dict):
            existing = {}
        merged = dict(existing)
        for k, v in data.items():
            old_v = existing.get(k)
            if v in ("", "[]", "{}") and old_v not in (None, "", "[]", "{}"):
                continue
            # Dla tablic JSON (starty, pomiary ciała, plany) nie pozwól na utratę wpisów przez krótszą tablicę z innego urządzenia
            if k in ("bdt_body_comp", "btd_races_library", "btd_training_plans_v3", "bdt_planned_workouts", "bdt_gym_workouts") and isinstance(v, str) and isinstance(old_v, str):
                try:
                    new_arr = json.loads(v)
                    old_arr = json.loads(old_v)
                    if isinstance(new_arr, list) and isinstance(old_arr, list):
                        if len(new_arr) == 0 and len(old_arr) > 0:
                            continue
                except Exception:
                    pass
            merged[k] = v
        ok = sb_save_state(user, merged)
        return jsonify({"saved": ok})
    return jsonify(sb_get_state(user))


@app.route("/api/data")
@login_required
def api_data():
    import importlib, btd
    importlib.reload(btd)
    return jsonify(btd.D)


@app.route("/")
@login_required
def dashboard():
    import importlib, btd
    importlib.reload(btd)
    user = session.get("user", ADMIN_USER)
    cloud_state = json.dumps(sb_get_state(user), ensure_ascii=False)
    db_connected = "true" if (SUPABASE_URL and SUPABASE_KEY) else "false"
    env_gemini = json.dumps(ENV_GEMINI_KEY)

    html = (
        btd.TEMPLATE
        .replace("__DATA__", json.dumps(btd.D, ensure_ascii=False).replace("</", "<\\/"))
        .replace("__LOGO_B64__", btd.LOGO_B64)
    )

    fonts_head = (
        '<link rel="manifest" href="/manifest.json">'
        '<meta name="theme-color" content="#00423A">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
        '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:'
        'ital,wght@0,400;0,500;0,600;0,700;1,400&family=Source+Serif+4:'
        'ital,opsz,wght@0,8..60,600;0,8..60,700;0,8..60,800;1,8..60,600&display=swap" rel="stylesheet">'
        '<script src="https://unpkg.com/konva@9.3.15/konva.min.js" defer></script>'
    )
    html = html.replace("</head>", fonts_head + "\n</head>", 1)

    sync_script = f"""<script>
    window.BTD_CLOUD_CONNECTED = {db_connected};
    (function() {{
        const ENV_GEM = {env_gemini};
        if (ENV_GEM && !localStorage.getItem('gemini_api_key')) {{
            localStorage.setItem('gemini_api_key', ENV_GEM);
        }}
        const CLOUD = {cloud_state};
        if (CLOUD && typeof CLOUD === 'object') {{
            Object.keys(CLOUD).forEach(k => {{
                const cv = CLOUD[k];
                if (cv === undefined || cv === null || cv === '') return;
                const lv = localStorage.getItem(k);
                if (lv && (k === 'bdt_body_comp' || k === 'btd_races_library')) {{
                    try {{
                        const ca = JSON.parse(cv), la = JSON.parse(lv);
                        if (Array.isArray(la) && Array.isArray(ca) && la.length > ca.length) return;
                    }} catch (e) {{}}
                }}
                localStorage.setItem(k, cv);
            }});
        }}
        const origSet = localStorage.setItem.bind(localStorage);
        localStorage.setItem = function(k, v) {{
            origSet(k, v);
            const payload = {{}};
            for (let i = 0; i < localStorage.length; i++) {{
                const key = localStorage.key(i);
                if (key) payload[key] = localStorage.getItem(key);
            }}
            fetch('/api/state', {{
                method: 'POST',
                headers: {{'Content-Type': 'application/json'}},
                body: JSON.stringify(payload)
            }}).catch(() => {{}});
        }};
    }})();
    </script>"""
    html = html.replace("<script>", sync_script + "\n<script>", 1)

    sidebar_actions = """
    <div style="padding:0 12px 12px; display:flex; flex-direction:column; gap:6px;">
      <button type="button" id="btd-sync-garmin-btn" style="width:100%; padding:9px; border-radius:10px; background:#00423A; color:#FFFFFF; border:none; font-family:'IBM Plex Sans',sans-serif; font-size:11.5px; font-weight:700; cursor:pointer; letter-spacing:0.3px;">↻ Pobierz z Garmina</button>
      <a href="/logout" style="display:block; text-align:center; padding:8px; border-radius:10px; font-family:'IBM Plex Sans',sans-serif; font-size:11.5px; color:var(--text-dim); text-decoration:none; border:1px solid var(--ln);">Wyloguj się</a>
    </div>"""
    html = html.replace("</aside>", sidebar_actions + "\n</aside>", 1)

    v3_path = os.path.join(HERE, "v3_suite.html")
    if os.path.exists(v3_path):
        with open(v3_path, "r", encoding="utf-8") as vf:
            v3_html = vf.read()
        if "</body>" in html:
            html = html.replace("</body>", v3_html + "\n</body>", 1)
        else:
            html += v3_html

    return html


@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
