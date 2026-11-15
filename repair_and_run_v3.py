import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BTD_PATH = os.path.join(HERE, "btd.py")
APP_PATH = os.path.join(HERE, "app.py")
V3_HTML_PATH = os.path.join(HERE, "v3_suite.html")
BAT_PATH = os.path.join(HERE, "start_btd.bat")

APP_PY = r'''import os
import json
import urllib.request
from functools import wraps
from flask import Flask, render_template_string, request, redirect, url_for, session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
load_dotenv(".env.local")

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
        "Content-Type": "application/json"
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
        extra_headers={"Prefer": "resolution=merge-duplicates"}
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
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; height: 100vh; display: flex; justify-content: center; align-items: center; background: radial-gradient(circle at 50% 45%, #00423A 0%, #112222 60%, #0E1B1C 100%); font-family: 'Inter', sans-serif; color: #F7F6F2; }
  .login-card { background: #142425; border: 1px solid #294138; border-top: 4px solid #D4B297; padding: 38px 34px; width: 100%; max-width: 390px; box-shadow: 0 20px 40px rgba(0,0,0,0.55); }
  .logo { text-align: center; font-family: Georgia, serif; font-size: 54px; color: #D4B297; margin: 0 0 6px; letter-spacing: -2px; }
  .sub { text-align: center; font-size: 11px; text-transform: uppercase; letter-spacing: 1.5px; color: #9EA0A4; margin-bottom: 28px; font-weight: 700; }
  label { display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #D4B297; margin-bottom: 6px; }
  input { width: 100%; padding: 12px 14px; margin-bottom: 18px; background: #0E1B1C; border: 1px solid #294138; color: #FFFFFF; font: inherit; outline: none; }
  input:focus { border-color: #D4B297; }
  button { width: 100%; padding: 13px; background: #D4B297; color: #0E1B1C; border: none; font-weight: 800; text-transform: uppercase; letter-spacing: 1px; cursor: pointer; }
  .err { background: rgba(244,63,94,0.15); border-left: 3px solid #F43F5E; padding: 10px 12px; font-size: 12.5px; margin-bottom: 16px; color: #FDA4AF; }
</style></head><body>
  <form class="login-card" method="POST" action="/login">
    <div class="logo">btd</div><div class="sub">Personal Performance OS</div>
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
    return render_template_string(LOGIN_HTML, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/api/health")
def api_health():
    return jsonify({"status": "ok", "supabase_connected": bool(SUPABASE_URL and SUPABASE_KEY)})

@app.route("/api/state", methods=["GET", "POST"])
@login_required
def api_state():
    user = session.get("user", ADMIN_USER)
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        ok = sb_save_state(user, data)
        return jsonify({"saved": ok})
    return jsonify(sb_get_state(user))

@app.route("/api/data")
@login_required
def api_data():
    import btd
    return jsonify(btd.D)

@app.route("/")
@login_required
def dashboard():
    import btd
    user = session.get("user", ADMIN_USER)
    cloud_state = json.dumps(sb_get_state(user), ensure_ascii=False)
    db_connected = "true" if (SUPABASE_URL and SUPABASE_KEY) else "false"
    env_gemini = json.dumps(ENV_GEMINI_KEY)

    html = btd.TEMPLATE.replace("__DATA__", json.dumps(btd.D, ensure_ascii=False).replace("</", "<\\/")).replace("__LOGO_B64__", btd.LOGO_B64)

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
                if (CLOUD[k] !== undefined && CLOUD[k] !== null && CLOUD[k] !== '') {{
                    localStorage.setItem(k, CLOUD[k]);
                }}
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
            fetch('/api/state', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify(payload) }}).catch(()=>{{}});
        }};
    }})();
    </script>"""
    html = html.replace("<script>", sync_script + "\n<script>", 1)

    logout_btn = '<a href="/logout" style="display:block; text-align:center; padding:8px; margin-top:6px; font-size:11.5px; color:var(--text-dim); text-decoration:none; border:1px solid var(--ln);">Wyloguj się</a>'
    html = html.replace('</aside>', f'<div style="padding:0 12px 12px;">{logout_btn}</div></aside>', 1)

    v3_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "v3_suite.html")
    if os.path.exists(v3_path):
        with open(v3_path, "r", encoding="utf-8") as vf:
            v3_html = vf.read()
        html = html.replace("</body>", v3_html + "\n</body>", 1)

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
'''

V3_SUITE_HTML = r'''
<!-- ================= BTD FULL SUITE V3.3 ================= -->
<style>
  .btd-v3-view {
    --btd-surface: #FFFFFF; --btd-canvas: #F7F6F2; --btd-ink: #112222;
    --btd-muted: #5C6662; --btd-border: #E2E0D8; --btd-forest: #00423A; --btd-sand: #D4B297;
    color: var(--btd-ink);
    padding-top: 4px;
  }
  body.dark .btd-v3-view, [data-theme="dark"] .btd-v3-view {
    --btd-surface: #142425; --btd-canvas: #0E1B1C; --btd-ink: #F7F6F2;
    --btd-muted: #9EA0A4; --btd-border: #294138;
  }
  .btd-v3-card {
    background: var(--btd-surface); border: 1px solid var(--btd-border);
    border-radius: 12px; padding: 20px 22px; box-shadow: 0 2px 8px rgba(0,0,0,0.03); margin-bottom: 16px;
  }
  .btd-v3-kicker {
    font-size: 11.5px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.6px;
    color: #00423A; margin-bottom: 12px;
  }
  body.dark .btd-v3-kicker, [data-theme="dark"] .btd-v3-kicker { color: #D4B297; }
  .btd-streak-banner {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px;
    background: #FFFFFF; border: 1px solid #E2E0D8; border-left: 4px solid #00423A;
    border-radius: 12px; padding: 14px 20px; margin-bottom: 16px; color: #112222;
  }
  body.dark .btd-streak-banner, [data-theme="dark"] .btd-streak-banner {
    background: #142425; border-color: #294138; border-left-color: #D4B297; color: #F7F6F2;
  }
  .btd-v3-grid-2 { display: grid; grid-template-columns: 1.3fr 1fr; gap: 16px; align-items: start; }
  .btd-v3-grid-equal { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; align-items: start; }
  .btd-v3-kpi-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; margin-bottom: 16px; }
  @media (max-width: 1024px) { .btd-v3-grid-2, .btd-v3-grid-equal { grid-template-columns: 1fr; } }
  .btd-v3-kpi { background: var(--btd-surface); border: 1px solid var(--btd-border); border-radius: 10px; padding: 15px 18px; }
  .btd-v3-kpi-val { font-size: 24px; font-weight: 800; color: #00423A; margin-top: 4px; }
  body.dark .btd-v3-kpi-val, [data-theme="dark"] .btd-v3-kpi-val { color: #D4B297; }
  .btd-v3-item { background: var(--btd-surface); border: 1px solid var(--btd-border); border-radius: 10px; padding: 14px 16px; margin-bottom: 10px; }
  .btd-v3-item:hover { border-color: #00423A; }
  .btd-v3-label { display: block; font-size: 11px; font-weight: 700; color: var(--btd-muted); margin-bottom: 5px; text-transform: uppercase; letter-spacing: 0.3px; }
  .btd-v3-input {
    width: 100%; padding: 9px 12px; border-radius: 8px; border: 1px solid var(--btd-border);
    background: var(--btd-canvas); color: var(--btd-ink) !important; font: inherit; font-size: 13px; outline: none;
  }
  .btd-v3-input:focus { border-color: #00423A; background: var(--btd-surface); }
  .btd-v3-btn-forest { background: #00423A; color: #FFFFFF !important; border: none; border-radius: 8px; padding: 9px 15px; font-size: 11.5px; font-weight: 700; text-transform: uppercase; cursor: pointer; }
  .btd-v3-btn-sand { background: #D4B297; color: #0E1B1C !important; border: none; border-radius: 8px; padding: 9px 15px; font-size: 11.5px; font-weight: 800; text-transform: uppercase; cursor: pointer; }
  .btd-v3-btn-ghost { background: var(--btd-surface); color: var(--btd-ink) !important; border: 1px solid var(--btd-border); border-radius: 8px; padding: 8px 13px; font-size: 11.5px; font-weight: 600; cursor: pointer; }
  .btd-v3-btn-danger { background: transparent; color: #E11D48 !important; border: 1px solid rgba(225,29,72,0.35); border-radius: 8px; padding: 7px 11px; font-size: 11px; font-weight: 600; cursor: pointer; }
  .btd-v3-pill { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 10.5px; font-weight: 700; text-transform: uppercase; margin-right: 5px; }
  .btd-v3-table { width: 100%; border-collapse: collapse; font-size: 13px; }
  .btd-v3-table th { text-align: left; padding: 10px 12px; border-bottom: 2px solid var(--btd-border); color: var(--btd-muted); font-size: 11px; text-transform: uppercase; letter-spacing: 0.4px; }
  .btd-v3-table td { padding: 11px 12px; border-bottom: 1px solid var(--btd-border); vertical-align: middle; }
  .btd-ai-box { background: var(--btd-canvas); border-left: 4px solid #00423A; border-radius: 8px; padding: 14px 16px; font-size: 13px; line-height: 1.6; white-space: pre-wrap; margin-top: 12px; }
</style>

<script>
(function() {
  function parseFlexibleDate(val) {
    if (!val) return null;
    const s = String(val).trim();
    const iso = s.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (iso) return `${iso[1]}-${iso[2]}-${iso[3]}`;
    const pl = s.match(/^(\d{2})\.(\d{2})\.(\d{4})/);
    if (pl) return `${pl[3]}-${pl[2]}-${pl[1]}`;
    return null;
  }

  function getActs() {
    if (typeof D === 'undefined' || !D || typeof D !== 'object') return [];
    for (const c of [D.acts, D.activities, D.all, D.workouts, D.items]) {
      if (Array.isArray(c) && c.length > 0) return c;
    }
    let best = [];
    for (const key of Object.keys(D)) {
      const val = D[key];
      if (Array.isArray(val) && val.length > best.length && val[0] && typeof val[0] === 'object') {
        const s = val[0];
        if (s.day || s.date || s.dt || s.start_date || s.startTimeLocal || s.name || s.title) best = val;
      }
    }
    return best;
  }

  function getActDate(a) {
    if (!a || typeof a !== 'object') return null;
    for (const k of ['day', 'date', 'dt', 'd', 'start_date', 'startDate', 'startTimeLocal']) {
      const p = parseFlexibleDate(a[k]);
      if (p) return p;
    }
    for (const val of Object.values(a)) {
      if (typeof val === 'string' && val.length >= 10 && val.length <= 25) {
        const p = parseFlexibleDate(val);
        if (p) return p;
      }
    }
    return null;
  }

  function fmtHMS(sec) {
    if (!sec || isNaN(sec)) return '';
    sec = Math.round(sec);
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h > 0 ? `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}` : `${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}`;
  }

  function extractCoords(act) {
    if (!act) return [];
    const raw = act.pts || act.coords || act.track || act.gps || act.poly ||
      (typeof D !== 'undefined' && D.routes && D.routes[act.id]) ||
      (typeof D !== 'undefined' && D.tracks && D.tracks[act.id]) || [];
    if (!Array.isArray(raw)) return [];
    return raw.map(p => Array.isArray(p) ? [parseFloat(p[0]), parseFloat(p[1])] : [parseFloat(p.lat || p.latitude), parseFloat(p.lon || p.lng || p.longitude)])
              .filter(c => c && !isNaN(c[0]) && !isNaN(c[1]));
  }

  // WYKRYWANIE KLUCZA GEMINI API I SYNCHRONIZACJA Z ZAKŁADKĄ CARTER
  function findGeminiKeyAndModel() {
    let apiKey = '';
    const inputs = Array.from(document.querySelectorAll('input[type="password"], input[placeholder*="klucz" i], input[placeholder*="API" i], input[id*="key" i], input[id*="gemini" i]'));
    for (const inp of inputs) {
      const val = (inp.value || '').trim();
      const m = val.match(/AIza[0-9A-Za-z_-]{25,}/);
      if (m) { apiKey = m[0]; break; }
      if (val.length >= 25 && !val.includes(' ') && !val.includes('•')) { apiKey = val; break; }
    }
    if (!apiKey) {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i) || '';
        const v = localStorage.getItem(k) || '';
        const m = v.match(/AIza[0-9A-Za-z_-]{25,}/);
        if (m) { apiKey = m[0]; break; }
        if (/gemini.*key|api.*key|carter.*key|bdt_key|btd_key/i.test(k) && v.trim().length >= 25) {
          apiKey = v.replace(/^["']|["']$/g, '').trim();
          break;
        }
      }
    }
    if (apiKey) {
      localStorage.setItem('gemini_api_key', apiKey);
      inputs.forEach(inp => { if (!inp.value) inp.value = apiKey; });
    }

    let model = localStorage.getItem('gemini_model') || '';
    if (!model) {
      const sel = document.querySelector('select[id*="model" i]');
      if (sel && sel.value) model = sel.value;
    }
    if (!model) model = 'gemini-2.5-flash';
    return { apiKey, model };
  }

  async function askCoachCarter(promptText) {
    const { apiKey, model } = findGeminiKeyAndModel();
    if (!apiKey) return '__NO_KEY__';

    const recent = getActs().slice(-25).map(a => `${getActDate(a) || ''}: ${a.name || a.title || 'Trening'} (${a.km || a.dist || 0} km, HR ${a.hr || a.avgHr || '-'}, Load ${a.load || a.trimp || '-'})`).join('\n');
    const surveys = localStorage.getItem('bdt_surveys') || '{}';
    const fullPrompt = `Jesteś Coach Carter (BTD Performance OS). Odpowiadaj konkretnie, merytorycznie, po polsku na podstawie historii treningów zawodnika z Garmina:\n${recent}\n\nAnkiety potreningowe:\n${surveys.slice(0, 600)}\n\nZADANIE:\n${promptText}`;

    const modelsToTry = Array.from(new Set([model, 'gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash']));
    let lastErr = '';
    for (const m of modelsToTry) {
      try {
        const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(m)}:generateContent?key=${encodeURIComponent(apiKey)}`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ contents: [{ parts: [{ text: fullPrompt }] }] })
        });
        const j = await res.json();
        if (!j.error && j.candidates?.[0]?.content?.parts?.[0]?.text) {
          return j.candidates[0].content.parts[0].text;
        }
        if (j.error) lastErr = j.error.message;
      } catch (e) { lastErr = e.message; }
    }
    return 'Błąd odpowiedzi Gemini API: ' + (lastErr || 'Sprawdź klucz API w zakładce Carter.');
  }

  function renderKeyPromptBox(containerEl, retryCallback) {
    containerEl.innerHTML = `
      <div class="btd-ai-box" style="border-left-color:#D97706;">
        <div style="font-weight:700;margin-bottom:6px;">Wklej jednorazowo swój klucz Google Gemini API (zostanie automatycznie wpisany także w zakładce Carter):</div>
        <div style="display:flex;gap:8px;max-width:520px;">
          <input type="password" id="btd-inline-gem-key" class="btd-v3-input" placeholder="AIzaSy...">
          <button type="button" id="btd-inline-gem-save" class="btd-v3-btn-forest">Zapisz i uruchom</button>
        </div>
      </div>`;
    containerEl.querySelector('#btd-inline-gem-save').onclick = () => {
      const val = containerEl.querySelector('#btd-inline-gem-key').value.trim();
      if (!val) return;
      // Zapisz pod wszystkimi używanymi kluczami w BTD, żeby zakładka Carter również od razu działała
      ['gemini_api_key', 'bdt_gemini_key', 'gemini_key', 'api_key'].forEach(k => localStorage.setItem(k, val));
      document.querySelectorAll('input[type="password"], input[placeholder*="klucz" i]').forEach(inp => { inp.value = val; });
      retryCallback();
    };
  }

  // FAZA 1: Uniwersalne etykiety + Licznik Tygodniowego Streaku
  function startLabelObserver() {
    const map = [
      ['Priorytet Rehabilitacyjny ACL', 'Priorytet Profilaktyki & Regeneracji'],
      ['Komfort kolana ACL', 'Komfort stawów i ścięgien'],
      ['Stan dwugłowego', 'Świeżość mięśniowa (DOMS)'],
      ['Rehabilitacja ACL', 'Profilaktyka & Regeneracja'],
      ['Core/ACL', 'Core / Stabilizacja']
    ];
    const clean = () => {
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null, false);
      let n;
      while ((n = w.nextNode())) {
        let v = n.nodeValue, ch = false;
        map.forEach(([a, b]) => { if (v.includes(a)) { v = v.replaceAll(a, b); ch = true; } });
        if (ch) n.nodeValue = v;
      }
    };
    clean();
    let t = null;
    new MutationObserver(() => { clearTimeout(t); t = setTimeout(clean, 150); }).observe(document.body, { childList: true, subtree: true });
  }

  function getISOWeek(dateStr) {
    if (!dateStr) return null;
    const d = new Date(dateStr + 'T12:00:00');
    if (isNaN(d)) return null;
    const day = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - day);
    const ys = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    return d.getUTCFullYear() + '-W' + String(Math.ceil((((d - ys) / 86400000) + 1) / 7)).padStart(2, '0');
  }

  function computeStreak() {
    const acts = getActs();
    const weeks = new Set();
    let latest = null;
    acts.forEach(a => {
      const dt = getActDate(a);
      if (dt) {
        if (!latest || dt > latest) latest = dt;
        const wk = getISOWeek(dt);
        if (wk) weeks.add(wk);
      }
    });
    const todayStr = new Date().toISOString().slice(0, 10);
    const ref = (latest && latest > todayStr) ? new Date(latest + 'T12:00:00') : new Date();
    const curWk = getISOWeek(ref.toISOString().slice(0, 10));
    let streak = 0, cur = new Date(ref);
    const doneNow = weeks.has(curWk);
    if (!doneNow) cur.setDate(cur.getDate() - 7);
    while (weeks.has(getISOWeek(cur.toISOString().slice(0, 10)))) {
      streak++;
      cur.setDate(cur.getDate() - 7);
    }
    const thisWkCnt = acts.filter(a => getISOWeek(getActDate(a)) === curWk).length;
    return { streak, doneNow, thisWkCnt, totalWeeks: weeks.size };
  }

  // ZNAJDOWANIE KONTENERA WIDOKÓW (DZIĘKI TEMU CARTER I INNE ZAKŁADKI DZIAŁAJĄ BEZ ZAKŁÓCEŃ)
  function getViewsContainer() {
    // Szukamy sekcji Cartera lub Dzisiaj po zawartości
    const allSecs = Array.from(document.querySelectorAll('main > *, .main > *, #main > *, section, .sec, .page, .tab-pane, [id^="sec-"], [id^="tab-"], [id^="page-"]'));
    for (const el of allSecs) {
      if (el.tagName !== 'ASIDE' && el.tagName !== 'MAIN' && el.textContent && el.textContent.includes('PANEL STEROWANIA COACH CARTER')) {
        if (el.parentElement && el.parentElement.children.length >= 5) {
          return el.parentElement;
        }
      }
    }
    return document.querySelector('main') || document.querySelector('.main') || document.querySelector('#main');
  }

  function injectStreakBadges() {
    const st = computeStreak();
    const db = window.BTD_CLOUD_CONNECTED
      ? '<span style="background:#00423A;color:#FFF;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;">CHMURA SUPABASE: AKTYWNA</span>'
      : '<span style="background:#D4B297;color:#0E1B1C;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;">TRYB LOKALNY</span>';
    const html = `
      <div class="btd-streak-banner">
        <div style="display:flex;align-items:center;gap:16px;">
          <div style="background:#00423A;color:#D4B297;font-weight:800;font-size:20px;padding:8px 14px;border-radius:8px;">${st.streak} TYG.</div>
          <div>
            <div style="font-weight:700;font-size:13.5px;">Seria tygodniowej aktywności z rzędu (cel: min. 1 trening / tydz.)</div>
            <div style="font-size:12px;opacity:0.75;margin-top:2px;">Bieżący tydzień: <b>${st.thisWkCnt}</b> akt. · Łącznie aktywnych tygodni w bazie: <b>${st.totalWeeks}</b></div>
          </div>
        </div>
        <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
          <span style="border:1px solid #00423A;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;">${st.doneNow ? 'TYDZIEŃ ZALICZONY' : 'ZRÓB 1 TRENING, ABY PODTRZYMAĆ'}</span>
          ${db}
        </div>
      </div>`;
    const vp = getViewsContainer();
    if (!vp) return;
    Array.from(vp.children).forEach(ch => {
      const txt = ch.textContent || '';
      if ((txt.includes('GOTOWOŚĆ DNIA') || txt.includes('WSZYSTKIE AKTYWNOŚCI')) && !ch.querySelector('.btd-streak-banner')) {
        ch.insertAdjacentHTML('afterbegin', html);
      }
    });
  }

  // SYSTEM ZAKŁADEK (SIDEBAR W FORMACIE "CIAŁO" BEZ DUŻYCH ODSTĘPÓW + EKRAN POWITALNY WELCOME PAGE)
  const customTabs = [];
  function registerTab(id, label, onOpen) {
    const vp = getViewsContainer();
    const sidebarBtns = Array.from(document.querySelectorAll('aside button, aside a, aside [data-tab], aside [data-sec]'));
    const carterSidebarBtn = sidebarBtns.find(b => b.textContent.trim().toLowerCase() === 'carter') || sidebarBtns[sidebarBtns.length - 1];
    // Klonujemy przycisk "Ciało" (zamiast "Carter"), aby nie miał linii oddzielających i dużych odstępów
    const cialoSidebarBtn = sidebarBtns.find(b => b.textContent.trim().toLowerCase().includes('cia')) || sidebarBtns[Math.max(0, sidebarBtns.length - 2)];
    if (!vp || !carterSidebarBtn || !cialoSidebarBtn) return null;

    // Ujednolicenie przycisku Carter, aby miał ten sam zwarty format co Ciało
    carterSidebarBtn.style.borderTop = 'none';
    carterSidebarBtn.style.marginTop = '0';
    carterSidebarBtn.style.paddingTop = cialoSidebarBtn.style.paddingTop || '';

    const btn = cialoSidebarBtn.cloneNode(true);
    btn.textContent = label;
    btn.removeAttribute('onclick');
    btn.removeAttribute('href');
    btn.removeAttribute('data-tab');
    btn.removeAttribute('data-sec');
    btn.setAttribute('data-btd-v3-tab', id);
    btn.classList.remove('active', 'on', 'sel', 'selected');
    btn.style.borderTop = 'none';
    btn.style.marginTop = '0';

    const prev = customTabs.length ? customTabs[customTabs.length - 1].btn : carterSidebarBtn;
    prev.parentNode.insertBefore(btn, prev.nextSibling);

    const view = document.createElement('div');
    view.id = 'btd-v3-' + id;
    view.className = 'btd-v3-view';
    view.style.display = 'none';
    vp.appendChild(view);

    function activateCustomTab() {
      // Ukryj oryginalne sekcje (zapisując informację, by móc je czysto przywrócić)
      Array.from(vp.children).forEach(c => {
        if (c.tagName === 'SCRIPT' || c.tagName === 'STYLE') return;
        if (c.textContent && c.textContent.includes('KONTEKST DNIA') && c.offsetHeight < 120) return;
        if (c.classList.contains('btd-v3-view')) {
          c.style.display = (c.id === 'btd-v3-' + id) ? 'block' : 'none';
        } else {
          c.setAttribute('data-btd-temp-hide', '1');
          c.style.display = 'none';
        }
      });
      document.querySelectorAll('aside button, aside a, aside [data-tab], aside [data-sec], aside [data-btd-v3-tab]').forEach(b => {
        b.classList.remove('active', 'on', 'sel', 'selected');
      });
      btn.classList.add('active');
      if (onOpen) onOpen();
    }

    btn.addEventListener('click', e => {
      e.preventDefault();
      e.stopPropagation();
      e.stopImmediatePropagation();
      activateCustomTab();
    });

    // Dodanie zakładki również na ekranie powitalnym (Welcome Page) obok CARTER
    const allCarterEls = Array.from(document.querySelectorAll('a, button, span, div, li')).filter(el =>
      !el.closest('aside') &&
      el.children.length === 0 &&
      el.textContent.trim().toUpperCase() === 'CARTER'
    );
    allCarterEls.forEach(welcomeCarter => {
      const wBtn = welcomeCarter.cloneNode(true);
      wBtn.textContent = label.toUpperCase();
      wBtn.removeAttribute('onclick');
      wBtn.style.cursor = 'pointer';
      welcomeCarter.parentNode.appendChild(wBtn);
      wBtn.addEventListener('click', e => {
        e.preventDefault();
        e.stopPropagation();
        // Wywołaj zamknięcie ekranu powitalnego przez oryginalny przycisk, a następnie przełącz na naszą zakładkę
        welcomeCarter.click();
        setTimeout(() => activateCustomTab(), 30);
      });
    });

    customTabs.push({ id, btn, view, activateCustomTab });

    // Gdy użytkownik kliknie dowolną oryginalną zakładkę (np. Carter, Dzisiaj, Trening), przywróć jej natywną widoczność!
    sidebarBtns.forEach(orig => {
      if (!orig.dataset.v3restoreBound) {
        orig.dataset.v3restoreBound = '1';
        orig.addEventListener('click', () => {
          customTabs.forEach(t => {
            t.view.style.display = 'none';
            t.btn.classList.remove('active', 'on', 'sel', 'selected');
          });
          Array.from(vp.children).forEach(c => {
            if (c.getAttribute('data-btd-temp-hide') === '1') {
              c.removeAttribute('data-btd-temp-hide');
              c.style.removeProperty('display');
            }
          });
        }, true); // capture=true gwarantuje przywrócenie PRZED wykonaniem natywnego przełącznika btd.py
      }
    });

    return view;
  }

  // ================= 1. ZAKŁADKA "STARTY" =================
  function buildStarty() {
    const META = {
      run_road: { label: 'Bieg uliczny', bg: '#00423A', fg: '#FFF' },
      run_trail: { label: 'Trail / Górski', bg: '#065F46', fg: '#FFF' },
      bike_road: { label: 'Szosa', bg: '#D4B297', fg: '#0E1B1C' },
      bike_mtb: { label: 'Maraton MTB', bg: '#B45309', fg: '#FFF' },
      bike_gravel: { label: 'Gravel', bg: '#D97706', fg: '#FFF' },
      hyrox: { label: 'HYROX', bg: '#112222', fg: '#D4B297' },
      runmageddon: { label: 'Runmageddon', bg: '#BE123C', fg: '#FFF' },
      formoza: { label: 'Formoza Challenge', bg: '#9F1239', fg: '#FFF' }
    };
    const loadRaces = () => {
      try {
        const arr = JSON.parse(localStorage.getItem('btd_races_library') || '[]');
        return arr.filter(r => r.id !== 'race-demo-1' && r.id !== 'race-demo-2');
      } catch (e) { return []; }
    };
    const saveRaces = list => localStorage.setItem('btd_races_library', JSON.stringify(list));

    let map = null, routeL = null, markersL = null, filter = 'all', garminCoords = [];
    const view = registerTab('starty', 'Starty', () => setTimeout(() => { render(); if (map) map.invalidateSize(); }, 60));
    if (!view) return;

    view.innerHTML = `
      <div class="btd-v3-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
        <div>
          <div class="btd-v3-kicker" style="margin-bottom:4px;">Starty — Oficjalna Biblioteka Zawodów & Mapa Wyzwań</div>
          <div style="font-size:12.5px;color:var(--btd-muted);">Wybierz bieg lub wyścig bezpośrednio ze swojej historii Garmina (automatycznie pobierze wynik i trasę GPS) lub dopisz historyczne zawody ręcznie.</div>
        </div>
        <button type="button" id="r-open-btn" class="btd-v3-btn-forest">+ Dodaj start (z Garmina lub ręcznie)</button>
      </div>

      <div id="r-form" class="btd-v3-card" style="display:none;border:2px solid #00423A;">
        <div class="btd-v3-kicker">Dodaj zawody do biblioteki Startów</div>
        <div style="background:var(--btd-canvas);border:1px solid var(--btd-border);border-radius:8px;padding:14px;margin-bottom:14px;">
          <label class="btd-v3-label" style="color:#00423A;">OPCJA 1: Wybierz trening z historii Garmina (np. Bieg Niepodległości, Półmaraton w Krakowie):</label>
          <div style="display:grid;grid-template-columns:1fr 2fr;gap:10px;">
            <input id="r-g-search" class="btd-v3-input" placeholder="Szukaj po nazwie lub dacie...">
            <select id="r-g-sel" class="btd-v3-input"></select>
          </div>
        </div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:10px;">
          <div><label class="btd-v3-label">Nazwa zawodów *</label><input id="r-name" class="btd-v3-input" placeholder="np. Bieg Niepodległości"></div>
          <div><label class="btd-v3-label">Kategoria</label>
            <select id="r-type" class="btd-v3-input">
              <option value="run_road">Bieg uliczny</option><option value="run_trail">Bieg górski / Trail</option>
              <option value="bike_road">Kolarstwo szosowe</option><option value="bike_mtb">Maraton MTB</option>
              <option value="bike_gravel">Gravel</option><option value="hyrox">HYROX</option>
              <option value="runmageddon">Runmageddon</option><option value="formoza">Formoza Challenge</option>
            </select>
          </div>
          <div><label class="btd-v3-label">Data startu</label><input id="r-date" type="date" class="btd-v3-input"></div>
          <div><label class="btd-v3-label">Miasto</label><input id="r-city" class="btd-v3-input" placeholder="np. Kraków, Poznań"></div>
          <div><label class="btd-v3-label">Dystans (km)</label><input id="r-dist" class="btd-v3-input" placeholder="np. 21.1 km"></div>
          <div><label class="btd-v3-label">Wynik netto (GG:MM:SS)</label><input id="r-time" class="btd-v3-input" placeholder="np. 01:36:45"></div>
          <div><label class="btd-v3-label">Miejsce Open</label><input id="r-place" type="number" class="btd-v3-input" placeholder="np. 140"></div>
          <div><label class="btd-v3-label">Plik .GPX (opcjonalnie)</label><input id="r-gpx" type="file" accept=".gpx" class="btd-v3-input"></div>
        </div>
        <div style="display:flex;gap:12px;align-items:center;margin-top:14px;flex-wrap:wrap;">
          <label style="font-size:12.5px;font-weight:700;cursor:pointer;"><input type="checkbox" id="r-pb"> Rekord życiowy (PB)</label>
          <input id="r-notes" class="btd-v3-input" style="max-width:380px;" placeholder="Notatka (tętno, strategia, odczucia)...">
          <button type="button" id="r-save" class="btd-v3-btn-forest">Zapisz w Startach</button>
          <button type="button" id="r-cancel" class="btd-v3-btn-ghost">Anuluj</button>
        </div>
      </div>

      <div class="btd-v3-kpi-row" id="r-kpis"></div>

      <div class="btd-v3-grid-2">
        <div>
          <div class="btd-v3-card" style="padding:14px;">
            <div class="btd-v3-kicker" style="margin-bottom:8px;">Mapa Twoich Startów i Tras GPS</div>
            <div id="r-map" style="height:420px;border-radius:8px;border:1px solid var(--btd-border);z-index:1;"></div>
          </div>

          <div class="btd-v3-card">
            <div class="btd-v3-kicker">Indywidualna Strategia Startowa & Plan Przygotowań (Coach Carter AI)</div>
            <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;">
              <div><label class="btd-v3-label">Docelowy start</label><input id="s-goal" class="btd-v3-input" value="Półmaraton 21.1 km"></div>
              <div><label class="btd-v3-label">Dystans (km)</label><input id="s-dist" type="number" step="0.1" class="btd-v3-input" value="21.1"></div>
              <div><label class="btd-v3-label">Cel czasowy (min)</label><input id="s-mins" type="number" class="btd-v3-input" value="95"></div>
              <div><label class="btd-v3-label">Tygodni do startu</label><input id="s-wks" type="number" class="btd-v3-input" value="6"></div>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px;">
              <button type="button" id="s-ai-strat" class="btd-v3-btn-forest">Strategia tempa i żywienia (Carter AI)</button>
              <button type="button" id="s-ai-plan" class="btd-v3-btn-sand">Przygotuj plan treningowy pod start (Carter AI)</button>
              <button type="button" id="s-calc" class="btd-v3-btn-ghost">Szybki kalkulator Split & Żele</button>
            </div>
            <div id="s-out"></div>
          </div>
        </div>

        <div class="btd-v3-card">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
            <div class="btd-v3-kicker" style="margin:0;">Zapisane Starty</div>
            <div id="r-filters" style="display:flex;gap:6px;flex-wrap:wrap;">
              <button type="button" class="btd-v3-btn-forest" data-f="all">Wszystkie</button>
              <button type="button" class="btd-v3-btn-ghost" data-f="run">Biegi</button>
              <button type="button" class="btd-v3-btn-ghost" data-f="bike">Rower</button>
              <button type="button" class="btd-v3-btn-ghost" data-f="ocr">HYROX / OCR</button>
            </div>
          </div>
          <div id="r-list" style="max-height:620px;overflow-y:auto;"></div>
        </div>
      </div>

      <div class="btd-v3-grid-equal">
        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Statystyki Startów (Rozkład dyscyplin i kilometrażu)</div>
          <div id="r-chart" style="height:260px;"></div>
        </div>
        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Ranking Rekordów Życiowych (PB) & Miejsc Open</div>
          <div id="r-rank"></div>
        </div>
      </div>
    `;

    function fillGarminList(q = '') {
      const sel = document.getElementById('r-g-sel');
      const acts = [...getActs()].reverse().filter(a => !q || ((a.name || a.title || '') + ' ' + (getActDate(a) || '')).toLowerCase().includes(q.toLowerCase()));
      sel.innerHTML = `<option value="">-- Wybierz trening z bazy Garmina (${acts.length} aktywności) --</option>`;
      acts.slice(0, 150).forEach((a, i) => {
        const opt = document.createElement('option');
        opt.value = i;
        opt.dataset.act = JSON.stringify(a);
        const dur = fmtHMS(a.dur || a.sec || a.duration);
        opt.textContent = `${getActDate(a) || ''} | ${a.name || a.title || 'Trening'} (${a.km || a.dist || 0} km${dur ? ', ' + dur : ''})`;
        sel.appendChild(opt);
      });
    }

    document.getElementById('r-g-search').oninput = e => fillGarminList(e.target.value);
    document.getElementById('r-g-sel').onchange = e => {
      const opt = e.target.selectedOptions[0];
      if (!opt || !opt.dataset.act) return;
      const a = JSON.parse(opt.dataset.act);
      garminCoords = extractCoords(a);
      document.getElementById('r-name').value = a.name || a.title || '';
      document.getElementById('r-date').value = getActDate(a) || '';
      if (a.km || a.dist) document.getElementById('r-dist').value = (a.km || a.dist) + ' km';
      if (a.dur || a.sec || a.duration) document.getElementById('r-time').value = fmtHMS(a.dur || a.sec || a.duration);
      if (a.hr || a.avgHr) document.getElementById('r-notes').value = `Import z Garmina · Śr. tętno: ${a.hr || a.avgHr} bpm`;
    };

    function focusMap(r) {
      if (!map) return;
      if (routeL) { map.removeLayer(routeL); routeL = null; }
      if (r.route_coords && r.route_coords.length > 1) {
        routeL = L.polyline(r.route_coords, { color: '#00423A', weight: 5 }).addTo(map);
        map.fitBounds(routeL.getBounds(), { padding: [30, 30] });
      } else if (r.lat && r.lng) map.setView([r.lat, r.lng], 13);
    }

    function shareCard(r) {
      const c = document.createElement('canvas'); c.width = 1080; c.height = 1920;
      const ctx = c.getContext('2d');
      ctx.fillStyle = '#0E1B1C'; ctx.fillRect(0, 0, 1080, 1920);
      ctx.fillStyle = '#00423A'; ctx.fillRect(70, 90, 940, 14);
      ctx.fillStyle = '#D4B297'; ctx.font = 'bold 88px Georgia, serif'; ctx.fillText('btd', 80, 210);
      ctx.fillStyle = '#F7F6F2'; ctx.font = 'bold 58px Inter, sans-serif'; ctx.fillText(r.event_name.slice(0, 28), 80, 410);
      ctx.fillStyle = '#D4B297'; ctx.font = '600 34px Inter, sans-serif'; ctx.fillText(`${r.city} · ${r.event_date}`, 80, 475);
      ctx.fillStyle = '#142425'; ctx.fillRect(80, 1240, 920, 400);
      ctx.fillStyle = '#F7F6F2'; ctx.font = 'bold 92px Inter, sans-serif'; ctx.fillText(r.official_result_str || 'UKOŃCZONO', 130, 1410);
      ctx.fillStyle = '#D4B297'; ctx.font = '700 32px Inter, sans-serif'; ctx.fillText(`Dystans: ${r.distance_label || '-'} · Seria: ${computeStreak().streak} tyg.`, 130, 1500);
      const a = document.createElement('a'); a.download = `BTD_${r.event_name.replace(/[^a-zA-Z0-9]/g,'_')}.png`; a.href = c.toDataURL(); a.click();
    }

    function render() {
      if (!map && typeof L !== 'undefined') {
        map = L.map('r-map').setView([52.07, 19.48], 6);
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '&copy; OpenStreetMap' }).addTo(map);
        markersL = L.layerGroup().addTo(map);
      }
      const all = loadRaces();
      const totKm = all.reduce((s, r) => s + (parseFloat(String(r.distance_label || '').replace(',', '.')) || 0), 0);
      const best = all.filter(r => r.place_open).sort((a, b) => a.place_open - b.place_open)[0];
      document.getElementById('r-kpis').innerHTML = `
        <div class="btd-v3-kpi"><div class="btd-v3-label">Ukończone starty</div><div class="btd-v3-kpi-val">${all.length}</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Łączny dystans startów</div><div class="btd-v3-kpi-val">${totKm.toFixed(1)} km</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Rekordy życiowe (PB)</div><div class="btd-v3-kpi-val">${all.filter(r => r.is_pb).length}</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Najwyższe miejsce Open</div><div class="btd-v3-kpi-val">${best ? '#' + best.place_open : '-'}</div></div>`;

      if (markersL) markersL.clearLayers();
      const list = all.filter(r => filter === 'all' || (filter === 'run' && r.event_type.startsWith('run_')) || (filter === 'bike' && r.event_type.startsWith('bike_')) || (filter === 'ocr' && ['hyrox','runmageddon','formoza'].includes(r.event_type)));
      const box = document.getElementById('r-list');
      box.innerHTML = list.length ? '' : '<div style="padding:24px;text-align:center;color:var(--btd-muted);font-size:13px;">Brak zapisanych startów. Kliknij <b>+ Dodaj start (z Garmina lub ręcznie)</b> w prawym górnym rogu.</div>';
      list.forEach(r => {
        const m = META[r.event_type] || { label: r.event_type, bg: '#00423A', fg: '#FFF' };
        if (markersL && r.lat && r.lng) L.circleMarker([r.lat, r.lng], { radius: 9, fillColor: m.bg, color: '#D4B297', weight: 2, fillOpacity: 0.95 }).bindPopup(`<b>${r.event_name}</b><br>${r.official_result_str || ''}`).addTo(markersL);
        const div = document.createElement('div');
        div.className = 'btd-v3-item';
        div.innerHTML = `
          <div style="display:flex;justify-content:space-between;gap:8px;">
            <div>
              <span class="btd-v3-pill" style="background:${m.bg};color:${m.fg};">${m.label}</span>
              ${r.is_pb ? '<span class="btd-v3-pill" style="background:#10B981;color:#FFF;">PB</span>' : ''}
              <div style="font-weight:700;font-size:14px;margin-top:6px;">${r.event_name}</div>
              <div style="font-size:12px;color:var(--btd-muted);">${r.event_date} · ${r.city} · ${r.distance_label || '-'}</div>
              ${r.notes ? `<div style="font-size:12px;color:var(--btd-muted);margin-top:4px;">${r.notes}</div>` : ''}
            </div>
            <div style="text-align:right;"><div style="font-size:16px;font-weight:800;color:#00423A;">${r.official_result_str || '-'}</div><div style="font-size:11px;color:var(--btd-muted);">${r.place_open ? 'Open #' + r.place_open : ''}</div></div>
          </div>
          <div style="display:flex;gap:8px;margin-top:10px;">
            <button type="button" class="btd-v3-btn-ghost b-map">Pokaż na mapie</button>
            <button type="button" class="btd-v3-btn-ghost b-card">Karta 9:16</button>
            <button type="button" class="btd-v3-btn-danger b-del" style="margin-left:auto;">Usuń</button>
          </div>`;
        div.querySelector('.b-map').onclick = () => focusMap(r);
        div.querySelector('.b-card').onclick = () => shareCard(r);
        div.querySelector('.b-del').onclick = () => { if (confirm(`Usunąć start "${r.event_name}"?`)) { saveRaces(loadRaces().filter(x => x.id !== r.id)); render(); } };
        box.appendChild(div);
      });

      if (typeof echarts !== 'undefined') {
        const cnt = {};
        all.forEach(r => { const l = META[r.event_type]?.label || r.event_type; cnt[l] = (cnt[l] || 0) + 1; });
        const ch = echarts.init(document.getElementById('r-chart'));
        ch.setOption({
          tooltip: { trigger: 'axis' }, grid: { left: 35, right: 15, top: 20, bottom: 35 },
          xAxis: { type: 'category', data: Object.keys(cnt).length ? Object.keys(cnt) : ['Brak startów'] },
          yAxis: { type: 'value', minInterval: 1 },
          series: [{ type: 'bar', data: Object.values(cnt).length ? Object.values(cnt) : [0], itemStyle: { color: '#00423A', borderRadius: [6,6,0,0] }, barMaxWidth: 42 }]
        });
      }
      document.getElementById('r-rank').innerHTML = all.length
        ? `<table class="btd-v3-table"><thead><tr><th>Zawody</th><th>Dystans</th><th>Wynik</th><th>Open</th><th>Status</th></tr></thead><tbody>${all.slice(0,10).map(r => `<tr><td><b>${r.event_name}</b><br><span style="font-size:11px;color:var(--btd-muted);">${r.event_date}</span></td><td>${r.distance_label||'-'}</td><td><b>${r.official_result_str||'-'}</b></td><td>${r.place_open?'#'+r.place_open:'-'}</td><td>${r.is_pb?'<span class="btd-v3-pill" style="background:#10B981;color:#FFF;">PB</span>':'Ukończony'}</td></tr>`).join('')}</tbody></table>`
        : '<div style="font-size:12.5px;color:var(--btd-muted);padding:12px 0;">Dodaj swoje pierwsze zawody z Garmina, aby wygenerować ranking PB i statystyki.</div>';
    }

    document.getElementById('r-open-btn').onclick = () => { garminCoords = []; fillGarminList(); document.getElementById('r-form').style.display = 'block'; };
    document.getElementById('r-cancel').onclick = () => { document.getElementById('r-form').style.display = 'none'; };
    document.getElementById('r-save').onclick = async () => {
      const name = document.getElementById('r-name').value.trim();
      if (!name) return alert('Podaj nazwę zawodów.');
      const city = document.getElementById('r-city').value.trim() || 'Polska';
      let coords = garminCoords;
      const gpx = document.getElementById('r-gpx').files[0];
      if (gpx) {
        const doc = new DOMParser().parseFromString(await gpx.text(), 'text/xml');
        coords = Array.from(doc.querySelectorAll('trkpt,rtept')).map(p => [parseFloat(p.getAttribute('lat')), parseFloat(p.getAttribute('lon'))]).filter(c => !isNaN(c[0]));
      }
      let lat = coords[0]?.[0] || 52.23, lng = coords[0]?.[1] || 21.01;
      if (!coords.length) {
        try { const g = await (await fetch(`https://nominatim.openstreetmap.org/search?format=json&limit=1&q=${encodeURIComponent(city)}`)).json(); if (g[0]) { lat = parseFloat(g[0].lat); lng = parseFloat(g[0].lon); } } catch (e) {}
      }
      const list = loadRaces();
      list.unshift({ id: 'r-' + Date.now(), event_name: name, event_type: document.getElementById('r-type').value, event_date: document.getElementById('r-date').value || new Date().toISOString().slice(0,10), city, lat, lng, distance_label: document.getElementById('r-dist').value, official_result_str: document.getElementById('r-time').value, place_open: parseInt(document.getElementById('r-place').value) || null, is_pb: document.getElementById('r-pb').checked, route_coords: coords, notes: document.getElementById('r-notes').value });
      saveRaces(list);
      document.getElementById('r-form').style.display = 'none';
      render();
    };
    document.getElementById('r-filters').onclick = e => {
      const f = e.target.getAttribute('data-f'); if (!f) return; filter = f;
      document.querySelectorAll('#r-filters button').forEach(b => b.className = b.getAttribute('data-f') === f ? 'btd-v3-btn-forest' : 'btd-v3-btn-ghost');
      render();
    };
    document.getElementById('s-calc').onclick = () => {
      const d = parseFloat(document.getElementById('s-dist').value) || 10, m = parseFloat(document.getElementById('s-mins').value) || 50, p = (m * 60) / d;
      const fmt = s => Math.floor(s/60) + ':' + String(Math.round(s%60)).padStart(2,'0');
      document.getElementById('s-out').innerHTML = `<div class="btd-ai-box"><b>Negative Split (${d} km w ${m} min):</b> 1. połowa <b>${fmt(p+4)}/km</b> · 2. połowa <b>${fmt(p-4)}/km</b> · Żele co ~30 min + 150 ml wody co 5 km.</div>`;
    };
    document.getElementById('s-ai-strat').onclick = async function runStrat() {
      const out = document.getElementById('s-out');
      out.innerHTML = '<div class="btd-ai-box">Coach Carter analizuje Twoje biegi z Garmina i przygotowuje strategię startową...</div>';
      const ans = await askCoachCarter(`Ułóż zindywidualizowaną strategię tempa, tętna i żywienia (żele energetyczne, węglowodany/h, nawodnienie) na zawody: ${document.getElementById('s-goal').value} (${document.getElementById('s-dist').value} km, cel ${document.getElementById('s-mins').value} min). Odnieś się bezpośrednio do moich ostatnich treningów z Garmina.`);
      if (ans === '__NO_KEY__') return renderKeyPromptBox(out, runStrat);
      out.innerHTML = `<div class="btd-ai-box">${ans}</div>`;
    };
    document.getElementById('s-ai-plan').onclick = async function runPlan() {
      const out = document.getElementById('s-out');
      out.innerHTML = '<div class="btd-ai-box">Coach Carter układa spersonalizowany plan przygotowań do zawodów...</div>';
      const ans = await askCoachCarter(`Ułóż ${document.getElementById('s-wks').value}-tygodniowy plan treningowy przygotowujący mnie do zawodów: ${document.getElementById('s-goal').value} (cel ${document.getElementById('s-mins').value} min) na bazie mojej obecnej formy w Garminie.`);
      if (ans === '__NO_KEY__') return renderKeyPromptBox(out, runPlan);
      out.innerHTML = `<div class="btd-ai-box">${ans}</div>`;
    };
  }

  // ================= 2. ZAKŁADKA "PLANY & ZEGAREK" =================
  function buildPlans() {
    const view = registerTab('plany', 'Plany & Zegarek', () => render());
    if (!view) return;
    const loadP = () => JSON.parse(localStorage.getItem('btd_training_plans_v3') || '[]');
    const saveP = l => localStorage.setItem('btd_training_plans_v3', JSON.stringify(l));

    view.innerHTML = `
      <div class="btd-v3-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
        <div>
          <div class="btd-v3-kicker" style="margin-bottom:4px;">Planowanie Treningów & Asystent Jednostki Dnia (Coach Carter AI)</div>
          <div style="font-size:12.5px;color:var(--btd-muted);">Układaj własne jednostki strukturalne lub wygeneruj spersonalizowany „Trening na dziś” z Coachem Carterem na bazie Twojej gotowości i historii Garmina.</div>
        </div>
        <span class="btd-v3-pill" style="background:#00423A;color:#FFF;padding:6px 12px;">Konto Garmin Connect: Połączone</span>
      </div>

      <div class="btd-v3-grid-2">
        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Konstruktor treningu & Trening na dziś (Carter AI)</div>
          <div style="display:grid;grid-template-columns:1.5fr 1fr 1fr;gap:10px;margin-bottom:12px;">
            <div><label class="btd-v3-label">Nazwa jednostki</label><input id="p-title" class="btd-v3-input" value="Interwały 5x1000m (4:15/km)"></div>
            <div><label class="btd-v3-label">Data</label><input id="p-date" type="date" class="btd-v3-input" value="${new Date().toISOString().slice(0,10)}"></div>
            <div><label class="btd-v3-label">Dyscyplina</label>
              <select id="p-disc" class="btd-v3-input">
                <option value="Bieganie">Bieganie</option>
                <option value="Rower">Rower</option>
                <option value="Siłownia">Siłownia / Stabilizacja</option>
              </select>
            </div>
          </div>

          <div class="btd-v3-label">Struktura jednostki (Rozgrzewka / Część główna / Schłodzenie):</div>
          <div id="p-steps" style="display:flex;flex-direction:column;gap:8px;margin-bottom:14px;">
            <div class="p-row" style="display:grid;grid-template-columns:1fr 1fr 1.3fr;gap:8px;"><input class="btd-v3-input s-t" value="Rozgrzewka"><input class="btd-v3-input s-d" value="15 min"><input class="btd-v3-input s-g" value="Strefa Z2 (5:20-5:40/km)"></div>
            <div class="p-row" style="display:grid;grid-template-columns:1fr 1fr 1.3fr;gap:8px;"><input class="btd-v3-input s-t" value="Część główna"><input class="btd-v3-input s-d" value="5 x 1000 m (p. 2 min)"><input class="btd-v3-input s-g" value="4:10-4:20/km (Z4)"></div>
            <div class="p-row" style="display:grid;grid-template-columns:1fr 1fr 1.3fr;gap:8px;"><input class="btd-v3-input s-t" value="Schłodzenie"><input class="btd-v3-input s-d" value="10 min"><input class="btd-v3-input s-g" value="Luźny trucht Z1"></div>
          </div>

          <div style="display:flex;gap:10px;flex-wrap:wrap;">
            <button type="button" id="p-save" class="btd-v3-btn-forest">Zapisz trening w planie</button>
            <button type="button" id="p-ai" class="btd-v3-btn-sand">Wygeneruj Trening na dziś (Coach Carter AI)</button>
          </div>
          <div id="p-ai-out"></div>
        </div>

        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Zaplanowane jednostki treningowe</div>
          <div id="p-list"></div>
        </div>
      </div>`;

    function render() {
      const plans = loadP();
      const box = document.getElementById('p-list');
      if (!plans.length) {
        box.innerHTML = '<div style="font-size:13px;color:var(--btd-muted);padding:16px 0;">Brak zapisanych jednostek. Użyj konstruktora po lewej lub wygeneruj trening z Coachem Carterem i kliknij <b>Zapisz trening w planie</b>.</div>';
        return;
      }
      box.innerHTML = plans.map(p => `
        <div class="btd-v3-item">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <div>
              <span class="btd-v3-pill" style="background:#00423A;color:#FFF;">${p.date}</span>
              <span class="btd-v3-pill" style="background:#D4B297;color:#0E1B1C;">${p.disc || 'Bieganie'}</span>
              <b style="font-size:14px;">${p.title}</b>
            </div>
            <button type="button" class="btd-v3-btn-danger" onclick="window._btdDelPlan('${p.id}')">Usuń</button>
          </div>
          <div style="font-size:12.5px;color:var(--btd-muted);margin-top:8px;line-height:1.5;">
            ${(p.steps || []).map(s => `• <b>${s.t}:</b> ${s.d} — ${s.g}`).join('<br>')}
          </div>
        </div>`).join('');
    }

    window._btdDelPlan = id => { saveP(loadP().filter(x => x.id !== id)); render(); };

    document.getElementById('p-save').onclick = () => {
      const steps = Array.from(document.querySelectorAll('.p-row')).map(r => ({ t: r.querySelector('.s-t').value, d: r.querySelector('.s-d').value, g: r.querySelector('.s-g').value }));
      const l = loadP();
      l.unshift({ id: 'p-' + Date.now(), title: document.getElementById('p-title').value, date: document.getElementById('p-date').value, disc: document.getElementById('p-disc').value, steps });
      saveP(l);
      render();
    };

    document.getElementById('p-ai').onclick = async function runTodayAI() {
      const b = document.getElementById('p-ai-out');
      b.innerHTML = '<div class="btd-ai-box">Coach Carter analizuje Twoje ostatnie obciążenia z Garmina i układa jednostkę na dziś...</div>';
      const ans = await askCoachCarter('Zaproponuj mi 1 konkretny, optymalny trening na dziś na podstawie moich ostatnich treningów w Garminie. Podaj: 1) Nazwę jednostki, 2) Rozgrzewkę (czas i tempo/HR), 3) Część główną (dokładne odcinki i tempo/HR), 4) Schłodzenie, 5) Krótkie uzasadnienie fizjologiczne.');
      if (ans === '__NO_KEY__') return renderKeyPromptBox(b, runTodayAI);
      b.innerHTML = `
        <div class="btd-ai-box">
          <div>${ans}</div>
          <div style="margin-top:12px;">
            <button type="button" id="p-save-ai-direct" class="btd-v3-btn-forest">Zapisz tę propozycję Cartera w moich zaplanowanych jednostkach</button>
          </div>
        </div>`;
      document.getElementById('p-save-ai-direct').onclick = () => {
        const l = loadP();
        l.unshift({
          id: 'p-' + Date.now(),
          title: 'Trening Dnia (Coach Carter AI)',
          date: new Date().toISOString().slice(0, 10),
          disc: document.getElementById('p-disc').value,
          steps: [{ t: 'Rekomendacja AI', d: 'Według wytycznych', g: ans.slice(0, 260) + '...' }]
        });
        saveP(l);
        render();
      };
    };
  }

  // ================= 3. ZAKŁADKA "RUN CLUBY" =================
  function buildClubs() {
    const view = registerTab('kluby', 'Run Cluby', () => setTimeout(render, 50));
    if (!view) return;
    const loadC = () => {
      try {
        const raw = localStorage.getItem('btd_run_clubs_v3');
        if (raw) return JSON.parse(raw);
      } catch (e) {}
      return [
        { id: 'm1', dt: 'Niedziela 09:00', title: 'Wspólne długie wybieganie nad Rusałką', place: 'Poznań — Jezioro Rusałka', groups: 'Grupa A: 4:45/km (18 km) · Grupa B: 5:30/km (14 km)' }
      ];
    };
    const saveC = d => localStorage.setItem('btd_run_clubs_v3', JSON.stringify(d));

    view.innerHTML = `
      <div class="btd-v3-card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;">
        <div>
          <div class="btd-v3-kicker" style="margin-bottom:4px;">Ghost Runner (Porównanie Formy Miesiąc-do-Miesiąca) & Tablica Ustawek</div>
          <div style="font-size:12.5px;color:var(--btd-muted);">Porównaj swój aktualny kilometraż i intensywność z poprzednim 30-dniowym blokiem treningowym oraz planuj wspólne treningi grupowe.</div>
        </div>
        <button type="button" id="m-toggle-form" class="btd-v3-btn-forest">+ Dodaj ustawkę / wspólny start</button>
      </div>

      <div id="m-form-box" class="btd-v3-card" style="display:none;border:2px solid #00423A;">
        <div class="btd-v3-kicker">Nowa ustawka treningowa lub wspólny wyjazd na zawody</div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;">
          <div><label class="btd-v3-label">Nazwa wydarzenia *</label><input id="m-title" class="btd-v3-input" placeholder="np. Czwartkowe interwały / Wyjazd na Półmaraton"></div>
          <div><label class="btd-v3-label">Termin i godzina</label><input id="m-dt" class="btd-v3-input" value="Czwartek 18:30"></div>
          <div><label class="btd-v3-label">Punkt zbiórki / Miasto</label><input id="m-place" class="btd-v3-input" placeholder="np. Poznań — Park Cytadela"></div>
          <div><label class="btd-v3-label">Grupy tempowe / Założenia</label><input id="m-groups" class="btd-v3-input" value="Grupa A: 4:30/km · Grupa B: 5:15/km"></div>
        </div>
        <div style="display:flex;gap:8px;margin-top:12px;">
          <button type="button" id="m-save" class="btd-v3-btn-forest">Zapisz na tablicy</button>
          <button type="button" id="m-cancel" class="btd-v3-btn-ghost">Anuluj</button>
        </div>
      </div>

      <div class="btd-v3-kpi-row" id="ghost-kpis"></div>

      <div class="btd-v3-grid-2">
        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Tablica Ustawek Treningowych & Wspólnych Wyjazdów</div>
          <div id="m-table-box"></div>
        </div>
        <div class="btd-v3-card">
          <div class="btd-v3-kicker">Wykres Ghost Runner: Ostatnie 30 dni vs Poprzednie 30 dni</div>
          <div id="ghost-chart" style="height:260px;"></div>
        </div>
      </div>`;

    function render() {
      const acts = getActs();
      let latestStr = new Date().toISOString().slice(0, 10);
      acts.forEach(a => { const d = getActDate(a); if (d && d > latestStr) latestStr = d; });
      const ref = new Date(latestStr + 'T12:00:00');
      const d30 = new Date(ref - 30 * 864e5);
      const d60 = new Date(ref - 60 * 864e5);

      const rec = acts.filter(a => { const t = new Date(getActDate(a)); return t >= d30 && t <= ref; });
      const prv = acts.filter(a => { const t = new Date(getActDate(a)); return t >= d60 && t < d30; });

      const kmRec = rec.reduce((s, a) => s + (parseFloat(a.km || a.dist || 0)), 0);
      const kmPrv = prv.reduce((s, a) => s + (parseFloat(a.km || a.dist || 0)), 0);
      const diff = kmRec - kmPrv;

      document.getElementById('ghost-kpis').innerHTML = `
        <div class="btd-v3-kpi"><div class="btd-v3-label">Objętość (Ostatnie 30 dni)</div><div class="btd-v3-kpi-val">${kmRec.toFixed(1)} km</div><div style="font-size:12px;color:var(--btd-muted);margin-top:2px;">${rec.length} jednostek treningowych</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Ghost (Poprzednie 30 dni)</div><div class="btd-v3-kpi-val">${kmPrv.toFixed(1)} km</div><div style="font-size:12px;color:var(--btd-muted);margin-top:2px;">${prv.length} jednostek treningowych</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Bilans Miesiąc-do-Miesiąca</div><div class="btd-v3-kpi-val" style="color:${diff >= 0 ? '#10B981' : '#D97706'};">${diff >= 0 ? '+' : ''}${diff.toFixed(1)} km</div><div style="font-size:12px;color:var(--btd-muted);margin-top:2px;">Progres objętości</div></div>
        <div class="btd-v3-kpi"><div class="btd-v3-label">Aktualna seria tygodni</div><div class="btd-v3-kpi-val">${computeStreak().streak} tyg.</div><div style="font-size:12px;color:var(--btd-muted);margin-top:2px;">Regularność BTD</div></div>`;

      const meetups = loadC();
      document.getElementById('m-table-box').innerHTML = meetups.length ? `
        <table class="btd-v3-table">
          <thead><tr><th>Termin</th><th>Wydarzenie & Miejsce</th><th>Grupy tempowe</th><th></th></tr></thead>
          <tbody>
            ${meetups.map(m => `
              <tr>
                <td><span class="btd-v3-pill" style="background:#00423A;color:#FFF;">${m.dt}</span></td>
                <td><b>${m.title}</b><br><span style="font-size:12px;color:var(--btd-muted);">${m.place || ''}</span></td>
                <td>${m.groups || '-'}</td>
                <td style="text-align:right;"><button type="button" class="btd-v3-btn-danger" onclick="window._btdDelMeet('${m.id}')">Usuń</button></td>
              </tr>`).join('')}
          </tbody>
        </table>` : '<div style="font-size:13px;color:var(--btd-muted);padding:12px 0;">Brak zaplanowanych ustawek.</div>';

      if (typeof echarts !== 'undefined') {
        const ch = echarts.init(document.getElementById('ghost-chart'));
        ch.setOption({
          tooltip: { trigger: 'axis' },
          grid: { left: 45, right: 20, top: 20, bottom: 35 },
          xAxis: { type: 'category', data: ['Poprzednie 30 dni (Ghost)', 'Ostatnie 30 dni (Aktualnie)'] },
          yAxis: { type: 'value', name: 'km' },
          series: [{
            type: 'bar',
            data: [
              { value: Number(kmPrv.toFixed(1)), itemStyle: { color: '#D4B297', borderRadius: [6,6,0,0] } },
              { value: Number(kmRec.toFixed(1)), itemStyle: { color: '#00423A', borderRadius: [6,6,0,0] } }
            ],
            barMaxWidth: 56
          }]
        });
      }
    }

    window._btdDelMeet = id => { saveC(loadC().filter(x => x.id !== id)); render(); };
    document.getElementById('m-toggle-form').onclick = () => { document.getElementById('m-form-box').style.display = 'block'; };
    document.getElementById('m-cancel').onclick = () => { document.getElementById('m-form-box').style.display = 'none'; };
    document.getElementById('m-save').onclick = () => {
      const t = document.getElementById('m-title').value.trim();
      if (!t) return alert('Podaj nazwę wydarzenia.');
      const d = loadC();
      d.unshift({ id: 'm-' + Date.now(), title: t, dt: document.getElementById('m-dt').value, place: document.getElementById('m-place').value, groups: document.getElementById('m-groups').value });
      saveC(d);
      document.getElementById('m-form-box').style.display = 'none';
      render();
    };
  }

  window.addEventListener('DOMContentLoaded', () => {
    startLabelObserver();
    injectStreakBadges();
    buildStarty();
    buildPlans();
    buildClubs();
    findGeminiKeyAndModel();
  });
})();
</script>
<!-- ================= END BTD FULL SUITE V3.3 ================= -->
'''

BAT_CONTENT = """@echo off
cd /d "%~dp0"
start http://localhost:5000
python app.py
pause
"""

def main():
    if os.path.exists(BTD_PATH):
        with open(BTD_PATH, "r", encoding="utf-8") as f:
            btd_code = f.read()

        orig_len = len(btd_code)

        # Chirurgiczne wycięcie każdego osieroconego bloku (nawet gdy brakuje otwierającego komentarza <!-- === BTD)
        while "END BTD" in btd_code:
            end_m = re.search(r"<!--\s*=+\s*END BTD[^>]*-->\s*", btd_code)
            if not end_m:
                break
            end_pos = end_m.end()
            chunk = btd_code[:end_pos]
            starts = [
                chunk.rfind("<!-- ================= BTD"),
                chunk.rfind("<style>\n  .btd-v3-view"),
                chunk.rfind("<style>\r\n  .btd-v3-view"),
                chunk.rfind("<style>\n  /* Dopasowanie do kanonu BTD"),
                chunk.rfind("<style>\r\n  /* Dopasowanie do kanonu BTD"),
                chunk.rfind("<style>\n  .btd-streak-badge"),
                chunk.rfind("<style>\r\n  .btd-streak-badge"),
            ]
            start_pos = max(starts)
            if start_pos != -1:
                btd_code = btd_code[:start_pos] + btd_code[end_pos:]
            else:
                break

        btd_code = btd_code.replace('"\n</body>"', '"</body>"').replace("'\n</body>'", "'</body>'")

        with open(BTD_PATH, "w", encoding="utf-8") as f:
            f.write(btd_code)

        removed = orig_len - len(btd_code)
        compile(btd_code, BTD_PATH, "exec")
        print(f"[OK] Oczyszczono btd.py (usunięto {removed} znaków starych skryptów) i zweryfikowano składnię.")

    with open(V3_HTML_PATH, "w", encoding="utf-8") as f:
        f.write(V3_SUITE_HTML.strip())
    print("[OK] Zapisano v3_suite.html (zwarty pasek boczny + Welcome Page + naprawiony Carter).")

    with open(APP_PATH, "w", encoding="utf-8") as f:
        f.write(APP_PY)
    compile(APP_PY, APP_PATH, "exec")
    print("[OK] Zaktualizowano app.py.")

    with open(BAT_PATH, "w", encoding="utf-8") as f:
        f.write(BAT_CONTENT)
    print("[OK] Zaktualizowano start_btd.bat.")

if __name__ == "__main__":
    main()