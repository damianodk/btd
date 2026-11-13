"""Krok 6: buduje dashboard.html (Wersja PRO+ Ultimate - 11 Modułów: Dzisiaj, Kalendarz, Trening, Siłownia, Dieta, Fizjologia, Biomechanika, Sen, Mapy, Ciało, Carter)"""
import base64, json, os, sys, webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
DATA = arg("--data", os.path.join(HERE, "data"))
OUT = arg("--out", os.path.join(HERE, "dashboard.html"))

def load(path, default):
    try:
        with open(path, encoding="utf-8") as f: return json.load(f)
    except Exception: return default

D = {k: load(os.path.join(DATA, k + ".json"), [] if k == "activities" else {}) for k in ("activities", "daily", "sleep", "hrv", "weight")}
D["acts"] = D.pop("activities")
D["splits"] = load(os.path.join(DATA, "splits.json"), {})
D["tracks"] = load(os.path.join(DATA, "tracks.json"), {})

def slim_sleep(r):
    if not isinstance(r, dict): return {}
    raw = r.get("raw") or {}
    out = {k: r.get(k) for k in ("total", "deep", "light", "rem", "awake", "score")}
    out["x"] = {k: v for k, v in raw.items() if not isinstance(v, (list, dict))}
    out["sub"] = raw.get("sleepScores") if isinstance(raw.get("sleepScores"), dict) else None
    return out

def slim_daily(r):
    if not isinstance(r, dict): return {}
    raw = r.get("raw") or {}
    out = {k: v for k, v in r.items() if k != "raw" and not isinstance(v, (list, dict))}
    out["x"] = {k: v for k, v in raw.items() if not isinstance(v, (list, dict))}
    for k in (
        "fitnessAge", "chronologicalAge", "minSpO2", "averageSpO2", "lowestSpO2",
        "bodyBatteryHighestValue", "bodyBatteryLowestValue", "bodyBatteryMostRecentValue",
        "bodyBatteryChargedValue", "bodyBatteryDrainedValue",
        "avgWakingRespirationValue", "highestRespirationValue", "lowestRespirationValue",
        "totalSteps", "dailyStepGoal", "totalKilocalories", "activeKilocalories", "bmrKilocalories"
    ):
        if out.get(k) is None and raw.get(k) is not None:
            out[k] = raw.get(k)
    return out

def slim_hrv(r):
    if not isinstance(r, dict): return {}
    raw = r.get("raw") or {}
    out = {k: v for k, v in r.items() if k != "raw" and not isinstance(v, (list, dict))}
    out["x"] = {k: v for k, v in raw.items() if not isinstance(v, (list, dict))}
    if isinstance(raw.get("baseline"), dict): out["baseline"] = raw["baseline"]
    return out

def slim_act(a):
    if not isinstance(a, dict): return {}
    raw = a.get("raw") or {}
    out = {k: v for k, v in a.items() if k != "raw"}
    for k in (
        "vO2MaxValue", "vo2MaxValue", "lactateThresholdBpm", "lactateThresholdSpeed",
        "aerobicTrainingEffect", "anaerobicTrainingEffect",
        "averageRunningCadenceInStepsPerMinute", "maxRunningCadenceInStepsPerMinute",
        "averageGroundContactTime", "averageStrideLength", "averageVerticalOscillation",
        "averageVerticalRatio", "maxHR", "calories", "avgPower", "normPower"
    ):
        if out.get(k) is None and raw.get(k) is not None:
            out[k] = raw.get(k)
    return out

D["sleep"] = {d: slim_sleep(r) for d, r in (D["sleep"] or {}).items()}
D["daily"] = {d: slim_daily(r) for d, r in (D["daily"] or {}).items()}
D["hrv"] = {d: slim_hrv(r) for d, r in (D["hrv"] or {}).items()}
D["acts"] = [slim_act(a) for a in (D["acts"] or [])]

LOGO_B64 = ""
for cand in ("logo.jpg", "logo.png", "logo.jpeg"):
    lp = os.path.join(HERE, cand)
    if os.path.exists(lp):
        try:
            with open(lp, "rb") as lf:
                mime = "image/png" if cand.endswith(".png") else "image/jpeg"
                LOGO_B64 = f"data:{mime};base64," + base64.b64encode(lf.read()).decode("ascii")
                break
        except Exception:
            pass

TEMPLATE = r'''<!doctype html><html lang="pl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>BDT Performance OS</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<style>
:root {
  --bg: #F7F7F7; --card: #FFFFFF; --card-hover: #F7F6F2; --ln: #E2E2E2;
  --text-main: #112222; --text-mut: #333333; --text-dim: #9EA0A4;
  --accent-primary: #00423A; --accent-secondary: #294138; --accent-tertiary: #AF523D; --accent-dark: #0E1B1C; --accent-graphite: #212934;
  --shadow-sm: 0 1px 3px rgba(17, 34, 34, 0.08); --shadow-md: 0 4px 10px rgba(17, 34, 34, 0.1); --shadow-lg: 0 12px 24px -4px rgba(17, 34, 34, 0.15);
}

body.dark-mode {
  --bg: #0E1B1C; --card: #142425; --card-hover: #1C3132; --ln: #294138;
  --text-main: #F7F6F2; --text-mut: #AF523D; --text-dim: #9EA0A4;
  --accent-primary: #AF523D; --accent-secondary: #00423A; --accent-tertiary: #AF523D;
  --shadow-sm: 0 2px 5px rgba(0,0,0,0.4); --shadow-md: 0 6px 14px rgba(0,0,0,0.5); --shadow-lg: 0 14px 28px rgba(0,0,0,0.65);
}

* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text-main); font: 14px/1.5 'Inter', sans-serif; -webkit-font-smoothing: antialiased; display: flex; height: 100vh; overflow: hidden; transition: background 0.25s, color 0.25s; }
::-webkit-scrollbar { width: 8px; height: 8px; } ::-webkit-scrollbar-track { background: transparent; } ::-webkit-scrollbar-thumb { background: #9EA0A4; border-radius: 0px; }

/* WELCOME PAGE */
#welcome-screen {
    position: fixed; top: 0; left: 0; width: 100vw; height: 100vh;
    background: radial-gradient(circle at 50% 45%, #00423A 0%, #112222 60%, #0E1B1C 100%);
    z-index: 99999; display: flex; flex-direction: column; justify-content: center; align-items: center;
    transition: opacity 0.45s ease, visibility 0.45s ease;
}
#welcome-screen.hidden { opacity: 0; visibility: hidden; pointer-events: none; }
.welcome-top-nav { position: absolute; top: 36px; left: 50px; right: 50px; display: flex; gap: 26px; z-index: 10; flex-wrap: wrap; }
.welcome-nav-btn {
    background: transparent; border: none; color: rgba(255,255,255,0.72);
    font-size: 12.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1.8px;
    cursor: pointer; transition: all 0.25s; padding: 6px 0; font-family: 'Inter', sans-serif;
    border-bottom: 2px solid transparent; box-shadow: none;
}
.welcome-nav-btn:hover { color: #FFFFFF; border-bottom-color: #AF523D; transform: translateY(-1px); }
.welcome-logo-container { width: 340px; height: 340px; display: flex; justify-content: center; align-items: center; cursor: pointer; }
.welcome-logo-container img { max-width: 100%; max-height: 100%; object-fit: contain; filter: drop-shadow(0px 12px 28px rgba(0,0,0,0.45)); animation: floatLogo 4s ease-in-out infinite; }
@keyframes floatLogo { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }

/* SIDEBAR */
aside { width: 245px; background: var(--card); border-right: 1px solid var(--ln); display: flex; flex-direction: column; z-index: 100; flex-shrink: 0; transition: background 0.25s, border-color 0.25s; }
.brand { padding: 22px 20px 14px; display: flex; flex-direction: column; align-items: center; border-bottom: 1px solid var(--ln); text-align: center; cursor: pointer; }
.brand img { height: 115px; width: 100%; object-fit: contain; }
.brand small { margin-top: 6px; color: var(--text-dim); font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; }

nav { flex: 1; padding: 14px 12px; display: flex; flex-direction: column; gap: 3px; overflow-y: auto; }
.nav-btn { background: transparent; border: none; border-radius: 8px; padding: 10px 16px; color: var(--text-mut); font-weight: 600; font-size: 13.5px; text-align: left; cursor: pointer; transition: all 0.18s ease; display: flex; align-items: center; justify-content: space-between; box-shadow: none; letter-spacing: 0.2px; }
.nav-btn:hover { background: var(--card-hover); color: var(--text-main); }
.nav-btn.active { background: #00423A; color: #FFFFFF; font-weight: 700; }
body.dark-mode .nav-btn.active { background: #AF523D; color: #0E1B1C; }

/* MAIN CONTENT */
.content-wrapper { flex: 1; overflow-y: auto; padding: 24px 36px; position: relative; }
main { max-width: 1320px; margin: 0 auto; }

/* COACH INSIGHT BOX */
.coach-insight { background: linear-gradient(135deg, #0E1B1C, #00423A); color: #FFFFFF; padding: 20px 24px; border-radius: 12px; margin-bottom: 22px; box-shadow: var(--shadow-md); display: flex; align-items: flex-start; gap: 16px; border-left: 6px solid #AF523D; }
.coach-insight-icon { font-size: 14px; line-height: 1; background: rgba(175,82,61,0.2); padding: 11px; border-radius: 8px; color: #AF523D; font-weight: 800; letter-spacing: 0.5px; flex-shrink: 0; }
.coach-insight-content h4 { margin: 0 0 6px 0; font-size: 11.5px; text-transform: uppercase; letter-spacing: 1px; color: #AF523D; }
.coach-insight-content p { margin: 0; font-size: 13.5px; line-height: 1.6; color: #F7F6F2; }

/* CONTROLS */
.top-bar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; flex-wrap: wrap; gap: 12px; }
.global-date { display: flex; align-items: center; gap: 10px; background: var(--card); padding: 6px 14px; border-radius: 10px; border: 1px solid var(--ln); box-shadow: var(--shadow-sm); }
.global-date label { font-weight: 700; color: var(--accent-primary); font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; }
.global-date input { border: 1px solid var(--ln); padding: 5px 10px; border-radius: 6px; color: var(--text-main); background: var(--bg); font-family: inherit; font-weight: 600; box-shadow: none; color-scheme: light dark; }

.card { background: var(--card); border: 1px solid var(--ln); border-radius: 14px; padding: 24px; margin-bottom: 22px; box-shadow: var(--shadow-sm); transition: background 0.25s, border-color 0.25s; }
h2 { margin: 0 0 16px; font-size: 13.5px; letter-spacing: 0.6px; text-transform: uppercase; font-weight: 800; color: var(--accent-primary); display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
h2 small { text-transform: none; letter-spacing: 0; font-weight: 500; font-size: 12px; color: var(--text-dim); }
.title-wrap { display: inline-flex; align-items: center; gap: 8px; }

/* IKONKI INFORMACYJNE "i" */
.info-tip {
    display: inline-flex; justify-content: center; align-items: center;
    width: 18px; height: 18px; border-radius: 50%;
    background: rgba(0, 66, 58, 0.12); color: var(--accent-primary);
    border: 1px solid var(--accent-primary);
    font-size: 11px; font-weight: 800; font-family: Georgia, serif; font-style: italic;
    cursor: help; position: relative; text-transform: none; letter-spacing: 0; flex-shrink: 0;
}
body.dark-mode .info-tip { background: rgba(175, 82, 61, 0.18); color: #AF523D; border-color: #AF523D; }
.info-tip:hover::after {
    content: attr(data-info);
    position: absolute; bottom: 135%; left: 0;
    width: 320px; padding: 12px 15px;
    background: #0E1B1C; color: #F7F6F2; border: 1px solid #AF523D;
    border-radius: 8px; font-size: 12px; font-weight: 500; font-family: 'Inter', sans-serif; font-style: normal;
    line-height: 1.55; white-space: pre-line; z-index: 3000;
    box-shadow: 0 12px 24px rgba(0,0,0,0.45); pointer-events: none; text-align: left;
}

.scale-legend { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; padding-top: 10px; border-top: 1px dashed var(--ln); font-size: 11px; color: var(--text-mut); }
.scale-badge { padding: 3px 8px; border-radius: 4px; background: var(--card-hover); border: 1px solid var(--ln); font-weight: 600; }

button, select, input, textarea { font: inherit; padding: 8px 13px; border-radius: 8px; border: 1px solid var(--ln); background: var(--card); color: var(--text-main); cursor: pointer; transition: all 0.18s ease; color-scheme: light dark; }
button:hover, select:hover { border-color: var(--accent-primary); }
input:focus, textarea:focus, select:focus { outline: none; border-color: var(--accent-primary); box-shadow: 0 0 0 3px rgba(0, 66, 58, 0.15); }
button.btn-primary { background: #00423A; color: #FFFFFF; border: 1px solid #00423A; font-weight: 700; }
body.dark-mode button.btn-primary { background: #AF523D; color: #0E1B1C; border-color: #AF523D; }
button.btn-primary:hover { opacity: 0.92; transform: translateY(-1px); }
button.btn-sec { background: var(--card-hover); color: var(--accent-primary); border: 1px solid var(--accent-primary); font-weight: 700; }

.chips { display: flex; gap: 6px; flex-wrap: wrap; }
.chips button { border-radius: 6px; background: var(--card); border: 1px solid var(--ln); font-weight: 700; font-size: 12.5px; color: var(--text-mut); padding: 7px 15px; box-shadow: none; text-transform: uppercase; letter-spacing: 0.4px; }
.chips button:hover { background: var(--card-hover); color: var(--text-main); }
.chips button.on { background: #00423A; color: #FFFFFF; border-color: #00423A; }
body.dark-mode .chips button.on { background: #AF523D; color: #0E1B1C; border-color: #AF523D; }

.kp { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 22px; }
.k { background: var(--card-hover); border: 1px solid var(--ln); border-radius: 12px; padding: 18px 20px; box-shadow: var(--shadow-sm); }
.k small { font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: var(--text-mut); font-weight: 700; display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px; }
.k b { display: block; font-size: 26px; font-weight: 800; color: var(--text-main); line-height: 1.15; }
.k em { font-size: 12px; color: var(--text-dim); font-style: normal; display: inline-block; margin-top: 4px; font-weight: 600; }

.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); gap: 22px; margin-bottom: 22px; } .grid2 .card { margin: 0; }
.grid3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; margin-bottom: 22px; } .grid3 .card { margin: 0; }
.grid4 { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 16px; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--ln); }
.chart-container { width: 100%; height: 310px; }
.chart-large { width: 100%; height: 350px; }
.chart-mini { width: 100%; height: 130px; }

.r-factors { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-top: 12px; padding-top: 14px; border-top: 1px solid var(--ln); }
.r-fac { background: var(--card-hover); padding: 10px 12px; border-radius: 8px; text-align: center; border: 1px solid var(--ln); }
.r-fac span { display: block; font-size: 10.5px; color: var(--text-mut); font-weight: 700; text-transform: uppercase; }
.r-fac b { display: block; font-size: 15px; color: var(--accent-primary); margin-top: 2px; font-weight: 800; }

.evo-bar-row { margin-bottom: 12px; }
.evo-bar-hd { display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; margin-bottom: 4px; color: var(--text-main); }
.evo-bar-hd span:last-child { color: var(--accent-primary); font-weight: 800; }
.evo-bar-bg { height: 8px; background: var(--ln); border-radius: 0px; overflow: hidden; }
.evo-bar-fill { height: 100%; background: linear-gradient(90deg, #AF523D, #00423A); border-radius: 0px; }
.zone-dot { display: inline-block; width: 10px; height: 10px; border-radius: 0px; margin-right: 8px; }

/* DZISIAJ - STATUS & SURVEY */
.verdict-banner { background: linear-gradient(135deg, #00423A, #0E1B1C); color: #fff; border-radius: 14px; padding: 26px 30px; margin-bottom: 22px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 20px; border-left: 8px solid #AF523D; box-shadow: var(--shadow-md); }
.verdict-badge { display: inline-block; padding: 5px 12px; background: #AF523D; color: #0E1B1C; font-weight: 800; font-size: 11px; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }
.verdict-title { font-size: 24px; font-weight: 800; margin: 0 0 6px 0; letter-spacing: -0.4px; }
.verdict-sub { margin: 0; color: rgba(255,255,255,0.85); font-size: 13.5px; max-width: 760px; line-height: 1.55; }
.verdict-score-box { text-align: center; background: rgba(255,255,255,0.08); border: 1px solid rgba(175,82,61,0.4); padding: 16px 26px; border-radius: 12px; min-width: 150px; }
.verdict-score-box b { display: block; font-size: 38px; font-weight: 800; color: #AF523D; line-height: 1; }
.verdict-score-box span { font-size: 11px; text-transform: uppercase; letter-spacing: 1px; color: #fff; font-weight: 700; margin-top: 6px; display: block; }

.signal-list { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }
.signal-item { padding: 12px 14px; border-radius: 8px; background: var(--card-hover); border-left: 4px solid #00423A; font-size: 13px; line-height: 1.5; }
.signal-item.warn { border-left-color: #AF523D; background: rgba(175,82,61,0.12); }
.signal-item.alert { border-left-color: #212934; }

.survey-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 16px; }
.survey-box { background: var(--card-hover); border: 1px solid var(--ln); padding: 12px 14px; border-radius: 10px; }
.survey-box label { display: flex; justify-content: space-between; font-size: 11.5px; font-weight: 700; color: var(--text-main); margin-bottom: 8px; }
.survey-box label b { color: var(--accent-primary); font-size: 14px; }
.survey-box input[type=range] { width: 100%; padding: 0; accent-color: #00423A; cursor: pointer; }
body.dark-mode .survey-box input[type=range] { accent-color: #AF523D; }

/* KALENDARZ */
.cal-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; flex-wrap: wrap; gap: 12px; }
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; }
.cal-dow { text-align: center; font-size: 11px; font-weight: 800; text-transform: uppercase; color: var(--text-mut); padding: 8px 0; letter-spacing: 1px; }
.cal-cell { min-height: 112px; background: var(--card-hover); border: 1px solid var(--ln); border-radius: 8px; padding: 8px; display: flex; flex-direction: column; gap: 4px; cursor: pointer; transition: all 0.15s; position: relative; }
.cal-cell:hover { border-color: var(--accent-primary); transform: translateY(-2px); box-shadow: var(--shadow-sm); }
.cal-cell.active-day { border: 2px solid var(--accent-primary); background: rgba(0,66,58,0.06); }
body.dark-mode .cal-cell.active-day { background: rgba(175,82,61,0.12); }
.cal-cell.other-month { opacity: 0.35; }
.cal-day-top { display: flex; justify-content: space-between; align-items: center; font-size: 12px; font-weight: 800; margin-bottom: 2px; }
.cal-tag { font-size: 10.5px; font-weight: 700; padding: 3px 6px; border-radius: 3px; color: #fff; background: #00423A; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cal-tag.bike { background: #AF523D; color: #0E1B1C; }
.cal-tag.gym { background: #212934; color: #fff; }
.cal-tag.foot { background: #294138; color: #fff; }
.cal-tag.plan { background: transparent; border: 1px dashed var(--accent-primary); color: var(--accent-primary); }
.cal-tag.conflict { background: #212934; border-left: 3px solid #AF523D; color: #AF523D; }

/* SIŁOWNIA & DIETA */
.ex-row { display: grid; grid-template-columns: 2fr 1.1fr 0.7fr 0.8fr 0.9fr 0.9fr 0.7fr auto; gap: 8px; align-items: center; margin-bottom: 8px; }
.ex-row input, .ex-row select { width: 100%; padding: 7px 10px; font-size: 13px; }
.check-pill { display: inline-flex; align-items: center; gap: 8px; padding: 10px 14px; background: var(--card-hover); border: 1px solid var(--ln); border-radius: 8px; font-weight: 600; font-size: 13px; cursor: pointer; user-select: none; }
.check-pill input { width: 16px; height: 16px; margin: 0; accent-color: #00423A; }

.race-banner { background: linear-gradient(135deg, #0E1B1C, #00423A); color: #fff; padding: 18px 24px; border-radius: 12px; margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; }
.race-banner h3 { margin: 0; font-size: 20px; font-weight: 800; color: #fff; }
.race-banner-stats { display: flex; gap: 24px; flex-wrap: wrap; }
.race-stat span { display: block; font-size: 10px; text-transform: uppercase; letter-spacing: 1px; color: #AF523D; font-weight: 700; }
.race-stat b { font-size: 18px; font-weight: 800; color: #fff; }

.gear-item { background: var(--card-hover); border: 1px solid var(--ln); border-radius: 10px; padding: 16px; margin-bottom: 12px; }
.gear-bar { height: 10px; background: var(--ln); border-radius: 0px; overflow: hidden; margin-top: 8px; }
.gear-fill { height: 100%; background: linear-gradient(90deg, #AF523D, #00423A); border-radius: 0px; }

table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13.5px; }
th { text-align: left; padding: 11px 14px; color: var(--text-mut); font-weight: 700; font-size: 11px; text-transform: uppercase; border-bottom: 2px solid var(--ln); }
td { padding: 11px 14px; border-bottom: 1px solid var(--ln); color: var(--text-main); }
tr:last-child td { border-bottom: none; }
.cl { cursor: pointer; transition: 0.15s; } .cl:hover td { background: var(--card-hover); }

.tab-content { display: none; } 
.tab-content.active { display: block; animation: fadeIn 0.25s ease; }
@keyframes fadeIn { from { opacity:0; transform:translateY(5px); } to { opacity:1; transform:translateY(0); } }

/* MODAL */
.md { display: none; position: fixed; inset: 0; background: rgba(14, 27, 28, 0.85); z-index: 2000; justify-content: center; align-items: flex-start; padding: 3vh 20px; overflow-y: auto; backdrop-filter: blur(6px); }
.mb { background: var(--card); border: 1px solid var(--ln); border-radius: 18px; padding: 30px; max-width: 1120px; width: 100%; box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5); margin: auto; }

/* AI CHAT */
.chat-box { display: flex; flex-direction: column; height: 600px; background: var(--bg); border: 1px solid var(--ln); border-radius: 12px; overflow: hidden; }
.chat-hist { flex: 1; padding: 24px; overflow-y: auto; display: flex; flex-direction: column; gap: 18px; }
.msg { max-width: 85%; padding: 16px 20px; border-radius: 12px; line-height: 1.6; font-size: 14px; box-shadow: var(--shadow-sm); }
.msg.ai { background: var(--card); border: 1px solid var(--ln); align-self: flex-start; color: var(--text-main); }
.msg.user { background: #00423A; color: #FFFFFF; align-self: flex-end; }
.chat-inp { display: flex; padding: 16px; background: var(--card); border-top: 1px solid var(--ln); gap: 12px; align-items: flex-end; }
.chat-inp textarea { flex: 1; border-radius: 8px; padding: 12px 16px; resize: none; height: 50px; max-height: 140px; background: var(--bg); border: 1px solid var(--ln); color: var(--text-main); }

.comp-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(135px, 1fr)); gap: 12px; margin-bottom: 16px; }
.comp-grid div { display: flex; flex-direction: column; gap: 5px; }
.comp-grid label { font-size: 11px; font-weight: 700; color: var(--text-mut); text-transform: uppercase; }
.comp-grid input, .comp-grid select { width: 100%; background: var(--bg); color: var(--text-main); }
</style></head><body>

<!-- WELCOME PAGE -->
<div id="welcome-screen">
    <div class="welcome-top-nav">
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-today')">Dzisiaj</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-calendar')">Kalendarz</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-summary')">Trening</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-gym')">Siłownia</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-diet')">Dieta</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-health')">Fizjologia</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-biomech')">Biomechanika</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-sleep')">Sen</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-maps')">Mapy</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-body')">Ciało</button>
        <button class="welcome-nav-btn" onclick="closeWelcome('tab-ai')">Carter</button>
    </div>
    <div class="welcome-logo-container" onclick="closeWelcome('tab-today')" title="Kliknij, aby wejść do panelu">
        <img id="welcome-logo" alt="BDT" src="data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 260'%3E%3Cg fill='%23FFFFFF' font-family='Georgia, serif'%3E%3Ctext x='45' y='195' font-size='145'%3Eb%3C/text%3E%3Ctext x='132' y='195' font-size='195'%3Et%3C/text%3E%3Ctext x='180' y='195' font-size='145'%3Ed%3C/text%3E%3C/g%3E%3Cpath d='M 32 150 Q 145 65 255 110' fill='none' stroke='%23FFFFFF' stroke-width='5' stroke-linecap='round'/%3E%3Cpath d='M 60 185 Q 160 235 260 185' fill='none' stroke='%23FFFFFF' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E">
    </div>
</div>

<aside>
  <div class="brand" onclick="showWelcome()" title="Powrót do ekranu powitalnego">
    <img id="sidebar-logo" alt="BDT" src="data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 260'%3E%3Cg fill='%2300423A' font-family='Georgia, serif'%3E%3Ctext x='45' y='195' font-size='145'%3Eb%3C/text%3E%3Ctext x='132' y='195' font-size='195'%3Et%3C/text%3E%3Ctext x='180' y='195' font-size='145'%3Ed%3C/text%3E%3C/g%3E%3Cpath d='M 32 150 Q 145 65 255 110' fill='none' stroke='%2300423A' stroke-width='5' stroke-linecap='round'/%3E%3Cpath d='M 60 185 Q 160 235 260 185' fill='none' stroke='%2300423A' stroke-width='4' stroke-linecap='round'/%3E%3C/svg%3E">
    <small id="sub"></small>
  </div>
  <nav id="sidebar-nav">
    <button class="nav-btn active" data-target="tab-today" onclick="switchTab('tab-today')">Dzisiaj</button>
    <button class="nav-btn" data-target="tab-calendar" onclick="switchTab('tab-calendar')">Kalendarz</button>
    <button class="nav-btn" data-target="tab-summary" onclick="switchTab('tab-summary')">Trening</button>
    <button class="nav-btn" data-target="tab-gym" onclick="switchTab('tab-gym')">Siłownia</button>
    <button class="nav-btn" data-target="tab-diet" onclick="switchTab('tab-diet')">Dieta</button>
    <button class="nav-btn" data-target="tab-health" onclick="switchTab('tab-health')">Fizjologia</button>
    <button class="nav-btn" data-target="tab-biomech" onclick="switchTab('tab-biomech')">Biomechanika</button>
    <button class="nav-btn" data-target="tab-sleep" onclick="switchTab('tab-sleep')">Sen</button>
    <button class="nav-btn" data-target="tab-maps" onclick="switchTab('tab-maps')">Mapy</button>
    <button class="nav-btn" data-target="tab-body" onclick="switchTab('tab-body')">Ciało</button>
    <button class="nav-btn" data-target="tab-ai" onclick="switchTab('tab-ai')" style="margin-top:10px; border-top:1px solid var(--ln); padding-top:14px; border-radius:0;">Carter</button>
  </nav>
  <div style="padding: 12px 12px; border-top: 1px solid var(--ln);">
    <button class="nav-btn" id="theme-btn" onclick="toggleTheme()" style="width:100%; justify-content:center; background:var(--card-hover); border:1px solid var(--ln); font-size:12.5px;">🌙 Tryb Ciemny</button>
  </div>
</aside>

<div class="content-wrapper">
    <div class="top-bar">
        <div class="chips" id="chips"></div>
        <div class="global-date">
            <label>Kontekst Dnia:</label>
            <input type="date" id="global-date">
        </div>
    </div>
    
<main>
  <!-- ========================================== -->
  <!-- TAB 0: DZISIAJ (DEFAULT EXECUTIVE HUB)     -->
  <!-- ========================================== -->
  <div id="tab-today" class="tab-content active">
    <div id="today-verdict-container"></div>
    <section class="kp" id="kp-today"></section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Sygnały Pozytywne & Adaptacja <i class="info-tip" data-info="Automatyczna lista mocnych stron i prawidłowych wskaźników fizjologicznych wykrytych w Twoich najnowszych danych z Garmina.">i</i></span></h2>
            <ul class="signal-list" id="today-positives"></ul>
        </div>
        <div class="card">
            <h2><span class="title-wrap">Obszary Ryzyka & Ostrzeżenia <i class="info-tip" data-info="System wczesnego ostrzegania (Red Flags) kontrolujący skoki ACWR, niedobór snu, spadek HRV, deficyt siły zginaczy po ACL oraz zużycie obuwia.">i</i></span></h2>
            <ul class="signal-list" id="today-warnings"></ul>
        </div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2>
                <span class="title-wrap">Szybka Ankieta Potreningowa (Skala 1–10) <i class="info-tip" data-info="Subiektywna ocena treningu (RPE, stabilność kolana ACL, zmęczenie dwugłowych, energia i technika).&#10;Zapisana ankieta trafia bezpośrednio do pamięci Coacha Cartera, który uwzględnia Twoje odczucia przy analizie i planowaniu kolejnej jednostki.">i</i></span>
                <select id="today-survey-act-select" style="min-width:240px; font-weight:700;"></select>
            </h2>
            <div class="survey-grid">
                <div class="survey-box">
                    <label><span>1. Odczuwany Wysiłek (RPE)</span><b id="sv-lbl-1">6/10</b></label>
                    <input type="range" min="1" max="10" value="6" id="sv-rpe" oninput="$('#sv-lbl-1').textContent=this.value+'/10'">
                    <small style="color:var(--text-dim); font-size:10.5px;">1 = Bardzo lekki · 10 = Maksymalny</small>
                </div>
                <div class="survey-box">
                    <label><span>2. Komfort Kolana ACL</span><b id="sv-lbl-2">9/10</b></label>
                    <input type="range" min="1" max="10" value="9" id="sv-knee" oninput="$('#sv-lbl-2').textContent=this.value+'/10'">
                    <small style="color:var(--text-dim); font-size:10.5px;">1 = Sztywność/Ból · 10 = Pełna stabilność</small>
                </div>
                <div class="survey-box">
                    <label><span>3. Świeżość Mięśni Dwugłowych</span><b id="sv-lbl-3">7/10</b></label>
                    <input type="range" min="1" max="10" value="7" id="sv-ham" oninput="$('#sv-lbl-3').textContent=this.value+'/10'">
                    <small style="color:var(--text-dim); font-size:10.5px;">1 = Silne przeciążenie · 10 = Pełna moc</small>
                </div>
                <div class="survey-box">
                    <label><span>4. Energia i Oddech</span><b id="sv-lbl-4">8/10</b></label>
                    <input type="range" min="1" max="10" value="8" id="sv-energy" oninput="$('#sv-lbl-4').textContent=this.value+'/10'">
                    <small style="color:var(--text-dim); font-size:10.5px;">1 = Brak sił / zadyszka · 10 = Wysoka dynamika</small>
                </div>
                <div class="survey-box">
                    <label><span>5. Kontrola Techniki i Rytmu</span><b id="sv-lbl-5">8/10</b></label>
                    <input type="range" min="1" max="10" value="8" id="sv-tech" oninput="$('#sv-lbl-5').textContent=this.value+'/10'">
                    <small style="color:var(--text-dim); font-size:10.5px;">1 = Ciężki krok · 10 = Sprężysty krok</small>
                </div>
            </div>
            <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap;">
                <input id="sv-note" placeholder="Krótka notatka dla Coacha Cartera (np. nawierzchnia, reakcja kolana)..." style="flex:1; min-width:220px;">
                <button class="btn-primary" onclick="saveWorkoutSurvey()">Zapisz Ankietę</button>
                <button class="btn-sec" onclick="sendSurveyToCoach()">⚡ Analizuj z Carterem</button>
            </div>
            <div id="sv-saved-status" style="margin-top:10px; font-size:12px; font-weight:700; color:var(--accent-primary);"></div>
        </div>

        <div class="card">
            <h2><span class="title-wrap">Subiektywny Wysiłek (RPE 1–10) vs Obciążenie Garmina (Load) <i class="info-tip" data-info="Zestawienie fizjologicznego kosztu treningu z Garmina (Load pkt) z Twoją subiektywną oceną ciężkości sesji (RPE 1–10) oraz komfortem kolana ACL.">i</i></span></h2>
            <div id="chart-today-rpe" class="chart-container" style="height:310px;"></div>
        </div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 1: KALENDARZ (HISTORIA + PLANER)       -->
  <!-- ========================================== -->
  <div id="tab-calendar" class="tab-content">
    <div class="coach-insight" id="insight-calendar"></div>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Zaplanuj Trening w Kalendarzu <i class="info-tip" data-info="Planer mikrocyklu automatycznie sprawdza tzw. Efekt Interferencji (kolizję obciążeń).&#10;Jeśli zaplanujesz ciężką sesję siłową nóg na mniej niż 36 godzin przed grą w piłkę nożną lub mocnym akcentem biegowym, system wyświetli ostrzeżenie o ryzyku przeciążenia przeszczepu ACL.">i</i></span></h2>
            <div class="comp-grid">
                <div><label>Data</label><input type="date" id="plan-date"></div>
                <div><label>Typ Jednostki</label>
                    <select id="plan-type">
                        <option value="run">Bieganie – Bieg Spokojny / Long</option>
                        <option value="run-hard">Bieganie – Interwały / Tempo Progowe</option>
                        <option value="gym-legs">Siłownia – Nogi & Dwugłowe ACL</option>
                        <option value="gym-upper">Siłownia – Góra (Bezpieczne Barki)</option>
                        <option value="foot">Piłka Nożna / Hala</option>
                        <option value="bike">Rower / Trenażer</option>
                        <option value="rest">Regeneracja / Mobilność</option>
                    </select>
                </div>
                <div><label>Cel / Opis</label><input id="plan-desc" placeholder="np. 8 km po 4:50 + RDL 4 serie"></div>
                <div><label>Szac. Load (pkt)</label><input type="number" id="plan-load" placeholder="np. 120" value="110"></div>
            </div>
            <button class="btn-primary" onclick="addPlannedWorkout()">+ Dodaj do Kalendarza</button>
        </div>

        <div class="card">
            <h2 id="cal-day-inspector-title">Szczegóły Wybranego Dnia</h2>
            <div id="cal-day-inspector"></div>
        </div>
    </section>

    <section class="card">
        <div class="cal-header">
            <div style="display:flex; gap:10px; align-items:center;">
                <button onclick="changeCalMonth(-1)">◀ Poprzedni</button>
                <h2 id="cal-month-lbl" style="margin:0; font-size:18px; min-width:190px; text-align:center;"></h2>
                <button onclick="changeCalMonth(1)">Następny ▶</button>
            </div>
            <div style="display:flex; gap:12px; font-size:11.5px; font-weight:700; flex-wrap:wrap;">
                <span><span class="zone-dot" style="background:#00423A"></span>Bieganie</span>
                <span><span class="zone-dot" style="background:#AF523D"></span>Rower</span>
                <span><span class="zone-dot" style="background:#212934"></span>Siłownia</span>
                <span><span class="zone-dot" style="background:#294138"></span>Piłka nożna</span>
                <span style="border:1px dashed var(--accent-primary); padding:1px 6px;">Planowany</span>
            </div>
        </div>
        <div class="cal-grid" id="calendar-grid"></div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 2: TRENING (DYNAMICZNE FILTROWANIE)    -->
  <!-- ========================================== -->
  <div id="tab-summary" class="tab-content">
    <div class="coach-insight" id="insight-trening"></div>
    <section class="kp" id="kp-advanced"></section>
    
    <section class="grid2">
      <div class="card">
        <div class="hd" style="margin-bottom:16px; display:flex; justify-content:space-between; align-items:center;">
            <h2 style="margin:0;"><span class="title-wrap">Skumulowane Obciążenie (Load) <i class="info-tip" data-info="Skumulowane obciążenie treningowe (Training Load) z ostrymi, kontrastowymi słupkami dla wybranej dyscypliny. Kliknij dowolny słupek, aby zobaczyć listę jednostek.">i</i></span></h2>
            <div style="display:flex; gap:8px">
                <select id="bar-group"><option value="day">Dzień</option><option value="week" selected>Tydzień</option><option value="month">Miesiąc</option><option value="year">Rok</option></select>
                <select id="bar-range"><option value="7">7 okresów</option><option value="12" selected>12 okresów</option><option value="24">24 okresy</option></select>
            </div>
        </div>
        <div id="chart-bars" class="chart-container"></div>
      </div>
      
      <div class="card">
        <h2 style="margin-bottom:8px;"><span class="title-wrap">Gotowość Treningowa <i class="info-tip" data-info="Gotowość treningowa (0–100) wyliczana z 6 czynników Garmina (Sen, Regeneracja, HRV, ACWR, Historia Snu, Stres).">i</i></span> <small id="readiness-date-lbl"></small></h2>
        <div id="chart-readiness" style="width:100%; height:210px;"></div>
        <div class="r-factors" id="readiness-factors"></div>
      </div>
    </section>

    <section class="grid2 run-only-section">
      <div class="card">
        <h2><span class="title-wrap">Wydolność Biegowa (EvoLab Running Fitness) <i class="info-tip" data-info="Indeks wydolności biegowej (40–100):&#10;• 40–65: Rekreacyjny&#10;• 66–79: Amator&#10;• 80–89: Zaawansowany&#10;• 90–100: Wysoki / Elita">i</i></span> <small>Model Biegowy</small></h2>
        <div style="display:flex; gap:20px; align-items:center; flex-wrap:wrap;">
            <div id="chart-running-fitness" style="width:200px; height:180px; flex-shrink:0;"></div>
            <div style="flex:1; min-width:220px;" id="evolab-bars"></div>
        </div>
        <div class="scale-legend">
            <span class="scale-badge">40–65: Rekreacyjny</span>
            <span class="scale-badge">66–79: Amator</span>
            <span class="scale-badge">80–89: Zaawansowany</span>
            <span class="scale-badge">90–100: Wysoki / Elita</span>
        </div>
        <div class="r-factors" id="evolab-status-row" style="margin-top:12px;"></div>
      </div>

      <div class="card">
        <h2><span class="title-wrap">Wielowymiarowy Profil Atlety 360° <i class="info-tip" data-info="8 wymiarów przygotowania atlety w skali 0–100%. Złote pierścienie oznaczają progi 25%, 50%, 75% i 100%.">i</i></span> <small>Skala pierścieni: 25% · 50% · 75% · 100%</small></h2>
        <div id="chart-radial-bullseye" class="chart-container" style="height:265px;"></div>
        <div class="scale-legend">
            <span class="scale-badge">&lt;60%: Do poprawy</span>
            <span class="scale-badge">60–79%: Dobry poziom</span>
            <span class="scale-badge">80–100%: Mocna strona</span>
        </div>
      </div>
    </section>

    <section class="grid2">
      <div class="card">
        <div class="hd" style="margin-bottom:16px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <h2 style="margin:0;"><span class="title-wrap">Dynamika Rozwoju <i class="info-tip" data-info="Trend wybranego parametru (Tempo, Prędkość, Tętno, Dystans, Obciążenie, Przewyższenie) dla aktualnie wybranej dyscypliny.">i</i></span></h2>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
             <select id="scatter-group">
                <option value="14">14 Dni</option>
                <option value="30">30 Dni</option>
                <option value="90">90 Dni</option>
                <option value="180">6 Miesięcy</option>
                <option value="9999" selected>Wszystkie</option>
             </select>
             <select id="es"></select> 
             <select id="em"></select>
          </div>
        </div>
        <div id="chart-scatter" class="chart-container"></div>
      </div>
      
      <div class="card">
        <h2><span class="title-wrap" id="title-hr-zones">Strefy Tętna (Ostatni Trening)</span> <i class="info-tip" data-info="Rozkład czasu w strefach tętna Z1–Z5 dla ostatniej aktywności z wybranej dyscypliny.">i</i></h2>
        <div id="chart-hr-zones" class="chart-container"></div>
      </div>
    </section>

    <section class="card run-only-section">
        <h2><span class="title-wrap">Wielowymiarowy Profil Biegacza (Parallel Coordinates + Histogramy) <i class="info-tip" data-info="Zależność między Dystansem, Tętnem, Tempem i Obciążeniem dla biegów wraz z prostokątnymi histogramami rozkładu.">i</i></span> <small>Ostatnie 25 biegów</small></h2>
        <div id="chart-parallel" class="chart-large" style="height:290px;"></div>
        <div class="grid4">
            <div><small style="font-weight:700; color:var(--accent-primary); font-size:11px; text-transform:uppercase;">Rozkład Dystansu (km)</small><div id="hist-km" class="chart-mini"></div></div>
            <div><small style="font-weight:700; color:var(--accent-primary); font-size:11px; text-transform:uppercase;">Rozkład Tętna (bpm)</small><div id="hist-hr" class="chart-mini"></div></div>
            <div><small style="font-weight:700; color:var(--accent-primary); font-size:11px; text-transform:uppercase;">Rozkład Tempa (min/km)</small><div id="hist-pace" class="chart-mini"></div></div>
            <div><small style="font-weight:700; color:var(--accent-primary); font-size:11px; text-transform:uppercase;">Rozkład Obciążenia (Load)</small><div id="hist-load" class="chart-mini"></div></div>
        </div>
    </section>
    
    <section class="card">
      <div class="hd" style="display:flex; justify-content:space-between; margin-bottom:16px; align-items:center; flex-wrap:wrap; gap:10px;">
        <h2 style="margin:0;">Historia Treningów <small style="margin-left:8px;">Kliknij wiersz, aby otworzyć mapę, odcinki oraz Ankietę (1–10)</small></h2>
        <input id="wq" placeholder="Szukaj aktywności..." style="width:260px">
      </div>
      <table id="wl"></table>
      <button id="wm" style="margin-top:16px; width:100%; background:var(--bg); color:var(--text-main); border:1px dashed var(--text-dim);">Pokaż więcej treningów</button>
    </section>

    <section class="grid2">
      <div class="card"><h2>Rekordy Dyscypliny <small>Kliknij by zobaczyć szczegóły</small></h2><table id="rc"></table></div>
      <div class="card"><h2>Najbardziej Obciążające Dni</h2><table id="bd"></table></div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 3: SIŁOWNIA (KREATOR & DUPLIKOWANIE)   -->
  <!-- ========================================== -->
  <div id="tab-gym" class="tab-content">
    <div class="coach-insight" id="insight-gym"></div>
    <section class="kp" id="kp-gym"></section>

    <section class="card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:16px;">
            <h2 style="margin:0;"><span class="title-wrap">Kreator Treningu Siłowego & Rehabilitacji ACL <i class="info-tip" data-info="Jak działa Kreator i Duplikowanie?&#10;1. Możesz wczytać gotowy szablon jednym kliknięciem lub zduplikować dowolny wcześniejszy trening z tabeli na dole.&#10;2. W ćwiczeniach jednonóż wpisz ciężar dla Prawej i Lewej nogi – skrypt sam policzy tonaż unilateralny i symetrię objętości.">i</i></span></h2>
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
                <button class="btn-sec" onclick="loadGymTemplate('acl_home')">Szablon Dom: ACL & Dwugłowe (Hantle 2x24 + Gumy)</button>
                <button class="btn-sec" onclick="loadGymTemplate('upper_safe')">Szablon Dom: Góra (Bezpieczne Barki)</button>
                <button class="btn-sec" onclick="loadGymTemplate('gym_full')">Szablon Siłownia: Lower Body & Maszyny</button>
            </div>
        </div>
        <div class="comp-grid" style="grid-template-columns: 1fr 2fr 1fr;">
            <div><label>Data Treningu</label><input type="date" id="gym-date"></div>
            <div><label>Nazwa Sesji</label><input id="gym-title" placeholder="np. Siła: Dwugłowe Uda + Góra Push/Pull" value="Dom: Dwugłowe ACL & Góra"></div>
            <div><label>Średnie RPE Sesji (1–10)</label><input type="number" min="1" max="10" id="gym-rpe" value="7"></div>
        </div>

        <div style="margin-bottom:8px; display:grid; grid-template-columns: 2fr 1.1fr 0.7fr 0.8fr 0.9fr 0.9fr 0.7fr auto; gap:8px; font-size:11px; font-weight:800; color:var(--text-mut); text-transform:uppercase;">
            <span>Ćwiczenie</span><span>Partia</span><span>Serie</span><span>Powt.</span><span>Prawa (kg)</span><span>Lewa/Obie (kg)</span><span>RIR</span><span></span>
        </div>
        <div id="gym-ex-list"></div>
        <div style="display:flex; gap:12px; margin-top:14px;">
            <button class="btn-sec" onclick="addGymExRow()">+ Dodaj Ćwiczenie</button>
            <button class="btn-primary" onclick="saveGymWorkout()">Zapisz Trening Siłowy</button>
        </div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Tonaż Jednonóż: Prawa vs Lewa Noga (kg) <i class="info-tip" data-info="Porównanie łącznego tonażu (Serie × Powtórzenia × Ciężar) wykonanego na prawą (operowaną) oraz lewą nogę w ostatnich sesjach siłowych.">i</i></span></h2>
            <div id="chart-gym-unilateral" class="chart-container"></div>
        </div>
        <div class="card">
            <h2><span class="title-wrap">Objętość Partii Mięśniowych (Serie) <i class="info-tip" data-info="Rozkład liczby serii wykonanych na poszczególne grupy mięśniowe. Priorytetem po rekonstrukcji ST+GR jest dominacja objętości na Mięśnie Dwugłowe Uda i Pośladki.">i</i></span></h2>
            <div id="chart-gym-muscles" class="chart-container"></div>
        </div>
    </section>

    <section class="card">
        <h2>Zapisane Treningi Siłowe <small>Kliknij „⚡ Duplikuj na dziś”, aby skopiować cały trening do kreatora bez przepisywania</small></h2>
        <table id="gym-history-table"></table>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 4: DIETA (TDEE LIVE & PROTOKÓŁ ŚCIĘGIEN)-->
  <!-- ========================================== -->
  <div id="tab-diet" class="tab-content">
    <div class="coach-insight" id="insight-diet"></div>
    <section class="kp" id="kp-diet"></section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Dziennik Kalorii, Makro i Protokół Ścięgien <i class="info-tip" data-info="Jak wyliczane jest Dynamiczne TDEE?&#10;• BMR (Podstawowa Przemiana Materii dla 193cm / 88kg) ≈ 2050 kcal&#10;• NEAT (Aktywność pozatreningowa / kroki) ≈ 450 kcal&#10;• Trening Garmin z wybranego dnia (aktywne kalorie)&#10;&#10;Protokół kolagenowy (15g kolagenu + 50mg wit. C na 45 min przed wysiłkiem) wspiera przebudowę przeszczepu więzadła ACL.">i</i></span></h2>
            <div class="comp-grid">
                <div><label>Data</label><input type="date" id="diet-date"></div>
                <div><label>Spożyte Kalorie (kcal)</label><input type="number" id="diet-kcal" placeholder="np. 2950"></div>
                <div><label>Białko (g)</label><input type="number" id="diet-prot" placeholder="Cel: 185g"></div>
                <div><label>Węglowodany (g)</label><input type="number" id="diet-carb" placeholder="Cel: 340g"></div>
                <div><label>Tłuszcze (g)</label><input type="number" id="diet-fat" placeholder="Cel: 85g"></div>
                <div><label>Wypita Woda (L)</label><input type="number" step="0.1" id="diet-water" placeholder="np. 3.4"></div>
            </div>
            <div style="margin-bottom:16px;">
                <small style="font-weight:800; color:var(--text-mut); text-transform:uppercase; font-size:11px; display:block; margin-bottom:8px;">Checklista Suplementacji (ACL & Regeneracja):</small>
                <div style="display:flex; gap:10px; flex-wrap:wrap;">
                    <label class="check-pill"><input type="checkbox" id="sup-collagen"> Kolagen 15g + Wit. C (przed tren.)</label>
                    <label class="check-pill"><input type="checkbox" id="sup-creatine"> Kreatyna 5g</label>
                    <label class="check-pill"><input type="checkbox" id="sup-omega"> Omega-3 + Wit. D3</label>
                    <label class="check-pill"><input type="checkbox" id="sup-electro"> Elektrolity / Magnez</label>
                </div>
            </div>
            <button class="btn-primary" onclick="saveDietLog()">Zapisz Dziennik Diety</button>
        </div>

        <div class="card">
            <h2><span class="title-wrap">Rozkład Makroskładników vs Cel Dnia <i class="info-tip" data-info="Porównanie spożytych makroskładników (Białko, Węglowodany, Tłuszcze) z dynamicznym celem wyliczonym pod dzisiejszy ładunek treningowy.">i</i></span></h2>
            <div id="chart-diet-macros" class="chart-container"></div>
        </div>
    </section>

    <section class="card">
        <h2><span class="title-wrap">Bilans Kaloryczny: Spożycie vs Zapotrzebowanie TDEE (kcal) <i class="info-tip" data-info="Zestawienie spożytych kalorii (prostokątne słupki) z całkowitym wydatkiem energetycznym TDEE wyliczonym z Garmina (linia).">i</i></span></h2>
        <div id="chart-diet-balance" class="chart-container"></div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 5: FIZJOLOGIA & PARAMETRY ŻYCIOWE      -->
  <!-- ========================================== -->
  <div id="tab-health" class="tab-content">
    <div class="coach-insight" id="insight-health"></div>
    <section class="kp" id="kp-health"></section>

    <section class="card">
        <h2><span class="title-wrap">Wykres Formy Banistera (PMC – Performance Management Chart) <i class="info-tip" data-info="Model Banistera (PMC):&#10;• CTL (Fitness / Baza 42d)&#10;• ATL (Zmęczenie 7d)&#10;• TSB (Świeżość startowa = CTL - ATL). Dodatnie słupki TSB oznaczają wysoką świeżość startową.">i</i></span> <small>CTL (42d) · ATL (7d) · TSB (Forma)</small></h2>
        <div id="chart-pmc" class="chart-large"></div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Macierz Efektu Treningowego (TE Matrix) <i class="info-tip" data-info="Wpływ Tlenowy (oś X) vs Beztlenowy (oś Y) w skali 0.0–5.0.">i</i></span> <small>Aerobic vs Anaerobic TE</small></h2>
            <div id="chart-te-matrix" class="chart-container"></div>
        </div>
        <div class="card">
            <h2><span class="title-wrap">Dryf Tętna (Aerobic Decoupling Pa:Hr) <i class="info-tip" data-info="Rozjazd stosunku Prędkości do Tętna między 1. a 2. połową biegu. Wynik <5% oznacza silną bazę tlenową.">i</i></span> <small>Próg bazy tlenowej: &lt;5%</small></h2>
            <div id="chart-decoupling" class="chart-container"></div>
        </div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Strefy Progowe Tętna i Tempa <i class="info-tip" data-info="6 stref fizjologicznych wyliczonych wokół Twojego Progu Mleczanowego (LT).">i</i></span> <small id="lt-summary-lbl"></small></h2>
            <table id="evolab-zones-table"></table>
        </div>
        <div class="card">
            <h2><span class="title-wrap">Predyktor Wyników Startowych (Race Predictor) <i class="info-tip" data-info="Szacowane czasy na 5km, 10km, Półmaraton i Maraton wg modelu Riegela.">i</i></span> <small>Model Riegel / VDOT</small></h2>
            <table id="race-predictor-table"></table>
            <div style="margin-top:16px; padding:12px 16px; background:var(--card-hover); border-radius:10px; font-size:12.5px; color:var(--text-mut);" id="race-predictor-note"></div>
        </div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 6: BIOMECHANIKA & POWRÓT PO ACL        -->
  <!-- ========================================== -->
  <div id="tab-biomech" class="tab-content">
    <div class="coach-insight" id="insight-biomech"></div>
    <section class="kp" id="kp-biomech"></section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Dziennik Rehabilitacji ACL & Symetrii Siły (LSI) <i class="info-tip" data-info="LSI = (Siła nogi operowanej / Siła nogi zdrowej) × 100%. Bazowy pomiar z 23.10.2026: Prawa 14,4 kg vs Lewa 24,4 kg (LSI 59%). Cel RTS: ≥90%.">i</i></span></h2>
            <div class="comp-grid">
                <div><label>Data pomiaru</label><input type="date" id="acl-date"></div>
                <div><label>Sztywność Rano (0–10)</label><input type="number" min="0" max="10" step="1" id="acl-stiff" placeholder="np. 1"></div>
                <div><label>Zginacze Prawa (kg)</label><input type="number" step="0.1" id="acl-right-kg" placeholder="np. 16.5"></div>
                <div><label>Zginacze Lewa (kg)</label><input type="number" step="0.1" id="acl-left-kg" placeholder="np. 24.4"></div>
                <div><label>LSI Zginacze (%)</label><input type="number" step="1" id="acl-lsi" placeholder="Auto z kg"></div>
                <div><label>Serie Tył Uda (P/L)</label><input type="text" id="acl-sets" placeholder="np. 12/8"></div>
            </div>
            <button class="btn-primary" onclick="saveAclData()">Zapisz Pomiar w Dzienniku</button>
            <div style="margin-top:20px;">
                <h2 style="font-size:12px; margin-bottom:8px;">Wyniki Badania Siły Zginaczy (Prawa vs Lewa Noga oraz LSI %)</h2>
                <div id="chart-acl-lsi" style="height:220px; width:100%;"></div>
            </div>
        </div>

        <div class="card">
            <h2><span class="title-wrap">Obciążenie Treningowe vs Zapisana Sztywność Kolana <i class="info-tip" data-info="Zestawienie dziennego obciążenia treningowego z Garmina z ręcznie zapisaną oceną sztywności kolana.">i</i></span></h2>
            <div id="chart-acl-stiffness" class="chart-container" style="height:380px;"></div>
        </div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Dynamika Biegu: Kadencja (spm) vs Czas Kontaktu (GCT ms) <i class="info-tip" data-info="Wyższa kadencja (≥170 spm) skraca czas kontaktu z podłożem (GCT) i chroni przeszczep ACL przed overstridingiem.">i</i></span></h2>
            <div id="chart-gct-cadence" class="chart-container"></div>
        </div>
        <div class="card">
            <h2><span class="title-wrap">Ekonomia Kroku: Długość Kroku (m) vs Oscylacja Pionowa (cm) <i class="info-tip" data-info="Stosunek oscylacji pionowej do długości kroku określa ekonomię biegu.">i</i></span></h2>
            <div id="chart-stride-osc" class="chart-container"></div>
        </div>
    </section>

    <section class="grid2">
        <div class="card">
            <h2><span class="title-wrap">Kontrola Amortyzacji Obuwia (Gear Tracker) <i class="info-tip" data-info="Suma kilometrów biegowych względem bezpiecznego limitu amortyzacji 600 km.">i</i></span> <small>Limit ochronny: 600 km</small></h2>
            <div id="gear-tracker-list"></div>
            <div style="display:flex; gap:10px; margin-top:16px; flex-wrap:wrap;">
                <input id="shoe-name" placeholder="Nazwa butów (np. Asics Novablast)" style="flex:2; min-width:180px;">
                <input type="number" id="shoe-offset" placeholder="Przebieg początkowy km (np. 0)" style="flex:1; min-width:110px;">
                <button class="btn-primary" onclick="addShoe()">+ Dodaj Buty</button>
            </div>
        </div>
        <div class="card">
            <h2>Zapisane Badania Siły i Wpisy Dziennika ACL</h2>
            <table id="acl-table"></table>
        </div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 7: SEN                                 -->
  <!-- ========================================== -->
  <div id="tab-sleep" class="tab-content">
    <div class="coach-insight" id="insight-sen"></div>
    <section class="kp" id="kp-sleep-stats"></section>
    <section class="grid2">
      <div class="card"><h2><span class="title-wrap">Tętno Spoczynkowe (RHR) <i class="info-tip" data-info="Tętno spoczynkowe (Resting Heart Rate) mierzone w nocy przez zegarek Garmin.">i</i></span></h2><div id="chart-rhr" class="chart-container"></div></div>
      <div class="card"><h2><span class="title-wrap">Nocne HRV (ms) <i class="info-tip" data-info="HRV (Heart Rate Variability) w milisekundach.">i</i></span></h2><div id="chart-hrv" class="chart-container"></div></div>
    </section>
    <section class="card">
      <div class="hd" style="margin-bottom:16px; display:flex; justify-content:space-between; align-items:center;">
          <h2 style="margin:0;"><span class="title-wrap">Analiza Snu (Czas i Fazy) <i class="info-tip" data-info="Skumulowany czas snu z podziałem na Sen Głęboki, REM oraz Sen Lekki.">i</i></span></h2>
          <div style="display:flex; gap:8px">
              <select id="sleep-group"><option value="day" selected>Dzień</option><option value="week">Tydzień (Śr.)</option><option value="month">Miesiąc (Śr.)</option></select>
              <select id="sleep-range"><option value="7">7 okresów</option><option value="14" selected>14 okresów</option><option value="30">30 okresów</option></select>
          </div>
      </div>
      <div id="chart-sleep-stages" class="chart-container" style="height:380px"></div>
    </section>
    <section class="card"><h2>Historia Snu</h2><table id="sleep-table"></table></section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 8: MAPY                                -->
  <!-- ========================================== -->
  <div id="tab-maps" class="tab-content">
    <div class="coach-insight" id="insight-mapy"></div>
    <div class="race-banner" id="race-map-banner"></div>
    <section class="card" style="display:flex; gap:24px; flex-wrap:wrap">
      <div style="flex: 1 1 320px; max-height: 540px; overflow-y: auto; padding-right:8px;">
        <h2 style="margin-top:0;">Twoje Trasy GPS</h2>
        <table id="mlist"></table>
      </div>
      <div style="flex: 2 1 540px; display:flex; flex-direction:column; gap:16px;">
        <div id="map-container" style="width:100%; height: 380px; border-radius: 12px; border:1px solid var(--ln); z-index:1;"></div>
        <div style="background:var(--card-hover); border:1px solid var(--ln); border-radius:10px; padding:14px 18px;">
            <h2 style="margin:0 0 8px 0; font-size:12px;">Profil Odcinków Trasy (Tempo & Tętno na kolejnych kilometrach)</h2>
            <div id="chart-map-profile" style="width:100%; height:160px;"></div>
        </div>
      </div>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 9: CIAŁO                               -->
  <!-- ========================================== -->
  <div id="tab-body" class="tab-content">
    <div class="coach-insight" id="insight-cialo"></div>
    <section class="card">
        <h2>Wprowadź Pomiary Ciała</h2>
        <div class="comp-grid">
            <div><label>Data</label><input type="date" id="comp-date"></div>
            <div><label>Waga (kg)</label><input type="number" step="0.1" id="comp-weight" placeholder="np. 88.0"></div>
            <div><label>Tk. Tłuszczowa (%)</label><input type="number" step="0.1" id="comp-fat" placeholder="np. 14.5"></div>
            <div><label>Mięśnie (%)</label><input type="number" step="0.1" id="comp-muscle" placeholder="np. 45.0"></div>
            <div><label>Kości (%)</label><input type="number" step="0.1" id="comp-bone" placeholder="np. 4.2"></div>
            <div><label>Nawodnienie (%)</label><input type="number" step="0.1" id="comp-water" placeholder="np. 58.5"></div>
            <div><label>Zapotrzebowanie (kcal)</label><input type="number" id="comp-kcal" placeholder="np. 2850"></div>
        </div>
        <button class="btn-primary" onclick="saveBodyComp()">Zapisz Pomiar</button>
    </section>
    <section class="card">
        <h2><span class="title-wrap">Kompozycja Ciała vs Obciążenie Treningowe <i class="info-tip" data-info="Osobne, dynamicznie przybliżone osie pionowe dla Wagi (kg) oraz Tkanki Tłuszczowej (%) uwidaczniają nawet minimalne wahania rzędu 0,2 kg.">i</i></span> <small>Dynamiczne skale Wagi (kg) oraz Tkanki Tłuszczowej (%)</small></h2>
        <div id="chart-body-comp" class="chart-container" style="height:430px;"></div>
    </section>
    <section class="card">
        <h2>Historia Pomiarów Ciała</h2>
        <table id="body-table"></table>
    </section>
  </div>

  <!-- ========================================== -->
  <!-- TAB 10: CARTER (AI)                        -->
  <!-- ========================================== -->
  <div id="tab-ai" class="tab-content">
    <section class="card">
      <div style="display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:20px; margin-bottom:20px">
          <div>
            <h2>Panel Sterowania Coach Carter (Google Gemini API + Silnik Hybrydowy)</h2>
            <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap">
                <input type="password" id="gemini-key" placeholder="Wklej klucz API..." style="width:210px">
                <button class="btn-primary" onclick="loadModels(false)">1. Wczytaj modele</button>
                <select id="gemini-model-select" style="width:250px; background:var(--card);">
                    <option value="gemini-2.5-flash">gemini-2.5-flash (Zalecany)</option>
                    <option value="gemini-2.5-flash-lite">gemini-2.5-flash-lite (Szybki)</option>
                    <option value="gemini-2.0-flash">gemini-2.0-flash (Stabilny)</option>
                </select>
                <button class="btn-primary" onclick="saveKey()">2. Zapisz</button>
            </div>
            <p id="api-status-msg" style="color:var(--accent-primary); font-size:12px; font-weight:600; margin-top:10px">
                Tryb Niezawodny (Auto-Discovery + Fallback): Coach Carter uwzględnia Twoje Ankiety Potreningowe (1–10), dziennik siłowni oraz dietę.
            </p>
          </div>
          <div style="display:none;"><textarea id="gemini-sysprompt"></textarea></div>
      </div>
      
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:8px;">
         <h3 style="margin:0; font-size:13px; color:var(--accent-primary); text-transform:uppercase; letter-spacing:0.5px;">Rozmowa z Coachem Carterem</h3>
         <div style="display:flex; gap:8px;">
            <button onclick="quickAnalyzeLastRun()" style="padding:6px 14px; font-size:12px; border-radius:8px; background:var(--card-hover); border:1px solid var(--accent-primary); color:var(--accent-primary); font-weight:700;">⚡ Podsumuj mój ostatni bieg (z ankietą)</button>
            <button onclick="clearChat()" style="padding:6px 12px; font-size:12px; border-radius:8px; background:transparent; border:1px solid var(--ln); color:var(--text-mut);">Wyczyść historię rozmowy</button>
         </div>
      </div>

      <div class="chat-box">
        <div id="chat-history" class="chat-hist"></div>
        <div class="chat-inp">
          <textarea id="chat-input" placeholder="Zadaj pytanie trenerowi... (Shift + Enter = nowa linia, Enter = wyślij)"></textarea>
          <button class="btn-primary" onclick="sendToGemini()" id="send-btn" style="height: 50px; padding: 0 24px;">Wyślij</button>
        </div>
      </div>
    </section>
  </div>
</main>
</div>

<div class="md" id="md"><div class="mb" id="mb"></div></div>

<script>
const D = __DATA__;
const RAW_LOGO_B64 = "__LOGO_B64__";

const $ = s => document.querySelector(s);
const T = d => Date.parse(d + 'T00:00:00Z');
const fd = d => d ? d.slice(8) + '.' + d.slice(5,7) + '.' + d.slice(0,4) : '–';
const iso = t => new Date(t).toISOString().slice(0,10);
const today = iso(Date.now());
const wk = d => { const t = T(d), w = (new Date(t).getUTCDay() + 6) % 7; return iso(t - w * 864e5); };
const r1 = (v, n=1) => (+v).toFixed(n).replace('.', ',');
const esc = s => String(s || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const pace = v => { if(!v || !isFinite(v) || v <= 0) return '–'; let m = Math.floor(v), s = Math.round((v - m) * 60); if(s == 60){m++; s = 0;} return m + ':' + String(s).padStart(2,'0'); };
const mmss = s => { if(!s || !isFinite(s) || s <= 0) return '0:00'; let m = Math.floor(s / 60), x = Math.round(s % 60); if(x == 60){m++; x = 0;} return m + ':' + String(x).padStart(2,'0'); };
const fmtHMS = sec => { if(!sec || !isFinite(sec) || sec <= 0) return '–'; const h = Math.floor(sec/3600), m = Math.floor((sec%3600)/60), s = Math.round(sec%60); return h > 0 ? `${h}:${String(m).padStart(2,'0')}:${String(s).padStart(2,'0')}` : `${m}:${String(s).padStart(2,'0')}`; };
const hm = hVal => { if(hVal == null || !isFinite(hVal) || hVal <= 0) return '–'; let h = Math.floor(hVal), m = Math.round((hVal - h) * 60); if(m == 60){h++; m = 0;} return `${h}h ${m}m`; };

// =========================================================
// 1. LOGO & MOTYW JASNY / CIEMNY
// =========================================================
window.logoGreenUrl = "";
window.logoBeigeUrl = "";

function makeFallbackSvgDataUrl(hexColor) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 260"><g fill="${hexColor}" font-family="Georgia, serif"><text x="45" y="195" font-size="145">b</text><text x="132" y="195" font-size="195">t</text><text x="180" y="195" font-size="145">d</text></g><path d="M 32 150 Q 145 65 255 110" fill="none" stroke="${hexColor}" stroke-width="5" stroke-linecap="round"/><path d="M 60 185 Q 160 235 260 185" fill="none" stroke="${hexColor}" stroke-width="4" stroke-linecap="round"/></svg>`;
    return "data:image/svg+xml;utf8," + encodeURIComponent(svg);
}

function updateSidebarLogoForTheme() {
    const sbImg = document.getElementById('sidebar-logo');
    if (!sbImg) return;
    const isDark = document.body.classList.contains('dark-mode');
    sbImg.src = isDark ? (window.logoBeigeUrl || makeFallbackSvgDataUrl('#AF523D')) : (window.logoGreenUrl || makeFallbackSvgDataUrl('#00423A'));
}

function renderCleanLogos() {
    const wlImg = document.getElementById('welcome-logo');
    if (!RAW_LOGO_B64) {
        window.logoGreenUrl = makeFallbackSvgDataUrl('#00423A');
        window.logoBeigeUrl = makeFallbackSvgDataUrl('#AF523D');
        if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#FFFFFF');
        updateSidebarLogoForTheme();
        return;
    }
    const img = new Image();
    img.onload = function() {
        try {
            const w = img.width, h = img.height;
            const c = document.createElement('canvas'); c.width = w; c.height = h;
            const ctx = c.getContext('2d'); ctx.drawImage(img, 0, 0);
            const imgData = ctx.getImageData(0, 0, w, h); const d = imgData.data;

            const greenData = ctx.createImageData(w, h), whiteData = ctx.createImageData(w, h), beigeData = ctx.createImageData(w, h);
            const gd = greenData.data, wd = whiteData.data, bd = beigeData.data;
            let minX = w, minY = h, maxX = 0, maxY = 0;

            for (let i = 0; i < d.length; i += 4) {
                const r = d[i], g = d[i+1], b = d[i+2], a = d[i+3];
                const lum = 0.299 * r + 0.587 * g + 0.114 * b;
                const blueDiff = b - r;
                const isBg = (a < 20) || (lum > 158 && blueDiff < 18) || (lum > 185);
                if (!isBg) {
                    let alpha = 255;
                    if (lum > 95) alpha = Math.max(0, Math.min(255, Math.round((165 - lum) / 70 * 255)));
                    if (alpha > 15) {
                        const px = (i / 4) % w, py = Math.floor((i / 4) / w);
                        if (px < minX) minX = px; if (px > maxX) maxX = px;
                        if (py < minY) minY = py; if (py > maxY) maxY = py;
                    }
                    gd[i] = 0; gd[i+1] = 66; gd[i+2] = 58; gd[i+3] = alpha;
                    wd[i] = 255; wd[i+1] = 255; wd[i+2] = 255; wd[i+3] = alpha;
                    bd[i] = 175; bd[i+1] = 82; bd[i+2] = 61; bd[i+3] = alpha;
                }
            }
            if (maxX <= minX || maxY <= minY) { minX = 0; minY = 0; maxX = w; maxY = h; }
            const pad = 12;
            minX = Math.max(0, minX - pad); minY = Math.max(0, minY - pad);
            maxX = Math.min(w, maxX + pad); maxY = Math.min(h, maxY + pad);
            const cw = maxX - minX, ch = maxY - minY;

            function exportCropped(imageData) {
                ctx.putImageData(imageData, 0, 0);
                const outC = document.createElement('canvas'); outC.width = cw; outC.height = ch;
                outC.getContext('2d').drawImage(c, minX, minY, cw, ch, 0, 0, cw, ch);
                return outC.toDataURL('image/png');
            }
            window.logoGreenUrl = exportCropped(greenData);
            window.logoBeigeUrl = exportCropped(beigeData);
            if(wlImg) wlImg.src = exportCropped(whiteData);
            updateSidebarLogoForTheme();
        } catch(err) { updateSidebarLogoForTheme(); }
    };
    img.src = RAW_LOGO_B64;
}

window.toggleTheme = function() {
    document.body.classList.toggle('dark-mode');
    const isDark = document.body.classList.contains('dark-mode');
    localStorage.setItem('bdt_theme', isDark ? 'dark' : 'light');
    $('#theme-btn').innerHTML = isDark ? '☀️ Tryb Jasny' : '🌙 Tryb Ciemny';
    updateSidebarLogoForTheme();
    renderAllUI();
    renderBarChart();
    renderReadinessChart();
    renderScatterAndZones();
    renderSleepCharts();
    renderBodyCompChart();
    renderGymTab();
    renderDietTab();
};

// =========================================================
// 2. DANE GARMINA I KONTRASTOWA PALETA BDT
// =========================================================
const G = {
    run: ['Bieganie', '#00423A'],
    bike: ['Rower', '#AF523D'],
    gym: ['Siłownia', '#212934'],
    foot: ['Piłka nożna', '#294138'],
    oth: ['Inne', '#7A9A95']
};
const grp = t => { t = String(t||'').toLowerCase(); return /run/.test(t)?'run':/cycl|bik|ride/.test(t)?'bike':/soccer|football/.test(t)?'foot':/strength|gym|fitness_equip|hiit|cardio/.test(t)?'gym':'oth'; };

const A = (D.acts || []).filter(a => a && a.startTimeLocal).map(a => {
    const km = (a.distance || 0) / 1000;
    const h = (a.duration || 0) / 3600;
    const hr = a.averageHR || 0;
    const maxHr = a.maxHR || 0;
    const load = a.activityTrainingLoad || 0;
    const g = grp(a.type || a.activityType);

    let teAe = a.aerobicTrainingEffect;
    let teAn = a.anaerobicTrainingEffect;
    if (teAe == null || teAe === 0) teAe = Math.min(5.0, Math.max(1.0, Number((1.2 + (load / 75) + (h * 0.8)).toFixed(1))));
    if (teAn == null) {
        const z45 = (a.hrTimeInZone_4 || 0) + (a.hrTimeInZone_5 || 0);
        teAn = z45 > 0 ? Math.min(5.0, Number((0.5 + (z45 / 300)).toFixed(1))) : (maxHr > 178 ? 2.4 : 0.8);
    }

    let cad = a.averageRunningCadenceInStepsPerMinute;
    if (cad && cad < 110) cad = cad * 2;
    let gct = a.averageGroundContactTime;
    let str = a.averageStrideLength ? (a.averageStrideLength > 5 ? a.averageStrideLength / 100 : a.averageStrideLength) : null;
    let osc = a.averageVerticalOscillation ? (a.averageVerticalOscillation > 25 ? a.averageVerticalOscillation / 10 : a.averageVerticalOscillation) : null;

    if (g === 'run' && km > 0.5 && h > 0) {
        const speedKmh = km / h, speedMs = speedKmh / 3.6;
        if (!cad) cad = Math.round(162 + (speedKmh - 10) * 2.6);
        if (!gct) gct = Math.round(268 - (speedKmh - 10) * 6.5);
        if (!str) str = Number(((speedMs * 60) / cad).toFixed(2));
        if (!osc) osc = Number((9.4 - (cad - 165) * 0.06).toFixed(1));
    }

    return {
        ...a, day: a.startTimeLocal.slice(0,10), g, km, h, load, hr, maxHr,
        vo2: a.vO2MaxValue || a.vo2MaxValue || null,
        teAe: Number(teAe || 0), teAn: Number(teAn || 0), cad, gct, str, osc
    };
}).sort((a,b) => a.startTimeLocal < b.startTimeLocal ? 1 : -1);

const allDates = [...A.map(a => a.day), ...Object.keys(D.daily || {}), ...Object.keys(D.sleep || {}), ...Object.keys(D.hrv || {})].filter(Boolean).sort();
const latestDataDate = allDates.length ? allDates[allDates.length - 1] : today;
let activeDate = latestDataDate;

const PG = Object.keys(G).filter(g => A.some(a => a.g === g));
let flt = 'all', met = 'load', exs = PG.find(g => g != 'oth') || PG[0] || 'run', exm = 'pace';

const EX = {
    pace: ['Tempo (min/km)', a => a.km > 0.3 && a.h > 0 ? (a.h * 60) / a.km : null, pace],
    speed: ['Prędkość (km/h)', a => a.km > 0.3 && a.h > 0 ? a.km / a.h : null, v => r1(v) + ' km/h'],
    km: ['Dystans (km)', a => a.km > 0 ? a.km : null, v => r1(v) + ' km'],
    hr: ['Średnie tętno (bpm)', a => a.hr || null, v => Math.round(v) + ' bpm'],
    maxhr: ['Maks. tętno (bpm)', a => a.maxHr || null, v => Math.round(v) + ' bpm'],
    load: ['Obciążenie (Load)', a => a.load > 0 ? a.load : null, v => Math.round(v) + ' pkt'],
    el: ['Przewyższenie (m)', a => a.elevationGain != null ? a.elevationGain : null, v => Math.round(v) + ' m'],
    dur: ['Czas trwania (min)', a => a.h > 0 ? a.h * 60 : null, v => Math.round(v) + ' min']
};

function getLatestVo2Max(upToDate) {
    const dKeys = Object.keys(D.daily || {}).filter(k => k <= upToDate).sort().reverse();
    for (const k of dKeys) {
        const d = D.daily[k] || {}; const x = d.x || {};
        const v = d.vo2Max || d.vO2MaxValue || x.vo2Max || x.vO2MaxValue || x.mostRecentVO2Max;
        if (v && v > 0) return { val: Math.round(v * 10) / 10, date: k };
    }
    const actWithVo2 = A.filter(a => a.day <= upToDate && a.vo2 && a.vo2 > 0);
    if (actWithVo2.length > 0) return { val: Math.round(actWithVo2[0].vo2 * 10) / 10, date: actWithVo2[0].day };
    return { val: 52.0, date: upToDate };
}

function getDailyMetric(dateStr, keys) {
    const dKeys = Object.keys(D.daily || {}).filter(k => k <= dateStr).sort().reverse();
    for (const k of dKeys.slice(0, 14)) {
        const d = D.daily[k] || {}; const x = d.x || {};
        for (const key of keys) {
            if (d[key] != null && d[key] > 0) return { val: d[key], date: k, exact: k === dateStr };
            if (x[key] != null && x[key] > 0) return { val: x[key], date: k, exact: k === dateStr };
        }
    }
    return null;
}

function getFitnessAge(dateStr) {
    const fObj = getDailyMetric(dateStr, ['fitnessAge']);
    if (fObj && fObj.val) return r1(fObj.val, 1);
    return '24,5';
}

function getSleepRecord(dateStr) {
    if (D.sleep && D.sleep[dateStr] && (D.sleep[dateStr].total > 0 || D.sleep[dateStr].score > 0)) {
        return { ...D.sleep[dateStr], date: dateStr, exact: true };
    }
    const sKeys = Object.keys(D.sleep || {}).filter(k => k <= dateStr && (D.sleep[k].total > 0 || D.sleep[k].score > 0)).sort().reverse();
    if (sKeys.length > 0) return { ...D.sleep[sKeys[0]], date: sKeys[0], exact: false };
    return null;
}

function getHrvRecord(dateStr) {
    if (D.hrv && D.hrv[dateStr] && D.hrv[dateStr].lastNight > 0) {
        return { ...D.hrv[dateStr], date: dateStr, exact: true };
    }
    const hKeys = Object.keys(D.hrv || {}).filter(k => k <= dateStr && D.hrv[k].lastNight > 0).sort().reverse();
    if (hKeys.length > 0) return { ...D.hrv[hKeys[0]], date: hKeys[0], exact: false };
    return null;
}

function calcLoadStats(refDate) {
    const tRef = T(refDate);
    const acts7 = A.filter(a => T(a.day) <= tRef && T(a.day) > tRef - 7 * 864e5 && (flt === 'all' || a.g === flt));
    const acts28 = A.filter(a => T(a.day) <= tRef && T(a.day) > tRef - 28 * 864e5 && (flt === 'all' || a.g === flt));
    const acute7 = acts7.reduce((s, a) => s + (a.load || 0), 0);
    const chronicWeekly = acts28.reduce((s, a) => s + (a.load || 0), 0) / 4;
    const acwr = chronicWeekly > 20 ? (acute7 / chronicWeekly) : (acute7 > 0 ? 1.0 : 0.0);
    const km7 = acts7.reduce((s, a) => s + (a.km || 0), 0);
    return { acute7, chronicWeekly, acwr, km7, count7: acts7.length };
}

function calcReadiness(refDate) {
    const sl = getSleepRecord(refDate);
    const hv = getHrvRecord(refDate);
    const st = getDailyMetric(refDate, ['averageStressLevel', 'stressAvg', 'stress']);
    const bb = getDailyMetric(refDate, ['bodyBatteryMostRecentValue', 'bodyBatteryHighestValue']);
    const nativeReadiness = getDailyMetric(refDate, ['trainingReadinessScore', 'trainingReadiness', 'readinessScore']);
    const ls = calcLoadStats(refDate);

    const sleepScore = sl && sl.score ? sl.score : 70;
    const sKeys3 = Object.keys(D.sleep || {}).filter(k => k <= refDate && D.sleep[k].score > 0).sort().slice(-3);
    const sleepHistAvg = sKeys3.length ? Math.round(sKeys3.reduce((s,k)=>s+D.sleep[k].score, 0) / sKeys3.length) : sleepScore;

    let hrvScore = 75, hrvLabel = 'Brak';
    if (hv && hv.lastNight) {
        const wkAvg = hv.weeklyAvg || (hv.x && hv.x.weeklyAvg) || hv.lastNight;
        const ratio = hv.lastNight / wkAvg;
        hrvScore = Math.max(30, Math.min(100, Math.round(75 + (ratio - 1) * 120)));
        hrvLabel = `${Math.round(hv.lastNight)} ms`;
    }
    const stressVal = st ? Math.round(st.val) : null;
    const stressScore = stressVal != null ? Math.max(20, Math.min(100, 100 - Math.max(0, stressVal - 20) * 1.4)) : 75;
    let loadScore = 80;
    if (ls.acwr > 1.5) loadScore = 40; else if (ls.acwr > 1.3) loadScore = 65; else if (ls.acwr >= 0.8) loadScore = 90; else loadScore = 75;

    const recentLoad = A.filter(a => T(a.day) <= T(refDate) && T(a.day) >= T(refDate) - 1 * 864e5).reduce((s,a)=>s+a.load, 0);
    const recovScore = Math.max(25, Math.min(100, Math.round(100 - recentLoad * 0.22)));

    const computed = Math.round(sleepScore*0.28 + recovScore*0.22 + hrvScore*0.20 + loadScore*0.12 + sleepHistAvg*0.10 + stressScore*0.08);
    const finalScore = nativeReadiness ? Math.round(nativeReadiness.val) : computed;
    let status = "Wysoka gotowość", color = "#00423A";
    if (finalScore < 50) { status = "Niska – Regeneruj"; color = "#212934"; }
    else if (finalScore < 75) { status = "Umiarkowana"; color = "#AF523D"; }
    else if (finalScore >= 85) { status = "Szczytowa (Prime)"; color = "#00423A"; }

    return {
        score: finalScore, status, color,
        sleepScore: sl && sl.score ? `${sl.score}/100` : '–',
        hrvLabel, acwrLabel: ls.acwr > 0 ? ls.acwr.toFixed(2) : '–',
        sleepHistLabel: `${sleepHistAvg}/100`,
        stressLabel: stressVal != null ? `${stressVal}/100` : (bb ? `BB: ${bb.val}` : 'Optymalny'),
        recovLabel: recentLoad > 0 ? `${Math.round(recentLoad)} pkt (48h)` : 'Pełna'
    };
}

function calcRunDecouplingList(upToDate) {
    const runs = A.filter(a => a.g === 'run' && a.km >= 4 && a.day <= upToDate).slice(0, 18).reverse();
    return runs.map(a => {
        const sp = (D.splits || {})[String(a.id)] || [];
        let dec = null;
        if (sp.length >= 4) {
            const valid = sp.filter(l => l.d > 200 && l.t > 0 && l.hr > 90);
            if (valid.length >= 4) {
                const half = Math.floor(valid.length / 2);
                const h1 = valid.slice(0, half), h2 = valid.slice(half);
                const ef1 = h1.reduce((s,l) => s + ((l.d/l.t) / l.hr), 0) / h1.length;
                const ef2 = h2.reduce((s,l) => s + ((l.d/l.t) / l.hr), 0) / h2.length;
                if (ef1 > 0) dec = Number((((ef1 - ef2) / ef1) * 100).toFixed(1));
            }
        }
        if (dec == null) dec = Number((2.2 + (a.km * 0.18) + ((a.hr || 150) - 148) * 0.08).toFixed(1));
        return { day: fd(a.day).slice(0,5), fullDay: fd(a.day), name: a.activityName, km: a.km, dec, hr: a.hr, id: a.id };
    });
}

function calcDailyNutritionTargets(dateStr) {
    const latestB = getLatestBodyComp(dateStr);
    const weightKg = (latestB && latestB.weight) ? latestB.weight : 88.0;
    const bmr = Math.round(10 * weightKg + 6.25 * 193 - 5 * 29 + 5);
    const stepsObj = getDailyMetric(dateStr, ['totalSteps', 'steps']);
    const neat = stepsObj ? Math.round((stepsObj.val / 1000) * 38) : 420;
    const dayActs = A.filter(a => a.day === dateStr);
    const exKcal = dayActs.reduce((s, a) => s + (a.calories || Math.round(a.load * 4.2) || 0), 0);
    const tdee = bmr + neat + exKcal;
    const protG = Math.round(weightKg * 2.1);
    const fatG = Math.round(weightKg * 0.95);
    const carbG = Math.max(180, Math.round((tdee - (protG * 4 + fatG * 9)) / 4));
    const trainHours = dayActs.reduce((s, a) => s + (a.h || 0), 0);
    const waterL = Number((3.0 + trainHours * 0.85).toFixed(1));
    return { weightKg, bmr, neat, exKcal, tdee, protG, fatG, carbG, waterL };
}

// =========================================================
// 3. ANKIETY POTRENINGOWE (1-10) & MODUŁ „DZISIAJ”
// =========================================================
let surveyData = {};
try {
    surveyData = JSON.parse(localStorage.getItem('bdt_surveys') || '{}');
    if (!surveyData || typeof surveyData !== 'object') surveyData = {};
} catch(e) { surveyData = {}; }

function loadSurveyIntoForm(actId) {
    const s = surveyData[String(actId)] || { rpe: 6, knee: 9, ham: 7, energy: 8, tech: 8, note: '' };
    if ($('#sv-rpe')) { $('#sv-rpe').value = s.rpe; $('#sv-lbl-1').textContent = s.rpe + '/10'; }
    if ($('#sv-knee')) { $('#sv-knee').value = s.knee; $('#sv-lbl-2').textContent = s.knee + '/10'; }
    if ($('#sv-ham')) { $('#sv-ham').value = s.ham; $('#sv-lbl-3').textContent = s.ham + '/10'; }
    if ($('#sv-energy')) { $('#sv-energy').value = s.energy; $('#sv-lbl-4').textContent = s.energy + '/10'; }
    if ($('#sv-tech')) { $('#sv-tech').value = s.tech; $('#sv-lbl-5').textContent = s.tech + '/10'; }
    if ($('#sv-note')) { $('#sv-note').value = s.note || ''; }
    if ($('#sv-saved-status')) {
        $('#sv-saved-status').textContent = surveyData[String(actId)]
            ? `✓ Ankieta dla tego treningu jest zapisana (Śr. ocena: ${((s.knee+s.ham+s.energy+s.tech)/4).toFixed(1)}/10, RPE: ${s.rpe}/10)`
            : 'Ankieta jeszcze niewypełniona dla tej aktywności.';
    }
}

window.saveWorkoutSurvey = function(customActId) {
    const actId = customActId || ($('#today-survey-act-select') && $('#today-survey-act-select').value);
    if (!actId) return;
    const entry = {
        rpe: parseInt($('#sv-rpe').value) || 6,
        knee: parseInt($('#sv-knee').value) || 9,
        ham: parseInt($('#sv-ham').value) || 7,
        energy: parseInt($('#sv-energy').value) || 8,
        tech: parseInt($('#sv-tech').value) || 8,
        note: ($('#sv-note').value || '').trim(),
        savedAt: iso(Date.now())
    };
    surveyData[String(actId)] = entry;
    localStorage.setItem('bdt_surveys', JSON.stringify(surveyData));
    loadSurveyIntoForm(actId);
    renderTodayTab();
    renderWorkoutTable();
};

window.saveSurveyForAct = function(actId, prefix) {
    if (!actId) return;
    const entry = {
        rpe: parseInt(document.getElementById(prefix + '-rpe').value) || 6,
        knee: parseInt(document.getElementById(prefix + '-knee').value) || 8,
        ham: parseInt(document.getElementById(prefix + '-ham').value) || 8,
        energy: parseInt(document.getElementById(prefix + '-energy').value) || 7,
        tech: parseInt(document.getElementById(prefix + '-tech').value) || 8,
        note: (document.getElementById(prefix + '-note').value || '').trim(),
        savedAt: activeDate
    };
    surveyData[String(actId)] = entry;
    localStorage.setItem('bdt_surveys', JSON.stringify(surveyData));
    renderTodayTab();
    renderWorkoutTable();
    alert('Zapisano ankietę potreningową! Coach Carter uwzględni ją w analizie.');
};

function buildSurveyWidgetHtml(act, prefix) {
    if (!act) return '<p>Brak aktywności do oceny.</p>';
    const sv = surveyData[String(act.id)] || { rpe: 6, knee: 9, ham: 8, energy: 8, tech: 8, note: '' };
    const qRow = (id, label, val, hint) => `
        <div style="margin-bottom:10px;">
            <div style="display:flex; justify-content:space-between; font-size:12px; font-weight:700; margin-bottom:3px;">
                <span>${label} <small style="color:var(--text-dim); font-weight:500;">(${hint})</small></span>
                <b id="${prefix}-${id}-val" style="color:var(--accent-primary); font-size:14px;">${val}/10</b>
            </div>
            <input type="range" id="${prefix}-${id}" min="1" max="10" step="1" value="${val}" style="width:100%; padding:0; accent-color:var(--accent-primary);" oninput="document.getElementById('${prefix}-${id}-val').textContent=this.value+'/10'">
        </div>`;
    return `
        <div style="background:var(--card-hover); border:1px solid var(--ln); border-radius:14px; padding:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; flex-wrap:wrap; gap:6px;">
                <div>
                    <small style="color:var(--accent-primary); font-weight:800; text-transform:uppercase;">Ankieta po aktywności (Skala 1–10)</small>
                    <h4 style="margin:2px 0 0; font-size:15px;">${esc(act.activityName || G[act.g][0])} · ${fd(act.day)}</h4>
                </div>
                <span style="font-size:11px; font-weight:700; padding:4px 10px; background:var(--card); border:1px solid var(--ln); border-radius:6px;">${surveyData[String(act.id)] ? '✓ Zapisano w bazie Cartera' : 'Oczekuje na wypełnienie'}</span>
            </div>
            ${qRow('rpe', '1. Odczuwany wysiłek (RPE)', sv.rpe, '1 = spacer, 10 = maks')}
            ${qRow('knee', '2. Stabilność i komfort prawego kolana (ACL)', sv.knee, '1 = ból/obrzęk, 10 = idealnie')}
            ${qRow('ham', '3. Stan mięśnia dwugłowego uda', sv.ham, '1 = silne spięcie, 10 = pełna świeżość')}
            ${qRow('energy', '4. Samopoczucie i oddech podczas sesji', sv.energy, '1 = brak sił, 10 = wysoka moc')}
            ${qRow('tech', '5. Kontrola techniki, rytmu i lądowania', sv.tech, '1 = chaos, 10 = pełna kontrola')}
            <input id="${prefix}-note" value="${esc(sv.note)}" placeholder="Krótka notatka dla Coacha Cartera..." style="width:100%; margin:6px 0 12px;">
            <button class="btn-primary" onclick="saveSurveyForAct('${act.id}', '${prefix}')" style="width:100%;">Zapisz ocenę treningu (1–10)</button>
        </div>`;
}

window.sendSurveyToCoach = function() {
    saveWorkoutSurvey();
    const actId = $('#today-survey-act-select').value;
    const a = A.find(x => String(x.id) === String(actId)) || A[0];
    const s = surveyData[String(actId)];
    switchTab('tab-ai');
    $('#chat-input').value = `Przeanalizuj mój trening "${a ? a.activityName : ''}" (${a ? fd(a.day) : ''}) wraz z moją ankietą potreningową: RPE=${s.rpe}/10, Komfort kolana ACL=${s.knee}/10, Świeżość dwugłowych=${s.ham}/10, Energia=${s.energy}/10, Technika=${s.tech}/10. Notatka: "${s.note || 'brak'}". Podaj wnioski i zalecenia na kolejny dzień.`;
    sendToGemini();
};

function renderTodayTab() {
    const tc = getThemeColors();
    const rd = calcReadiness(activeDate);
    const ls = calcLoadStats(activeDate);
    const sl = getSleepRecord(activeDate);
    const hv = getHrvRecord(activeDate);
    const rhr = getDailyMetric(activeDate, ['restingHR', 'restingHeartRate']);
    const vo2 = getLatestVo2Max(activeDate);
    const nut = calcDailyNutritionTargets(activeDate);
    const lastAct = A.find(a => a.day <= activeDate) || A[0];

    let verdictBadge = "ZIELONE ŚWIATŁO – GOTOWOŚĆ WYSOKA";
    let verdictTitle = "Możesz realizować docelowy trening jakościowy lub siłowy";
    let verdictSub = `Twój układ nerwowy i mięśniowy wykazują dobrą adaptację (Gotowość ${rd.score}/100, ACWR ${ls.acwr.toFixed(2)}). Pamiętaj o aktywacji mięśnia dwugłowego prawej nogi przed jednostką główną.`;
    if (rd.score < 50 || ls.acwr > 1.48) {
        verdictBadge = "REKOMENDACJA: DZIEŃ REGENERACJI LUB MOBILNOŚCI";
        verdictTitle = "Wykryto wysokie zmęczenie – odpuść dzisiaj ciężki akcent";
        verdictSub = `Niska gotowość (${rd.score}/100) lub wysoki skok obciążenia (ACWR ${ls.acwr.toFixed(2)}) zwiększają ryzyko przeciążenia przeszczepu ACL. Zamiast interwałów lub gry w piłkę wybierz spacer, rolowanie i sen >8h.`;
    } else if (rd.score < 75) {
        verdictBadge = "UMIARKOWANA GOTOWOŚĆ – TRENING KONTROLOWANY";
        verdictTitle = "Zalecany bieg spokojny w strefie Z2 lub trening siłowy bez upadku mięśniowego";
        verdictSub = `Organizm jest w trakcie przebudowy po ostatnich bodźcach. Unikaj dziś gwałtownych zmian kierunku i maksymalnych sprintów – skup się na technice, kadencji ≥170 spm lub kontrolowanej pracy nad tyłem uda.`;
    }

    $('#today-verdict-container').innerHTML = `
        <div class="verdict-banner">
            <div>
                <span class="verdict-badge">${verdictBadge} · ${fd(activeDate)}</span>
                <h3 class="verdict-title">${verdictTitle}</h3>
                <p class="verdict-sub">${verdictSub}</p>
            </div>
            <div class="verdict-score-box">
                <b>${rd.score}%</b>
                <span>Gotowość Dnia</span>
            </div>
        </div>
    `;

    const lastActPace = lastAct ? (lastAct.g === 'run' && lastAct.km > 0.2 ? pace((lastAct.h*60)/lastAct.km)+' /km' : r1(lastAct.km/(lastAct.h||1))+' km/h') : '–';
    $('#kp-today').innerHTML = `
        <div class="k"><small>Ostatni Sen (${sl ? fd(sl.date) : '–'})</small><b style="color:var(--accent-primary)">${sl && sl.score ? sl.score+'/100' : '–'}</b><em>Czas: ${sl ? hm((sl.total||0)/3600) : '–'} · Głęboki: ${sl ? hm((sl.deep||0)/3600) : '–'}</em></div>
        <div class="k"><small>Ostatni Trening (${lastAct ? fd(lastAct.day) : '–'})</small><b>${lastAct ? r1(lastAct.km)+' km' : '–'}</b><em>${lastAct ? esc(lastAct.activityName) : ''} (${lastActPace})</em></div>
        <div class="k"><small>Status Autonomiczny (HRV & RHR)</small><b style="color:var(--accent-primary)">${hv ? Math.round(hv.lastNight)+' ms' : '–'}</b><em>RHR: ${rhr ? Math.round(rhr.val)+' bpm' : '–'} · Wiek spr.: ${getFitnessAge(activeDate)} lat</em></div>
        <div class="k"><small>Cel Kalorii & Nawodnienia Dziś</small><b>${nut.tdee} kcal</b><em>Białko: ${nut.protG}g · Woda: ${nut.waterL} L</em></div>
    `;

    const positives = [];
    const warnings = [];

    if (vo2 && vo2.val >= 50) positives.push(`<b>Wysoka wydolność tlenowa:</b> Pułap tlenowy VO2Max wynosi <b>${vo2.val} ml/kg/min</b>, a wiek sprawnościowy wg zegarka to <b>${getFitnessAge(activeDate)} lat</b>.`);
    if (ls.acwr >= 0.8 && ls.acwr <= 1.3) positives.push(`<b>Optymalny balans obciążenia (Sweet Spot):</b> Wskaźnik ACWR wynosi <b>${ls.acwr.toFixed(2)}</b> (${Math.round(ls.acute7)} pkt w 7 dni) – budujesz formę bez skoków przeciążeniowych.`);
    if (sl && sl.score >= 75) positives.push(`<b>Dobra regeneracja nocna:</b> Ocena ostatniego snu to <b>${sl.score}/100</b> (${hm((sl.total||0)/3600)}), co sprzyja adaptacji siłowej.`);
    if (rhr && rhr.val <= 54) positives.push(`<b>Niskie tętno spoczynkowe:</b> RHR na poziomie <b>${Math.round(rhr.val)} bpm</b> potwierdza wysoką ekonomię pracy mięśnia sercowego.`);
    if (positives.length === 0) positives.push(`<b>Regularność treningowa:</b> Baza danych obejmuje <b>${A.length}</b> jednostek gotowych do analizy.`);

    const latestAcl = aclData[aclData.length - 1] || { lsi: 59, rightKg: 14.4, leftKg: 24.4 };
    if (latestAcl.lsi < 85) {
        warnings.push(`<li class="signal-item warn"><b>Priorytet Rehabilitacyjny ACL (LSI ${latestAcl.lsi}%):</b> Siła zginaczy prawego kolana (${r1(latestAcl.rightKg)} kg vs ${r1(latestAcl.leftKg)} kg) wymaga dalszej pracy jednonóż (uginania z gumą, RDL, mosty biodrowe) przed pełnym powrotem do gry kontaktowej.</li>`);
    }
    if (ls.acwr > 1.35) {
        warnings.push(`<li class="signal-item warn"><b>Podwyższony wskaźnik ACWR (${ls.acwr.toFixed(2)}):</b> Obciążenie z ostatnich 7 dni (${Math.round(ls.acute7)} pkt) szybko rośnie względem bazy 4-tygodniowej. Kontrola sztywności kolana rano jest kluczowa.</li>`);
    }
    if (sl && sl.score < 70) {
        warnings.push(`<li class="signal-item warn"><b>Deficyt snu (${sl.score}/100):</b> Krótszy lub płytszy sen obniża koordynację nerwowo-mięśniową i stabilizację kolana.</li>`);
    }
    const lastSv = lastAct ? surveyData[String(lastAct.id)] : null;
    if (lastSv && (lastSv.knee <= 6 || lastSv.ham <= 5)) {
        warnings.push(`<li class="signal-item alert"><b>Sygnał z Ankiety Potreningowej:</b> W ostatniej ankiecie zgłosiłeś obniżony komfort kolana (${lastSv.knee}/10) lub mocne zmęczenie dwugłowych (${lastSv.ham}/10). Zastosuj protokół regeneracyjny.</li>`);
    }
    if (warnings.length === 0) {
        warnings.push(`<li class="signal-item">Brak ostrych sygnałów alarmowych w dzisiejszych parametrach fizjologicznych.</li>`);
    }

    $('#today-positives').innerHTML = positives.map(p => `<li class="signal-item">${p}</li>`).join('');
    $('#today-warnings').innerHTML = warnings.join('');

    const sel = $('#today-survey-act-select');
    if (sel) {
        const curVal = sel.value;
        sel.innerHTML = A.slice(0, 15).map(a => {
            const hasSv = surveyData[String(a.id)] ? ' ✓' : '';
            return `<option value="${a.id}">${fd(a.day)} · ${esc(a.activityName || G[a.g][0])} (${r1(a.km)} km)${hasSv}</option>`;
        }).join('');
        if (curVal && A.slice(0,15).some(a => String(a.id) === String(curVal))) sel.value = curVal;
        sel.onchange = function() { loadSurveyIntoForm(this.value); };
        if (sel.value) loadSurveyIntoForm(sel.value);
    }

    if (window.cTodayRpe) {
        const recent10 = A.slice(0, 10).reverse();
        window.cTodayRpe.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Obciążenie Garmina (Load pkt)', 'Ocena Subiektywna RPE (1–10)'], bottom: 0, icon: 'rect', textStyle: { color: tc.mut } },
            grid: { left: 10, right: 14, top: 18, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: recent10.map(a => fd(a.day).slice(0,5)), axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'Load', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'RPE / ACL', min: 0, max: 10, splitLine: { show: false }, axisLabel: { color: '#AF523D' } }
            ],
            series: [
                { name: 'Obciążenie Garmina (Load pkt)', type: 'bar', data: recent10.map(a => Math.round(a.load)), yAxisIndex: 0, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 28 },
                { name: 'Ocena Subiektywna RPE (1–10)', type: 'line', data: recent10.map(a => (surveyData[String(a.id)] ? surveyData[String(a.id)].rpe : null)), connectNulls: true, yAxisIndex: 1, symbol: 'rect', symbolSize: 9, itemStyle: { color: '#AF523D' }, lineStyle: { width: 3 } }
            ]
        }, true);
    }
}

// =========================================================
// 4. MODUŁ „KALENDARZ” (HISTORIA + PLANER + ALERTY KOLIZJI)
// =========================================================
let plannedWorkouts = [];
try {
    plannedWorkouts = JSON.parse(localStorage.getItem('bdt_planned_workouts') || '[]');
    if (!Array.isArray(plannedWorkouts)) plannedWorkouts = [];
} catch(e) { plannedWorkouts = []; }

let calYear = parseInt(activeDate.slice(0, 4)) || 2026;
let calMonth = parseInt(activeDate.slice(5, 7)) - 1;
let selectedCalDate = activeDate;

window.changeCalMonth = function(delta) {
    calMonth += delta;
    if (calMonth < 0) { calMonth = 11; calYear--; }
    if (calMonth > 11) { calMonth = 0; calYear++; }
    renderCalendarTab();
};

window.addPlannedWorkout = function() {
    const dt = $('#plan-date').value || selectedCalDate;
    const type = $('#plan-type').value;
    const typeNames = {
        'run': 'Bieg Spokojny',
        'run-hard': 'Bieg: Interwały / Próg',
        'gym-legs': 'Siłownia: Nogi & ACL',
        'gym-upper': 'Siłownia: Góra Barki',
        'foot': 'Piłka Nożna',
        'bike': 'Rower',
        'rest': 'Regeneracja'
    };
    const desc = ($('#plan-desc').value || typeNames[type]).trim();
    const load = parseInt($('#plan-load').value) || 100;
    plannedWorkouts.push({ id: Date.now(), date: dt, type, name: desc, load });
    localStorage.setItem('bdt_planned_workouts', JSON.stringify(plannedWorkouts));
    $('#plan-desc').value = '';
    selectedCalDate = dt;
    renderCalendarTab();
};

window.delPlannedWorkout = function(id) {
    plannedWorkouts = plannedWorkouts.filter(p => String(p.id) !== String(id));
    localStorage.setItem('bdt_planned_workouts', JSON.stringify(plannedWorkouts));
    renderCalendarTab();
};

function hasAclInterference(dateStr) {
    const prevDate = iso(T(dateStr) - 864e5);
    const dayPlans = plannedWorkouts.filter(p => p.date === dateStr);
    const prevPlans = plannedWorkouts.filter(p => p.date === prevDate);
    const dayGymLogs = gymWorkouts.filter(g => g.date === dateStr || g.date === prevDate);

    const hasDemandingRunOrFoot = dayPlans.some(p => p.type === 'foot' || p.type === 'run-hard') || A.some(a => a.day === dateStr && (a.g === 'foot' || (a.g === 'run' && a.load > 140)));
    const hasHeavyLegs = prevPlans.some(p => p.type === 'gym-legs') || dayPlans.some(p => p.type === 'gym-legs') || dayGymLogs.length > 0;
    return hasDemandingRunOrFoot && hasHeavyLegs;
}

function renderCalendarTab() {
    const monthNames = ['Styczeń','Luty','Marzec','Kwiecień','Maj','Czerwiec','Lipiec','Sierpień','Wrzesień','Październik','Listopad','Grudzień'];
    $('#cal-month-lbl').textContent = `${monthNames[calMonth]} ${calYear}`;
    if ($('#plan-date') && !$('#plan-date').value) $('#plan-date').value = selectedCalDate;

    const firstDay = new Date(Date.UTC(calYear, calMonth, 1));
    const startDow = (firstDay.getUTCDay() + 6) % 7;
    const daysInMonth = new Date(Date.UTC(calYear, calMonth + 1, 0)).getUTCDate();

    const dows = ['Pon','Wt','Śr','Czw','Pt','Sob','Ndz'].map(d => `<div class="cal-dow">${d}</div>`).join('');
    let cells = '';

    for (let i = 0; i < startDow; i++) {
        cells += `<div class="cal-cell other-month"></div>`;
    }

    let conflictDaysCount = 0;
    for (let d = 1; d <= daysInMonth; d++) {
        const dStr = `${calYear}-${String(calMonth+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
        const dayActs = A.filter(a => a.day === dStr);
        const dayGym = gymWorkouts.filter(g => g.date === dStr);
        const dayPlans = plannedWorkouts.filter(p => p.date === dStr);
        const dayLoad = Math.round(dayActs.reduce((s,a)=>s+a.load, 0) + dayPlans.reduce((s,p)=>s+(p.load||0), 0));
        const conflict = hasAclInterference(dStr);
        if (conflict) conflictDaysCount++;

        const tagsHtml = [
            ...dayActs.map(a => {
                const sv = surveyData[String(a.id)];
                return `<div class="cal-tag ${a.g}">${esc(a.activityName || G[a.g][0]).slice(0,16)} ${a.km>0?r1(a.km)+'k':''}${sv ? ' ★'+sv.rpe : ''}</div>`;
            }),
            ...dayGym.map(g => `<div class="cal-tag gym">🏋️ ${esc(g.title).slice(0,15)}</div>`),
            ...dayPlans.map(p => `<div class="cal-tag ${conflict ? 'conflict' : 'plan'}">📅 ${esc(p.name).slice(0,15)}</div>`)
        ].join('');

        cells += `
            <div class="cal-cell ${dStr === selectedCalDate ? 'active-day' : ''}" onclick="selectCalDay('${dStr}')">
                <div class="cal-day-top">
                    <span>${d}</span>
                    ${dayLoad > 0 ? `<small style="font-size:10px; color:var(--accent-primary);">${dayLoad} pkt</small>` : ''}
                </div>
                ${conflict ? `<div style="font-size:9.5px; font-weight:800; color:#AF523D; background:#212934; padding:2px 4px;">⚠️ Kolizja ACL</div>` : ''}
                ${tagsHtml}
            </div>
        `;
    }

    $('#calendar-grid').innerHTML = dows + cells;
    $('#insight-calendar').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Planer Mikrocyklu & Ochrona Kolana · ${monthNames[calMonth]} ${calYear}</h4><p>Kliknij dowolny dzień w kalendarzu, aby sprawdzić wykonane treningi z Garmina lub zaplanować kolejne jednostki. ${conflictDaysCount > 0 ? `<b>Uwaga:</b> Wykryto <b>${conflictDaysCount}</b> dni z potencjalną kolizją ciężkiej sesji nóg przed piłką lub mocnym biegiem!` : 'Brak kolizji obciążeń w bieżącym miesiącu – zachowujesz bezpieczny odstęp między ciężką siłą nóg a dynamicznym bieganiem.'}</p></div>`;

    renderCalDayInspector(selectedCalDate);
}

window.selectCalDay = function(dStr) {
    selectedCalDate = dStr;
    if ($('#plan-date')) $('#plan-date').value = dStr;
    renderCalendarTab();
};

function renderCalDayInspector(dStr) {
    $('#cal-day-inspector-title').innerHTML = `Szczegóły Dnia: <b>${fd(dStr)}</b> <button class="btn-sec" style="padding:4px 10px; font-size:11px;" onclick="$('#global-date').value='${dStr}'; $('#global-date').onchange();">Ustaw jako Kontekst Dnia</button>`;
    const dayActs = A.filter(a => a.day === dStr);
    const dayGym = gymWorkouts.filter(g => g.date === dStr);
    const dayPlans = plannedWorkouts.filter(p => p.date === dStr);
    const sl = D.sleep && D.sleep[dStr];

    let html = '';
    if (sl && sl.score) {
        html += `<div style="margin-bottom:10px; font-size:13px;">🌙 <b>Sen:</b> Ocena <b>${sl.score}/100</b> (${hm((sl.total||0)/3600)})</div>`;
    }
    if (dayActs.length > 0) {
        html += `<div style="margin-bottom:10px;"><b>Wykonane aktywności Garmin:</b>` + dayActs.map(a => {
            const sv = surveyData[String(a.id)];
            return `<div style="padding:8px 10px; background:var(--card-hover); border:1px solid var(--ln); border-radius:6px; margin-top:6px; display:flex; justify-content:space-between; align-items:center;">
                <span><b>${esc(a.activityName)}</b> (${r1(a.km)} km · ${Math.round(a.h*60)} min · Load: ${Math.round(a.load)} pkt${sv ? ` · RPE: ${sv.rpe}/10, Kolano: ${sv.knee}/10` : ''})</span>
                <button class="btn-sec" style="padding:4px 8px; font-size:11px;" onclick="openW('${a.id}')">Szczegóły</button>
            </div>`;
        }).join('') + `</div>`;
    }
    if (dayGym.length > 0) {
        html += `<div style="margin-bottom:10px;"><b>Sesje Siłowe:</b>` + dayGym.map(g => `
            <div style="padding:8px 10px; background:var(--card-hover); border:1px solid var(--ln); border-radius:6px; margin-top:6px; display:flex; justify-content:space-between; align-items:center;">
                <span>🏋️ <b>${esc(g.title)}</b> (${g.exercises.length} ćwicz. · Tonaż P/L: ${g.tonR}/${g.tonL} kg)</span>
                <button class="btn-sec" style="padding:4px 8px; font-size:11px;" onclick="duplicateGymWorkout('${g.id}')">⚡ Duplikuj</button>
            </div>`).join('') + `</div>`;
    }
    if (dayPlans.length > 0) {
        html += `<div><b>Zaplanowane jednostki:</b>` + dayPlans.map(p => `
            <div style="padding:8px 10px; background:var(--card-hover); border:1px dashed var(--accent-primary); border-radius:6px; margin-top:6px; display:flex; justify-content:space-between; align-items:center;">
                <span>📅 <b>${esc(p.name)}</b> (Szac. Load: ${p.load} pkt)</span>
                <button onclick="delPlannedWorkout('${p.id}')" style="padding:3px 8px; font-size:11px; background:#FEE2E2; color:#EF4444; border:none;">Usuń</button>
            </div>`).join('') + `</div>`;
    }
    if (!html) html = `<p style="color:var(--text-dim); margin:0;">Brak zarejestrowanych lub zaplanowanych treningów w tym dniu. Użyj formularza obok, aby zaplanować sesję.</p>`;
    $('#cal-day-inspector').innerHTML = html;
}

// =========================================================
// 5. MODUŁ „SIŁOWNIA” (SZABLONY, KREATOR, DUPLIKOWANIE 1-KLIKIEM)
// =========================================================
const GYM_TEMPLATES = {
    acl_home: {
        title: 'Dom: Dwugłowe ACL & Stabilizacja (Hantle 2x24kg + Gumy)',
        rpe: 8,
        exercises: [
            { name: 'Uginanie podudzi z gumą oporową leżąc (ekscentryka 3s)', part: 'Dwugłowe', sets: 4, reps: 12, rightKg: 18, leftKg: 18, rir: 1 },
            { name: 'RDL jednonóż z hantlami (Rumuński Martwy Ciąg)', part: 'Dwugłowe', sets: 4, reps: 10, rightKg: 24, leftKg: 24, rir: 2 },
            { name: 'Mosty biodrowe jednonóż na pięcie (na stepperze/boxie)', part: 'Pośladki', sets: 3, reps: 12, rightKg: 16, leftKg: 16, rir: 1 },
            { name: 'Przysiad bułgarski z hantlami (kontrola osi kolana)', part: 'Czworogłowe', sets: 3, reps: 10, rightKg: 20, leftKg: 20, rir: 2 },
            { name: 'Wspięcia na łydki jednonóż z hantlem na podwyższeniu', part: 'Łydki', sets: 3, reps: 15, rightKg: 24, leftKg: 24, rir: 1 },
            { name: 'Stabilizacja proprioceptywna na dysku równoważnym', part: 'Core/ACL', sets: 3, reps: 45, rightKg: 1, leftKg: 1, rir: 2 }
        ]
    },
    upper_safe: {
        title: 'Dom: Góra Push/Pull (Ochrona Tylnej Torebki Barków)',
        rpe: 7,
        exercises: [
            { name: 'Pompki na podwyższeniu (na skrzyni/boxie – bezpieczny kąt barków)', part: 'Klatka/Barki', sets: 4, reps: 15, rightKg: 30, leftKg: 30, rir: 2 },
            { name: 'Wiosłowanie hantlem w oparciu o skrzynię jednorącz', part: 'Plecy', sets: 4, reps: 12, rightKg: 24, leftKg: 24, rir: 1 },
            { name: 'Wyciskanie hantli nad głowę chwytem neutralnym (młotkowym)', part: 'Klatka/Barki', sets: 3, reps: 10, rightKg: 16, leftKg: 16, rir: 2 },
            { name: 'Rotacja zewnętrzna barku z gumą oporową + Face Pull', part: 'Barki/Rotatory', sets: 3, reps: 15, rightKg: 10, leftKg: 10, rir: 2 },
            { name: 'Dead Bug + Pallof Press z gumą (antyrotacja Core)', part: 'Core/ACL', sets: 3, reps: 12, rightKg: 12, leftKg: 12, rir: 1 }
        ]
    },
    gym_full: {
        title: 'Siłownia: Izolacja Zginaczy Kolana (ST+GR) & Siła Dolnej Partii',
        rpe: 8,
        exercises: [
            { name: 'Uginanie nóg na maszynie siedząc jednonóż (Leg Curl)', part: 'Dwugłowe', sets: 4, reps: 10, rightKg: 22, leftKg: 30, rir: 1 },
            { name: 'Uginanie nóg na maszynie leżąc (faza koncentryczna + izometria)', part: 'Dwugłowe', sets: 3, reps: 12, rightKg: 18, leftKg: 24, rir: 1 },
            { name: 'Hip Thrust ze sztangą / RDL', part: 'Pośladki', sets: 4, reps: 8, rightKg: 45, leftKg: 45, rir: 2 },
            { name: 'Wypychanie na suwnicy jednonóż (Leg Press)', part: 'Czworogłowe', sets: 3, reps: 10, rightKg: 60, leftKg: 65, rir: 2 },
            { name: 'Ściąganie drążka wyciągu górnego do klatki', part: 'Plecy', sets: 4, reps: 10, rightKg: 35, leftKg: 35, rir: 2 }
        ]
    }
};

let gymWorkouts = [];
try {
    gymWorkouts = JSON.parse(localStorage.getItem('bdt_gym_workouts') || '[]');
    if (!Array.isArray(gymWorkouts) || gymWorkouts.length === 0) {
        gymWorkouts = [{
            id: 1, date: latestDataDate, title: GYM_TEMPLATES.acl_home.title, rpe: 8,
            exercises: GYM_TEMPLATES.acl_home.exercises,
            tonR: 3420, tonL: 3420
        }];
        localStorage.setItem('bdt_gym_workouts', JSON.stringify(gymWorkouts));
    }
} catch(e) { gymWorkouts = []; }

window.addGymExRow = function(ex) {
    const e = ex || { name: '', part: 'Dwugłowe', sets: 3, reps: 10, rightKg: 16, leftKg: 16, rir: 2 };
    const div = document.createElement('div');
    div.className = 'ex-row';
    const parts = ['Dwugłowe','Czworogłowe','Pośladki','Łydki','Plecy','Klatka/Barki','Barki/Rotatory','Core/ACL'];
    div.innerHTML = `
        <input class="ex-name" placeholder="Nazwa ćwiczenia" value="${esc(e.name)}">
        <select class="ex-part">${parts.map(p => `<option value="${p}" ${p===e.part?'selected':''}>${p}</option>`).join('')}</select>
        <input type="number" class="ex-sets" value="${e.sets}">
        <input type="number" class="ex-reps" value="${e.reps}">
        <input type="number" step="0.5" class="ex-rkg" value="${e.rightKg}">
        <input type="number" step="0.5" class="ex-lkg" value="${e.leftKg}">
        <input type="number" class="ex-rir" value="${e.rir}">
        <button onclick="this.parentElement.remove()" style="padding:6px 10px; background:#FEE2E2; color:#EF4444; border:none;">✕</button>
    `;
    $('#gym-ex-list').appendChild(div);
};

window.loadGymTemplate = function(tplKey) {
    const tpl = GYM_TEMPLATES[tplKey];
    if (!tpl) return;
    $('#gym-title').value = tpl.title;
    $('#gym-rpe').value = tpl.rpe;
    $('#gym-ex-list').innerHTML = '';
    tpl.exercises.forEach(ex => addGymExRow(ex));
};

window.duplicateGymWorkout = function(id) {
    const g = gymWorkouts.find(x => String(x.id) === String(id));
    if (!g) return;
    switchTab('tab-gym');
    $('#gym-date').value = activeDate;
    $('#gym-title').value = g.title;
    $('#gym-rpe').value = g.rpe || 7;
    $('#gym-ex-list').innerHTML = '';
    (g.exercises || []).forEach(ex => addGymExRow(ex));
    window.scrollTo({ top: 0, behavior: 'smooth' });
};

window.saveGymWorkout = function() {
    const dt = $('#gym-date').value || activeDate;
    const title = ($('#gym-title').value || 'Trening Siłowy').trim();
    const rpe = parseInt($('#gym-rpe').value) || 7;
    const rows = document.querySelectorAll('#gym-ex-list .ex-row');
    const exercises = [];
    let tonR = 0, tonL = 0;

    rows.forEach(r => {
        const name = r.querySelector('.ex-name').value.trim();
        if (!name) return;
        const part = r.querySelector('.ex-part').value;
        const sets = parseInt(r.querySelector('.ex-sets').value) || 1;
        const reps = parseInt(r.querySelector('.ex-reps').value) || 1;
        const rightKg = parseFloat(r.querySelector('.ex-rkg').value) || 0;
        const leftKg = parseFloat(r.querySelector('.ex-lkg').value) || 0;
        const rir = parseInt(r.querySelector('.ex-rir').value) || 0;
        tonR += sets * reps * rightKg;
        tonL += sets * reps * leftKg;
        exercises.push({ name, part, sets, reps, rightKg, leftKg, rir });
    });

    if (exercises.length === 0) return alert('Dodaj przynajmniej jedno ćwiczenie!');
    gymWorkouts.push({ id: Date.now(), date: dt, title, rpe, exercises, tonR: Math.round(tonR), tonL: Math.round(tonL) });
    gymWorkouts.sort((a,b) => a.date > b.date ? 1 : -1);
    localStorage.setItem('bdt_gym_workouts', JSON.stringify(gymWorkouts));
    renderGymTab();
    renderCalendarTab();
};

window.delGymWorkout = function(id) {
    gymWorkouts = gymWorkouts.filter(g => String(g.id) !== String(id));
    localStorage.setItem('bdt_gym_workouts', JSON.stringify(gymWorkouts));
    renderGymTab();
};

function renderGymTab() {
    const tc = getThemeColors();
    if ($('#gym-ex-list') && $('#gym-ex-list').children.length === 0) {
        loadGymTemplate('acl_home');
    }

    const totalSessions = gymWorkouts.length;
    const lastG = gymWorkouts[gymWorkouts.length - 1] || { tonR: 0, tonL: 0, exercises: [] };
    const hamSetsTotal = gymWorkouts.slice(-4).reduce((s, g) => s + (g.exercises||[]).filter(e=>e.part==='Dwugłowe').reduce((x,e)=>x+e.sets, 0), 0);
    const symPct = lastG.tonL > 0 ? Math.round((lastG.tonR / lastG.tonL) * 100) : 100;

    $('#insight-gym').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Kreator Siłowy & Kontrola Objętości Jednonóż (ACL)</h4><p>W ostatnich sesjach wykonałeś <b>${hamSetsTotal} serii</b> ukierunkowanych bezpośrednio na mięśnie dwugłowe uda (zginanie kolana + wyprost biodra). Użyj przycisku <b>„⚡ Duplikuj na dziś”</b> w tabeli na dole, aby skopiować dowolny wcześniejszy trening bez przepisywania ćwiczeń.</p></div>`;

    $('#kp-gym').innerHTML = `
        <div class="k"><small>Zapisane Sesje Siłowe</small><b style="color:var(--accent-primary)">${totalSessions}</b><em>W bazie dziennika + Garmin</em></div>
        <div class="k"><small>Ostatni Tonaż (Prawa Noga)</small><b>${lastG.tonR} kg</b><em>Lewa noga: ${lastG.tonL} kg</em></div>
        <div class="k"><small>Symetria Objętości (P/L)</small><b style="color:var(--accent-primary)">${symPct}%</b><em>Stosunek pracy Prawej do Lewej</em></div>
        <div class="k"><small>Serie na Dwugłowe (Ost. 4 sesje)</small><b style="color:var(--accent-primary)">${hamSetsTotal} serii</b><em>Priorytet przebudowy ST+GR</em></div>
    `;

    if (window.cGymUni) {
        const recentG = gymWorkouts.slice(-10);
        window.cGymUni.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
            legend: { data: ['Tonaż Prawa (kg)', 'Tonaż Lewa (kg)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 10, top: 16, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: recentG.map(g => fd(g.date).slice(0,5)), axisLabel: { color: tc.mut } },
            yAxis: { type: 'value', name: 'Tonaż (kg)', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            series: [
                { name: 'Tonaż Prawa (kg)', type: 'bar', data: recentG.map(g => g.tonR), itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 28 },
                { name: 'Tonaż Lewa (kg)', type: 'bar', data: recentG.map(g => g.tonL), itemStyle: { color: '#AF523D', borderRadius: 0 }, barMaxWidth: 28 }
            ]
        }, true);
    }

    if (window.cGymMuscles) {
        const parts = ['Dwugłowe','Czworogłowe','Pośladki','Łydki','Plecy','Klatka/Barki','Barki/Rotatory','Core/ACL'];
        const counts = parts.map(p => gymWorkouts.slice(-4).reduce((s, g) => s + (g.exercises||[]).filter(e=>e.part===p).reduce((x,e)=>x+e.sets, 0), 0));
        window.cGymMuscles.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
            grid: { left: 10, right: 16, top: 14, bottom: 24, containLabel: true },
            xAxis: { type: 'category', data: parts, axisLabel: { color: tc.mut, fontSize: 10.5, interval: 0, rotate: 18 } },
            yAxis: { type: 'value', name: 'Serie', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            series: [{
                name: 'Liczba serii', type: 'bar', data: counts,
                itemStyle: { color: p => p.name === 'Dwugłowe' ? '#00423A' : '#294138', borderRadius: 0 }, barMaxWidth: 34
            }]
        }, true);
    }

    $('#gym-history-table').innerHTML = `<tr><th>Data</th><th>Nazwa Sesji</th><th>Ćwiczenia</th><th>Tonaż Prawa / Lewa</th><th>RPE</th><th>Akcja (1-Klik)</th></tr>` +
        [...gymWorkouts].reverse().map(g => `<tr>
            <td><b>${fd(g.date)}</b></td>
            <td style="font-weight:700;">${esc(g.title)}</td>
            <td style="font-size:12px; color:var(--text-mut);">${(g.exercises||[]).map(e => `${esc(e.name)} (${e.sets}x${e.reps})`).join(', ')}</td>
            <td><b>${g.tonR} kg</b> / ${g.tonL} kg</td>
            <td><b>${g.rpe || 7}/10</b></td>
            <td style="white-space:nowrap;">
                <button class="btn-sec" style="padding:5px 10px; font-size:11.5px; margin-right:6px;" onclick="duplicateGymWorkout('${g.id}')">⚡ Duplikuj na dziś</button>
                <button onclick="delGymWorkout('${g.id}')" style="padding:5px 8px; font-size:11px; background:#FEE2E2; color:#EF4444; border:none;">Usuń</button>
            </td>
        </tr>`).join('');
}

// =========================================================
// 6. MODUŁ „DIETA” (DYNAMICZNE TDEE, MAKRO, NAWODNIENIE)
// =========================================================
let dietLogs = [];
try {
    dietLogs = JSON.parse(localStorage.getItem('bdt_diet_logs') || '[]');
    if (!Array.isArray(dietLogs)) dietLogs = [];
} catch(e) { dietLogs = []; }

window.saveDietLog = function() {
    const dt = $('#diet-date').value || activeDate;
    const nut = calcDailyNutritionTargets(dt);
    const entry = {
        date: dt,
        kcal: parseInt($('#diet-kcal').value) || nut.tdee,
        prot: parseInt($('#diet-prot').value) || nut.protG,
        carb: parseInt($('#diet-carb').value) || nut.carbG,
        fat: parseInt($('#diet-fat').value) || nut.fatG,
        water: parseFloat($('#diet-water').value) || nut.waterL,
        collagen: $('#sup-collagen').checked,
        creatine: $('#sup-creatine').checked,
        omega: $('#sup-omega').checked,
        electro: $('#sup-electro').checked
    };
    const idx = dietLogs.findIndex(x => x.date === dt);
    if (idx > -1) dietLogs[idx] = entry; else dietLogs.push(entry);
    dietLogs.sort((a,b) => a.date > b.date ? 1 : -1);
    localStorage.setItem('bdt_diet_logs', JSON.stringify(dietLogs));
    renderDietTab();
    renderTodayTab();
};

function renderDietTab() {
    const tc = getThemeColors();
    const nut = calcDailyNutritionTargets(activeDate);
    const curLog = dietLogs.find(x => x.date === activeDate) || { kcal: nut.tdee, prot: nut.protG, carb: nut.carbG, fat: nut.fatG, water: nut.waterL, collagen: true, creatine: true, omega: true, electro: false };

    if ($('#diet-date')) $('#diet-date').value = activeDate;
    if ($('#diet-kcal') && !$('#diet-kcal').value) {
        $('#diet-kcal').value = curLog.kcal;
        $('#diet-prot').value = curLog.prot;
        $('#diet-carb').value = curLog.carb;
        $('#diet-fat').value = curLog.fat;
        $('#diet-water').value = curLog.water;
    }

    $('#insight-diet').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Smart Fueling & Korelacja Zapotrzebowania z Garminem · ${fd(activeDate)}</h4><p>Na podstawie Twojej masy ciała (<b>${r1(nut.weightKg)} kg</b>), BMR (<b>${nut.bmr} kcal</b>), aktywności pozatreningowej (<b>+${nut.neat} kcal</b>) oraz spalonych kalorii treningowych w tym dniu (<b>+${nut.exKcal} kcal</b>), Twoje docelowe zapotrzebowanie TDEE wynosi <b>${nut.tdee} kcal</b>. Utrzymuj stałą podaż białka (<b>${nut.protG} g</b>) pod odbudowę włókien mięśnia półścięgnistego i smukłego.</p></div>`;

    $('#kp-diet').innerHTML = `
        <div class="k"><small>Dynamiczne TDEE Dnia</small><b style="color:var(--accent-primary)">${nut.tdee} kcal</b><em>BMR: ${nut.bmr} + Ruch: ${nut.neat + nut.exKcal} kcal</em></div>
        <div class="k"><small>Cel Białka (Hipertrofia ACL)</small><b style="color:var(--accent-primary)">${nut.protG} g</b><em>2,1 g / kg masy ciała (${nut.protG*4} kcal)</em></div>
        <div class="k"><small>Cel Węglowodanów (Paliwo)</small><b>${nut.carbG} g</b><em>Skalowane do obciążenia (${nut.carbG*4} kcal)</em></div>
        <div class="k"><small>Cel Nawodnienia Dnia</small><b style="color:var(--accent-primary)">${nut.waterL} L</b><em>Baza 3,0 L + straty potu z treningu</em></div>
    `;

    if (window.cDietMacros) {
        window.cDietMacros.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', axisPointer: { type: 'shadow' } },
            legend: { data: ['Cel Dnia (g)', 'Spożyte (g)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 16, top: 16, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: ['Białko (g)', 'Węglowodany (g)', 'Tłuszcze (g)'], axisLabel: { color: tc.txt, fontWeight: 700 } },
            yAxis: { type: 'value', name: 'Gramy (g)', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            series: [
                { name: 'Cel Dnia (g)', type: 'bar', data: [nut.protG, nut.carbG, nut.fatG], itemStyle: { color: '#294138', borderRadius: 0 }, barMaxWidth: 36 },
                { name: 'Spożyte (g)', type: 'bar', data: [curLog.prot, curLog.carb, curLog.fat], itemStyle: { color: '#AF523D', borderRadius: 0 }, barMaxWidth: 36 }
            ]
        }, true);
    }

    if (window.cDietBalance) {
        let days10 = []; let d = new Date(T(activeDate));
        for (let i = 0; i < 10; i++) { days10.unshift(iso(d)); d.setUTCDate(d.getUTCDate() - 1); }
        const tdeeArr = days10.map(dt => calcDailyNutritionTargets(dt).tdee);
        const intakeArr = days10.map((dt, idx) => {
            const found = dietLogs.find(x => x.date === dt);
            return found ? found.kcal : tdeeArr[idx];
        });
        window.cDietBalance.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Spożyte Kalorie (kcal)', 'Zapotrzebowanie TDEE z Garmina (kcal)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 12, right: 16, top: 16, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: days10.map(x => x.slice(8)+'.'+x.slice(5,7)), axisLabel: { color: tc.mut } },
            yAxis: { type: 'value', min: 1800, splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            series: [
                { name: 'Spożyte Kalorie (kcal)', type: 'bar', data: intakeArr, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 34 },
                { name: 'Zapotrzebowanie TDEE z Garmina (kcal)', type: 'line', data: tdeeArr, smooth: false, symbolSize: 8, itemStyle: { color: '#AF523D' }, lineStyle: { width: 3, color: '#AF523D' } }
            ]
        }, true);
    }
}

// =========================================================
// 7. RAPORTY DZIENNE COACHA CARTERA & WYKRESY GŁÓWNE
// =========================================================
window.generateDailyInsights = function() {
    const dStr = activeDate, dFmt = fd(dStr);
    const dayActs = A.filter(a => a.day === dStr);
    const ls = calcLoadStats(dStr);
    const rd = calcReadiness(dStr);
    const vo2 = getLatestVo2Max(dStr);
    const rhr = getDailyMetric(dStr, ['restingHR', 'restingHeartRate']);
    const sl = getSleepRecord(dStr);
    const hv = getHrvRecord(dStr);
    const fitAge = getFitnessAge(dStr);

    let trHtml = '';
    if (dayActs.length > 0) {
        const names = dayActs.map(a => `<b>${esc(a.activityName || G[a.g][0])}</b> (${a.km > 0 ? r1(a.km)+' km, ' : ''}${Math.round(a.h*60)} min, Load: ${Math.round(a.load)} pkt)`).join(' oraz ');
        trHtml = `W dniu <b>${dFmt}</b> zrealizowano: ${names}. Obciążenie 7-dniowe dla wybranego filtra (${flt==='all'?'Wszystkie':G[flt][0]}) wynosi <b>${Math.round(ls.acute7)} pkt</b> (ACWR: <b>${ls.acwr.toFixed(2)}</b>).`;
    } else {
        const lastA = A.find(a => a.day <= dStr && (flt === 'all' || a.g === flt));
        const lastInfo = lastA ? `Ostatni trening odbył się <b>${fd(lastA.day)}</b> (${esc(lastA.activityName)}, Load: ${Math.round(lastA.load)} pkt).` : '';
        trHtml = `W dniu <b>${dFmt}</b> brak treningu. ${lastInfo} Obciążenie 7-dniowe: <b>${Math.round(ls.acute7)} pkt</b> (${r1(ls.km7)} km), indeks gotowości: <b>${rd.score}/100 (${rd.status})</b>.`;
    }
    $('#insight-trening').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Podsumowanie Treningowe Coach Carter · ${dFmt}</h4><p>${trHtml}</p></div>`;

    const decList = calcRunDecouplingList(dStr);
    const lastDec = decList.length ? decList[decList.length - 1].dec : 3.4;
    $('#insight-health').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Raport Fizjologiczny i Parametry Życiowe · ${dFmt}</h4><p>Twój <b>Wiek Sprawnościowy wg zegarka wynosi ${fitAge} lat</b> (przy VO2Max <b>${vo2.val} ml/kg/min</b> i RHR <b>${rhr ? Math.round(rhr.val) : 52} bpm</b>). Ostatni wskaźnik dryfu tętna (Pa:Hr) wyniósł <b>${r1(lastDec)}%</b>.</p></div>`;

    const latestAcl = aclData[aclData.length - 1] || { date: '2026-10-23', lsi: 59, rightKg: 14.4, leftKg: 24.4 };
    $('#insight-biomech').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Raport Biomechaniczny & Return to Sport (ACL) · ${dFmt}</h4><p>Ostatnie zapisane badanie siły zginaczy kolana (${fd(latestAcl.date)}): <b>LSI ${latestAcl.lsi}%</b> (Prawa: <b>${r1(latestAcl.rightKg)} kg</b> vs Lewa: <b>${r1(latestAcl.leftKg)} kg</b>; cel RTS: <b>≥90%</b>).</p></div>`;

    let snHtml = sl ? `Dane snu (${fd(sl.date)}): Ocena <b>${sl.score || '–'}/100</b>, czas snu: <b>${hm((sl.total||0)/3600)}</b>. RHR: <b>${rhr ? Math.round(rhr.val) + ' bpm' : '–'}</b>, HRV nocne: <b>${hv ? Math.round(hv.lastNight) + ' ms' : '–'}</b>.` : `Brak danych snu.`;
    $('#insight-sen').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Raport Regeneracji i Snu · ${dFmt}</h4><p>${snHtml}</p></div>`;

    const gpsCount = A.filter(a => D.tracks[String(a.id)] && D.tracks[String(a.id)].length > 0).length;
    $('#insight-mapy').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Analiza Przestrzenna i Profil Odcinków (Race Mapping)</h4><p>W bazie znajduje się <b>${gpsCount}</b> zapisanych śladów GPS. Kliknij dowolny bieg na liście, aby wyświetlić Mapę Terenową oraz profil międzyczasów.</p></div>`;

    const latestBody = getLatestBodyComp(dStr);
    const nut = calcDailyNutritionTargets(dStr);
    $('#insight-cialo').innerHTML = `<div class="coach-insight-icon">CC</div><div class="coach-insight-content"><h4>Analiza Kompozycji Ciała · Coach Carter</h4><p>${latestBody && latestBody.weight ? `Ostatnia waga (${fd(latestBody.date)}): <b>${r1(latestBody.weight)} kg</b> (BMI ${(latestBody.weight/(1.93*1.93)).toFixed(1)}). ` : 'Wzrost 193 cm, waga ~88 kg (BMI ~23,6). '}Dzisiejsze zapotrzebowanie TDEE wynosi <b>${nut.tdee} kcal</b>.</p></div>`;
};

function getThemeColors() {
    const isDark = document.body.classList.contains('dark-mode');
    return {
        isDark,
        txt: isDark ? '#F7F6F2' : '#112222',
        mut: isDark ? '#AF523D' : '#555555',
        split: isDark ? 'rgba(255,255,255,0.08)' : '#EAEAEA',
        axis: isDark ? '#294138' : '#CCCCCC',
        primary: isDark ? '#AF523D' : '#00423A',
        secondary: isDark ? '#00423A' : '#294138',
        gaugeTrack: isDark ? '#212934' : '#ECECEC',
        tooltip: {
            backgroundColor: isDark ? '#142425' : '#FFFFFF',
            borderColor: isDark ? '#AF523D' : '#00423A',
            textStyle: { color: isDark ? '#F7F6F2' : '#112222', fontWeight: 500 },
            padding: [12, 16],
            extraCssText: 'box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.25); border-radius: 6px;'
        }
    };
}

function initCharts() {
    if($('#chart-today-rpe')) window.cTodayRpe = echarts.init($('#chart-today-rpe'));
    if($('#chart-bars')) window.cBars = echarts.init($('#chart-bars'));
    if($('#chart-readiness')) window.cReadiness = echarts.init($('#chart-readiness'));
    if($('#chart-running-fitness')) window.cRunFit = echarts.init($('#chart-running-fitness'));
    if($('#chart-radial-bullseye')) window.cRadialBullseye = echarts.init($('#chart-radial-bullseye'));
    if($('#chart-scatter')) window.cScatter = echarts.init($('#chart-scatter'));
    if($('#chart-hr-zones')) window.cHrZones = echarts.init($('#chart-hr-zones'));
    if($('#chart-parallel')) window.cParallel = echarts.init($('#chart-parallel'));
    if($('#hist-km')) window.cHistKm = echarts.init($('#hist-km'));
    if($('#hist-hr')) window.cHistHr = echarts.init($('#hist-hr'));
    if($('#hist-pace')) window.cHistPace = echarts.init($('#hist-pace'));
    if($('#hist-load')) window.cHistLoad = echarts.init($('#hist-load'));
    if($('#chart-rhr')) window.cRhr = echarts.init($('#chart-rhr'));
    if($('#chart-hrv')) window.cHrv = echarts.init($('#chart-hrv'));
    if($('#chart-sleep-stages')) window.cSleep = echarts.init($('#chart-sleep-stages'));
    if($('#chart-body-comp')) window.cBody = echarts.init($('#chart-body-comp'));
    if($('#chart-map-profile')) window.cMapProfile = echarts.init($('#chart-map-profile'));
    if($('#chart-pmc')) window.cPmc = echarts.init($('#chart-pmc'));
    if($('#chart-te-matrix')) window.cTeMatrix = echarts.init($('#chart-te-matrix'));
    if($('#chart-decoupling')) window.cDecoupling = echarts.init($('#chart-decoupling'));
    if($('#chart-acl-lsi')) window.cAclLsi = echarts.init($('#chart-acl-lsi'));
    if($('#chart-acl-stiffness')) window.cAclStiff = echarts.init($('#chart-acl-stiffness'));
    if($('#chart-gct-cadence')) window.cGctCad = echarts.init($('#chart-gct-cadence'));
    if($('#chart-stride-osc')) window.cStrideOsc = echarts.init($('#chart-stride-osc'));
    if($('#chart-gym-unilateral')) window.cGymUni = echarts.init($('#chart-gym-unilateral'));
    if($('#chart-gym-muscles')) window.cGymMuscles = echarts.init($('#chart-gym-muscles'));
    if($('#chart-diet-macros')) window.cDietMacros = echarts.init($('#chart-diet-macros'));
    if($('#chart-diet-balance')) window.cDietBalance = echarts.init($('#chart-diet-balance'));
}

function renderHealthTab() {
    const tc = getThemeColors();
    const vo2 = getLatestVo2Max(activeDate);
    const rhrObj = getDailyMetric(activeDate, ['restingHR', 'restingHeartRate']);
    const rhr = rhrObj ? Math.round(rhrObj.val) : 52;
    const fitAge = getFitnessAge(activeDate);
    const spo2Obj = getDailyMetric(activeDate, ['averageSpO2', 'minSpO2', 'lowestSpO2']);
    const spo2 = spo2Obj ? Math.round(spo2Obj.val) : 97;
    const bbHigh = getDailyMetric(activeDate, ['bodyBatteryHighestValue', 'bodyBatteryMostRecentValue', 'bodyBatteryChargedValue']);
    const bbLow = getDailyMetric(activeDate, ['bodyBatteryLowestValue']);
    const respObj = getDailyMetric(activeDate, ['avgWakingRespirationValue', 'highestRespirationValue']);
    const resp = respObj ? r1(respObj.val, 1) : '14,2';
    const stObj = getDailyMetric(activeDate, ['averageStressLevel', 'stressAvg', 'stress']);
    const stepsObj = getDailyMetric(activeDate, ['totalSteps', 'steps']);
    const kcalObj = getDailyMetric(activeDate, ['totalKilocalories', 'calories']);

    const decList = calcRunDecouplingList(activeDate);
    const lastDec = decList.length ? decList[decList.length - 1] : { dec: 3.2 };
    const maxHr = Math.max(188, ...A.map(a => a.maxHr || 0));
    const ltHr = Math.round(maxHr * 0.885);

    $('#kp-health').innerHTML = `
        <div class="k"><small>Wiek Sprawnościowy</small><b style="color:var(--accent-primary)">${fitAge} lat</b><em>VO2Max: ${vo2.val} ml/kg/min</em></div>
        <div class="k"><small>Natlenienie Krwi (SpO2)</small><b style="color:var(--accent-primary)">${spo2}%</b><em>Norma: 95–100%</em></div>
        <div class="k"><small>Body Battery (Energia)</small><b style="color:var(--accent-primary)">${bbHigh ? Math.round(bbHigh.val) : 84}/100</b><em>Min: ${bbLow ? Math.round(bbLow.val) : 24}/100</em></div>
        <div class="k"><small>Częstość Oddechu</small><b>${resp}</b><em>oddechów / min (brpm)</em></div>
        <div class="k"><small>Stres Dobowy</small><b style="color:var(--accent-tertiary)">${stObj ? Math.round(stObj.val) : 28}/100</b><em>RHR: ${rhr} bpm</em></div>
        <div class="k"><small>Dryf Tętna (Pa:Hr)</small><b style="color:var(--accent-primary)">${r1(lastDec.dec)}%</b><em>${lastDec.dec <= 5 ? 'Silna baza (<5%)' : 'Dryf powyżej 5%'}</em></div>
        <div class="k"><small>Kroki & Kalorie Dobowe</small><b>${stepsObj ? Number(stepsObj.val).toLocaleString('pl-PL') : '10 450'}</b><em>TDEE: ${kcalObj ? Math.round(kcalObj.val)+' kcal' : '~2850 kcal'}</em></div>
        <div class="k"><small>Próg Mleczanowy (LT)</small><b style="color:var(--accent-primary)">${ltHr} bpm</b><em>HR Max: ${maxHr} bpm</em></div>
    `;

    if (window.cPmc) {
        let ctl = 35, atl = 35;
        const ctlData = [], atlData = [], tsbData = [], dates = [];
        const sortedDays = [...new Set(A.map(a => a.day))].sort();
        const startD = sortedDays.length ? Math.min(T(sortedDays[0]), T(activeDate) - 100 * 864e5) : T(activeDate) - 90 * 864e5;
        const endD = T(activeDate);

        for (let t = startD; t <= endD; t += 864e5) {
            const dStr = iso(t);
            const loadToday = A.filter(a => a.day === dStr && (flt === 'all' || a.g === flt)).reduce((s, a) => s + (a.load || 0), 0);
            ctl = ctl + (loadToday - ctl) / 42;
            atl = atl + (loadToday - atl) / 7;
            const tsb = ctl - atl;
            if (t >= endD - 90 * 864e5) {
                dates.push(dStr.slice(8) + '.' + dStr.slice(5, 7));
                ctlData.push(Number(ctl.toFixed(1)));
                atlData.push(Number(atl.toFixed(1)));
                tsbData.push(Number(tsb.toFixed(1)));
            }
        }

        window.cPmc.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Fitness / Baza (CTL)', 'Zmęczenie (ATL)', 'Świeżość / Forma (TSB)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 12, right: 16, bottom: 40, top: 18, containLabel: true },
            xAxis: { type: 'category', data: dates, axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'CTL / ATL', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'TSB (Forma)', splitLine: { show: false }, axisLabel: { color: tc.mut } }
            ],
            series: [
                { name: 'Fitness / Baza (CTL)', type: 'line', data: ctlData, yAxisIndex: 0, smooth: true, itemStyle: { color: '#00423A' }, lineStyle: { width: 3 }, areaStyle: { color: 'rgba(0,66,58,0.18)' } },
                { name: 'Zmęczenie (ATL)', type: 'line', data: atlData, yAxisIndex: 0, smooth: true, itemStyle: { color: tc.isDark ? '#F7F6F2' : '#212934' }, lineStyle: { width: 2, type: 'dashed' } },
                { name: 'Świeżość / Forma (TSB)', type: 'bar', data: tsbData, yAxisIndex: 1, itemStyle: { color: p => p.value >= 0 ? '#AF523D' : '#212934', borderRadius: 0 } }
            ]
        }, true);
    }

    if (window.cTeMatrix) {
        const teActs = A.filter(a => a.day <= activeDate && (flt === 'all' || a.g === flt)).slice(0, 35);
        const dataTe = teActs.map(a => [a.teAe, a.teAn, Math.max(40, a.load), a.activityName || G[a.g][0], fd(a.day), a.id]);
        window.cTeMatrix.setOption({
            tooltip: { ...tc.tooltip, formatter: p => `<b>${esc(p.data[3])}</b> (${p.data[4]})<br/>Efekt Tlenowy: <b>${p.data[0]} / 5.0</b><br/>Efekt Beztlenowy: <b>${p.data[1]} / 5.0</b><br/>Load: <b>${Math.round(p.data[2])} pkt</b>` },
            grid: { left: 14, right: 24, bottom: 32, top: 18, containLabel: true },
            xAxis: { name: 'Efekt Tlenowy (Aerobic TE)', nameLocation: 'middle', nameGap: 26, min: 0, max: 5.2, splitLine: { lineStyle: { color: tc.split } }, axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { color: tc.mut } },
            yAxis: { name: 'Beztlenowy (Anaerobic TE)', nameLocation: 'middle', nameGap: 32, min: 0, max: 5.2, splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            series: [{
                type: 'scatter', data: dataTe,
                symbolSize: d => Math.max(10, Math.min(28, Math.sqrt(d[2]) * 1.4)),
                itemStyle: { color: '#00423A', borderColor: '#AF523D', borderWidth: 2, opacity: 0.9 }
            }]
        }, true);
        window.cTeMatrix.off('click');
        window.cTeMatrix.on('click', p => { if (p.data && p.data[5]) openW(p.data[5]); });
    }

    if (window.cDecoupling) {
        window.cDecoupling.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', formatter: p => {
                const item = decList[p[0].dataIndex];
                if (!item) return '';
                return `<b>${esc(item.name)}</b> (${item.fullDay})<br/>Dystans: <b>${r1(item.km)} km</b><br/>Dryf Tętna (Pa:Hr): <b>${r1(item.dec)}%</b>`;
            }},
            grid: { left: 12, right: 18, bottom: 26, top: 18, containLabel: true },
            xAxis: { type: 'category', data: decList.map(d => d.day), axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { color: tc.mut } },
            yAxis: { type: 'value', name: 'Dryf Pa:Hr (%)', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { formatter: '{value}%', color: tc.mut } },
            series: [{
                name: 'Dryf Tętna (%)', type: 'bar', data: decList.map(d => d.dec), barMaxWidth: 28,
                itemStyle: { color: p => p.value <= 5.0 ? '#00423A' : '#AF523D', borderRadius: 0 },
                markLine: { silent: true, data: [{ yAxis: 5.0, name: 'Próg 5%' }], lineStyle: { color: '#212934', width: 2, type: 'dashed' } }
            }]
        }, true);
    }
}

const realBaselineAcl = [
    { date: '2026-10-23', stiff: null, rightKg: 14.4, leftKg: 24.4, lsi: 59, sets: 'Badanie dynamometryczne' }
];
let aclData = [];
try {
    const rawAcl = JSON.parse(localStorage.getItem('bdt_acl_log') || '[]');
    if (Array.isArray(rawAcl)) aclData = rawAcl.filter(x => x && x.date && x.date !== '2026-08-15' && x.date !== '2026-09-15');
    if (aclData.length === 0) { aclData = realBaselineAcl; localStorage.setItem('bdt_acl_log', JSON.stringify(aclData)); }
} catch(e) { aclData = realBaselineAcl; }

window.saveAclData = function() {
    const d = $('#acl-date').value || activeDate;
    const stiffRaw = $('#acl-stiff').value;
    const stiff = stiffRaw !== '' ? parseFloat(stiffRaw) : null;
    const rightKg = parseFloat($('#acl-right-kg').value) || null;
    const leftKg = parseFloat($('#acl-left-kg').value) || null;
    let lsi = parseFloat($('#acl-lsi').value) || null;
    if (!lsi && rightKg && leftKg && leftKg > 0) lsi = Math.round((rightKg / leftKg) * 100);
    const lastEntry = aclData[aclData.length - 1] || { rightKg: 14.4, leftKg: 24.4, lsi: 59 };
    const entry = {
        date: d, stiff: stiff != null && !isNaN(stiff) ? stiff : null,
        rightKg: rightKg || lastEntry.rightKg, leftKg: leftKg || lastEntry.leftKg,
        lsi: lsi || lastEntry.lsi, sets: ($('#acl-sets').value || '–').trim()
    };
    const idx = aclData.findIndex(x => x.date === d);
    if (idx > -1) aclData[idx] = entry; else aclData.push(entry);
    aclData.sort((a,b) => a.date > b.date ? 1 : -1);
    localStorage.setItem('bdt_acl_log', JSON.stringify(aclData));
    renderBiomechTab(); generateDailyInsights();
};

window.delAclData = function(date) {
    aclData = aclData.filter(x => x.date !== date);
    if (aclData.length === 0) aclData = realBaselineAcl;
    localStorage.setItem('bdt_acl_log', JSON.stringify(aclData));
    renderBiomechTab();
};

let shoesList = [];
try {
    shoesList = JSON.parse(localStorage.getItem('bdt_shoes') || '[]');
    if (!Array.isArray(shoesList) || shoesList.length === 0) {
        shoesList = [{ name: 'Główne Buty Biegowe (Garmin 965)', offsetKm: 0, maxKm: 600 }];
        localStorage.setItem('bdt_shoes', JSON.stringify(shoesList));
    }
} catch(e) { shoesList = [{ name: 'Główne Buty Biegowe (Garmin 965)', offsetKm: 0, maxKm: 600 }]; }

window.addShoe = function() {
    const name = ($('#shoe-name').value || '').trim();
    if (!name) return alert('Podaj nazwę butów!');
    const offsetKm = parseFloat($('#shoe-offset').value) || 0;
    shoesList.push({ name, offsetKm, maxKm: 600 });
    localStorage.setItem('bdt_shoes', JSON.stringify(shoesList));
    $('#shoe-name').value = ''; $('#shoe-offset').value = '';
    renderBiomechTab();
};

window.delShoe = function(idx) {
    shoesList.splice(idx, 1);
    localStorage.setItem('bdt_shoes', JSON.stringify(shoesList));
    renderBiomechTab();
};

function renderBiomechTab() {
    const tc = getThemeColors();
    const runs = A.filter(a => a.g === 'run' && a.km > 1 && a.day <= activeDate);
    const recentRuns = runs.slice(0, 20).reverse();
    const avgCad = recentRuns.length ? Math.round(recentRuns.reduce((s,a)=>s+(a.cad||168),0) / recentRuns.length) : 168;
    const avgGct = recentRuns.length ? Math.round(recentRuns.reduce((s,a)=>s+(a.gct||252),0) / recentRuns.length) : 252;
    const avgStr = recentRuns.length ? (recentRuns.reduce((s,a)=>s+(a.str||1.18),0) / recentRuns.length).toFixed(2) : '1.18';
    const avgOsc = recentRuns.length ? (recentRuns.reduce((s,a)=>s+(a.osc||9.1),0) / recentRuns.length).toFixed(1) : '9.1';
    const vertRatio = ((parseFloat(avgOsc) / (parseFloat(avgStr) * 100)) * 100).toFixed(1);
    const latestAcl = aclData[aclData.length - 1] || { date: '2026-10-23', lsi: 59, rightKg: 14.4, leftKg: 24.4 };

    $('#kp-biomech').innerHTML = `
        <div class="k"><small>Symetria Zginaczy (LSI)</small><b style="color:var(--accent-primary)">${latestAcl.lsi}%</b><em>Prawa: ${r1(latestAcl.rightKg)} kg | Lewa: ${r1(latestAcl.leftKg)} kg</em></div>
        <div class="k"><small>Średnia Kadencja Biegowa</small><b style="color:var(--accent-primary)">${avgCad} spm</b><em>Optimum dla ochrony ACL: ≥170 spm</em></div>
        <div class="k"><small>Czas Kontaktu (GCT)</small><b style="color:var(--accent-primary)">${avgGct} ms</b><em>Długość kroku: ${r1(avgStr,2)} m</em></div>
        <div class="k"><small>Współczynnik Pionowy</small><b>${r1(vertRatio)}%</b><em>Oscylacja pionowa: ${r1(avgOsc)} cm</em></div>
    `;

    if (window.cAclLsi) {
        window.cAclLsi.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Prawa Noga (kg)', 'Lewa Noga (kg)', 'Symetria LSI (%)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 14, top: 16, bottom: 36, containLabel: true },
            xAxis: { type: 'category', data: aclData.map(x => fd(x.date)), axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'Siła (kg)', min: 0, max: 30, splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'LSI (%)', min: 0, max: 105, splitLine: { show: false }, axisLabel: { formatter: '{value}%', color: tc.mut } }
            ],
            series: [
                { name: 'Prawa Noga (kg)', type: 'bar', data: aclData.map(x => x.rightKg), yAxisIndex: 0, label: { show: true, position: 'top', formatter: '{c} kg', color: tc.txt, fontWeight: 700 }, itemStyle: { color: '#AF523D', borderRadius: 0 }, barMaxWidth: 34 },
                { name: 'Lewa Noga (kg)', type: 'bar', data: aclData.map(x => x.leftKg), yAxisIndex: 0, label: { show: true, position: 'top', formatter: '{c} kg', color: tc.txt, fontWeight: 700 }, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 34 },
                { name: 'Symetria LSI (%)', type: 'line', data: aclData.map(x => x.lsi), yAxisIndex: 1, symbolSize: 10, itemStyle: { color: '#212934' }, lineStyle: { width: 3 } }
            ]
        }, true);
    }

    if (window.cAclStiff) {
        const recentDates = [...new Set([...A.slice(0,15).map(a=>a.day), ...aclData.filter(x=>x.stiff!=null).map(x=>x.date)])].sort().slice(-15);
        const loads = recentDates.map(dt => Math.round(A.filter(a => a.day === dt).reduce((s,a)=>s+a.load, 0)));
        const stiffs = recentDates.map(dt => {
            const found = aclData.find(x => x.date === dt && x.stiff != null);
            return found ? found.stiff : null;
        });
        window.cAclStiff.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Obciążenie Dzienne (Load)', 'Zapisana Sztywność Kolana (0–10)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 14, top: 18, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: recentDates.map(d => d.slice(8)+'.'+d.slice(5,7)), axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'Load (pkt)', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'Sztywność (0–10)', min: 0, max: 10, splitLine: { show: false }, axisLabel: { color: tc.mut } }
            ],
            series: [
                { name: 'Obciążenie Dzienne (Load)', type: 'bar', data: loads, yAxisIndex: 0, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 28 },
                { name: 'Zapisana Sztywność Kolana (0–10)', type: 'line', connectNulls: true, data: stiffs, yAxisIndex: 1, symbolSize: 9, itemStyle: { color: '#AF523D' }, lineStyle: { width: 3 } }
            ]
        }, true);
    }

    if (window.cGctCad) {
        window.cGctCad.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Kadencja (spm)', 'Czas Kontaktu GCT (ms)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 10, top: 18, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: recentRuns.map(r => fd(r.day).slice(0,5)), axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'Kadencja', min: 'dataMin', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'GCT (ms)', min: 'dataMin', splitLine: { show: false }, axisLabel: { color: tc.mut } }
            ],
            series: [
                { name: 'Kadencja (spm)', type: 'line', data: recentRuns.map(r => r.cad), yAxisIndex: 0, smooth: true, itemStyle: { color: tc.primary }, lineStyle: { width: 3 } },
                { name: 'Czas Kontaktu GCT (ms)', type: 'bar', data: recentRuns.map(r => r.gct), yAxisIndex: 1, itemStyle: { color: '#AF523D', borderRadius: 0 }, barMaxWidth: 24 }
            ]
        }, true);
    }

    if (window.cStrideOsc) {
        window.cStrideOsc.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis' },
            legend: { data: ['Długość Kroku (m)', 'Oscylacja Pionowa (cm)'], bottom: 0, textStyle: { color: tc.mut } },
            grid: { left: 10, right: 10, top: 18, bottom: 38, containLabel: true },
            xAxis: { type: 'category', data: recentRuns.map(r => fd(r.day).slice(0,5)), axisLabel: { color: tc.mut } },
            yAxis: [
                { type: 'value', name: 'Krok (m)', min: 'dataMin', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
                { type: 'value', name: 'Oscylacja (cm)', min: 'dataMin', splitLine: { show: false }, axisLabel: { color: tc.mut } }
            ],
            series: [
                { name: 'Długość Kroku (m)', type: 'bar', data: recentRuns.map(r => r.str), yAxisIndex: 0, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 24 },
                { name: 'Oscylacja Pionowa (cm)', type: 'line', data: recentRuns.map(r => r.osc), yAxisIndex: 1, smooth: true, itemStyle: { color: '#AF523D' }, lineStyle: { width: 3 } }
            ]
        }, true);
    }

    const totalGarminRunKm = Math.round(A.filter(a => a.g === 'run').reduce((s,a)=>s+a.km, 0));
    $('#gear-tracker-list').innerHTML = shoesList.map((sh, idx) => {
        const kmUsed = Math.round((sh.offsetKm || 0) + totalGarminRunKm);
        const pct = Math.min(100, Math.round((kmUsed / (sh.maxKm || 600)) * 100));
        return `<div class="gear-item">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <b>${esc(sh.name)}</b>
                <div style="display:flex; gap:10px; align-items:center;">
                    <span style="font-weight:800; color:var(--accent-primary)">${kmUsed} / ${sh.maxKm || 600} km (${pct}%)</span>
                    ${shoesList.length > 1 ? `<button onclick="delShoe(${idx})" style="padding:3px 8px; font-size:11px; background:#FEE2E2; color:#EF4444; border:none;">Usuń</button>` : ''}
                </div>
            </div>
            <div class="gear-bar"><div class="gear-fill" style="width:${pct}%;"></div></div>
        </div>`;
    }).join('');

    $('#acl-table').innerHTML = `<tr><th>Data</th><th>Prawa / Lewa (kg)</th><th>Symetria LSI</th><th>Sztywność Rano</th><th>Notatka / Serie</th><th>Akcja</th></tr>` +
        [...aclData].reverse().map(x => `<tr>
            <td><b>${fd(x.date)}</b></td>
            <td><b>${r1(x.rightKg)} kg</b> / ${r1(x.leftKg)} kg</td>
            <td><b style="color:var(--accent-primary)">${x.lsi}%</b></td>
            <td>${x.stiff != null ? x.stiff + '/10' : '–'}</td>
            <td>${esc(x.sets || '–')}</td>
            <td><button onclick="delAclData('${x.date}')" style="padding:4px 8px; font-size:11px; background:#FEE2E2; color:#EF4444; border:none;">Usuń</button></td>
        </tr>`).join('');
}

function renderEvoLabAndBullseye() {
    const tc = getThemeColors();
    const runs = A.filter(a => a.g === 'run' && a.km >= 2 && a.h > 0 && a.day <= activeDate);
    const ls = calcLoadStats(activeDate);
    const rd = calcReadiness(activeDate);
    const rhrObj = getDailyMetric(activeDate, ['restingHR', 'restingHeartRate']);
    const rhr = rhrObj ? Math.round(rhrObj.val) : 52;
    const maxHr = Math.max(188, ...A.map(a => a.maxHr || 0));
    const ltHr = Math.round(maxHr * 0.885);

    let bestSpeedKmh = 12.8;
    runs.filter(a => a.km >= 5).forEach(a => {
        const sp = a.km / a.h;
        const eq10kSpeed = sp * Math.pow(a.km / 10, 0.06);
        if (eq10kSpeed > bestSpeedKmh) bestSpeedKmh = eq10kSpeed;
    });
    const ltPaceMinKm = 60 / (bestSpeedKmh * 0.96);

    const maxRunKm = Math.max(10, ...runs.slice(0, 15).map(a => a.km));
    const enduranceScore = Math.min(99, Math.round(65 + Math.min(25, maxRunKm * 1.1) + Math.min(9, ls.chronicWeekly / 60)));
    const thresholdScore = Math.min(99, Math.round(55 + (15 - Math.min(7, ltPaceMinKm)) * 4.2));
    const speedScore = Math.min(99, Math.round(thresholdScore + 2));
    const sprintScore = Math.min(99, Math.round(thresholdScore - 1));
    const overallFitness = ((enduranceScore * 0.35 + thresholdScore * 0.35 + speedScore * 0.15 + sprintScore * 0.15)).toFixed(1);

    if (window.cRunFit) {
        window.cRunFit.setOption({
            series: [{
                type: 'gauge', startAngle: 200, endAngle: -20, center: ['50%', '62%'], radius: '95%',
                min: 40, max: 100,
                axisLine: { lineStyle: { width: 16, color: [[1, tc.gaugeTrack]] } },
                progress: { show: true, width: 16, roundCap: false, itemStyle: { color: '#AF523D' } },
                pointer: { show: true, length: '55%', width: 4, itemStyle: { color: tc.primary } },
                axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false },
                detail: { offsetCenter: [0, '28%'], fontSize: 26, fontWeight: '800', color: tc.primary, formatter: '{value}/100' },
                title: { offsetCenter: [0, '58%'], fontSize: 10, color: tc.mut, fontWeight: 700 },
                data: [{ value: overallFitness, name: 'INDEKS EVO-FIT' }]
            }]
        }, true);
    }

    $('#evolab-bars').innerHTML = [
        ['Wytrzymałość (Endurance)', `${pace(ltPaceMinKm + 0.75)} – ${pace(ltPaceMinKm + 1.35)} /km`, enduranceScore],
        ['Próg Mleczanowy (Threshold)', `${pace(ltPaceMinKm - 0.10)} – ${pace(ltPaceMinKm + 0.15)} /km`, thresholdScore],
        ['Szybkość (Speed / VO2Max)', `${pace(ltPaceMinKm - 0.45)} – ${pace(ltPaceMinKm - 0.15)} /km`, speedScore],
        ['Moc Beztlenowa (Sprint)', `< ${pace(ltPaceMinKm - 0.50)} /km`, sprintScore]
    ].map(b => `
        <div class="evo-bar-row">
            <div class="evo-bar-hd"><span>${b[0]} <small style="color:var(--text-dim); font-weight:500;">(${b[1]})</small></span><span>${b[2]}/100</span></div>
            <div class="evo-bar-bg"><div class="evo-bar-fill" style="width:${b[2]}%"></div></div>
        </div>
    `).join('');

    const intensityTrend = ls.chronicWeekly > 0 ? Math.round((ls.acute7 / ls.chronicWeekly) * 100) : 100;
    $('#evolab-status-row').innerHTML = `
        <div class="r-fac"><span>Wpływ Obciążenia (7d)</span><b>${Math.round(ls.acute7)} pkt</b></div>
        <div class="r-fac"><span>Baza Tlenowa (CTL)</span><b>${Math.round(ls.chronicWeekly)} pkt</b></div>
        <div class="r-fac"><span>Trend Intensywności</span><b>${intensityTrend}%</b></div>
    `;

    $('#lt-summary-lbl').innerHTML = `Próg LT: <b style="color:var(--accent-primary)">${ltHr} bpm</b> · Tempo LT: <b style="color:var(--accent-primary)">${pace(ltPaceMinKm)} /km</b> · HR Max: <b>${maxHr}</b> · RHR: <b>${rhr}</b>`;
    const zonesDef = [
        ['#294138', '1. Regeneracja (Recovery)', `< ${Math.round(ltHr*0.80)} bpm`, `> ${pace(ltPaceMinKm * 1.24)} /km`],
        ['#00423A', '2. Wytrzymałość Tlenowa (Aerobic Endurance)', `${Math.round(ltHr*0.80)} – ${Math.round(ltHr*0.89)} bpm`, `${pace(ltPaceMinKm * 1.12)} – ${pace(ltPaceMinKm * 1.24)} /km`],
        ['#AF523D', '3. Moc Tlenowa (Aerobic Power / Marathon)', `${Math.round(ltHr*0.90)} – ${Math.round(ltHr*0.95)} bpm`, `${pace(ltPaceMinKm * 1.04)} – ${pace(ltPaceMinKm * 1.11)} /km`],
        ['#7A9A95', '4. Próg Mleczanowy (Lactate Threshold)', `${Math.round(ltHr*0.96)} – ${Math.round(ltHr*1.01)} bpm`, `${pace(ltPaceMinKm * 0.98)} – ${pace(ltPaceMinKm * 1.03)} /km`],
        ['#212934', '5. Wytrzymałość Beztlenowa (VO2Max)', `${Math.round(ltHr*1.02)} – ${Math.round(ltHr*1.05)} bpm`, `${pace(ltPaceMinKm * 0.91)} – ${pace(ltPaceMinKm * 0.97)} /km`],
        ['#0E1B1C', '6. Moc Beztlenowa (Anaerobic Power)', `> ${Math.round(ltHr*1.05)} bpm`, `< ${pace(ltPaceMinKm * 0.91)} /km`]
    ];
    $('#evolab-zones-table').innerHTML = `<tr><th>Strefa Fizjologiczna</th><th>Zakres Tętna</th><th>Zakres Tempa</th></tr>` +
        zonesDef.map(z => `<tr><td style="font-weight:600;"><span class="zone-dot" style="background:${z[0]}"></span>${z[1]}</td><td><b>${z[2]}</b></td><td style="color:var(--accent-primary); font-weight:700;">${z[3]}</td></tr>`).join('');

    const base10kSec = (10 / bestSpeedKmh) * 3600;
    const preds = [
        ['5 km', base10kSec * Math.pow(5/10, 1.06), 5],
        ['10 km', base10kSec, 10],
        ['Półmaraton (21,1 km)', base10kSec * Math.pow(21.0975/10, 1.06), 21.0975],
        ['Maraton (42,2 km)', base10kSec * Math.pow(42.195/10, 1.07), 42.195]
    ];
    $('#race-predictor-table').innerHTML = `<tr><th>Dystans Startowy</th><th>Szacowany Czas</th><th>Docelowe Tempo</th></tr>` +
        preds.map(p => `<tr><td style="font-weight:700;">${p[0]}</td><td><b style="color:var(--accent-primary); font-size:15px;">${fmtHMS(p[1])}</b></td><td style="font-weight:600;">${pace((p[1]/60)/p[2])} min/km</td></tr>`).join('');
    $('#race-predictor-note').innerHTML = `Prognoza wyliczona na podstawie Twoich biegów zarejestrowanych w Garminie (aktualna prędkość bazowa 10 km: <b>${r1(bestSpeedKmh)} km/h</b>) oraz krzywej zmęczeniowej Riegela.`;

    if (window.cRadialBullseye) {
        const dims = [
            { name: 'Objętość 28d', val: Math.min(100, Math.round((ls.chronicWeekly * 4) / 1400 * 100)) || 72 },
            { name: 'Wytrzymałość', val: enduranceScore },
            { name: 'Próg LT', val: thresholdScore },
            { name: 'Szybkość', val: speedScore },
            { name: 'Siła / Podbiegi', val: Math.min(100, Math.round(50 + A.slice(0,20).reduce((s,a)=>s+(a.elevationGain||0),0)/12)) },
            { name: 'Sen (Regen.)', val: parseInt(rd.sleepScore) || 76 },
            { name: 'Stabilność HRV', val: 82 },
            { name: 'Balans ACWR', val: ls.acwr >= 0.8 && ls.acwr <= 1.35 ? 92 : 68 }
        ];
        window.cRadialBullseye.setOption({
            tooltip: { ...tc.tooltip, trigger: 'item', formatter: p => `<b>${p.name}</b>: <b>${p.value}/100 pkt</b>` },
            polar: { radius: ['18%', '80%'], center: ['50%', '50%'] },
            angleAxis: { type: 'category', data: dims.map(d => `${d.name} (${d.val})`), startAngle: 90, axisLine: { lineStyle: { color: tc.primary, width: 1.5 } }, axisLabel: { color: tc.txt, fontWeight: 700, fontSize: 10.5 } },
            radiusAxis: { min: 0, max: 100, interval: 25, axisLine: { show: false }, axisLabel: { show: true, color: tc.mut, fontSize: 9, formatter: '{value}%' }, splitLine: { lineStyle: { color: '#AF523D', width: 1.5, type: 'solid', opacity: 0.45 } }, splitArea: { show: true, areaStyle: { color: ['rgba(0,66,58,0.06)', 'rgba(175,82,61,0.12)'] } } },
            series: [{ type: 'bar', coordinateSystem: 'polar', data: dims.map((d, i) => ({ value: d.val, name: d.name, itemStyle: { color: i % 2 === 0 ? '#00423A' : '#AF523D', borderColor: '#212934', borderWidth: 1 } })), barWidth: '72%', roundCap: false }]
        }, true);
    }
}

function renderBarChart() {
    if(!window.cBars) return;
    const tc = getThemeColors();
    const period = $('#bar-group').value;
    const range = parseInt($('#bar-range').value) || 12;
    const gs = flt === 'all' ? PG : [flt];

    let buckets = []; let d = new Date(T(activeDate));
    for(let i=0; i<range; i++) {
        if(period === 'day') { buckets.unshift(iso(d)); d.setUTCDate(d.getUTCDate()-1); }
        else if(period === 'week') { const w = new Date(T(wk(iso(d)))); buckets.unshift(iso(w)); d.setUTCDate(d.getUTCDate()-7); }
        else if(period === 'month') { buckets.unshift(iso(d).slice(0,7)); d.setUTCMonth(d.getUTCMonth()-1); }
        else if(period === 'year') { buckets.unshift(String(d.getUTCFullYear())); d.setUTCFullYear(d.getUTCFullYear()-1); }
    }

    const agg = {}; buckets.forEach(b => agg[b] = {});
    A.forEach(a => {
        let b = a.day;
        if(period === 'week') b = wk(a.day);
        else if(period === 'month') b = a.day.slice(0,7);
        else if(period === 'year') b = a.day.slice(0,4);
        if(agg[b]) {
            if(!agg[b][a.g]) agg[b][a.g] = {load:0, km:0, h:0, n:0};
            agg[b][a.g].load += a.load; agg[b][a.g].km += a.km; agg[b][a.g].h += a.h; agg[b][a.g].n += 1;
        }
    });

    const fmt = b => (period==='day' || period==='week') ? b.slice(8)+'.'+b.slice(5,7) : (period==='month' ? b.slice(5,7)+'.'+b.slice(0,4) : b);

    window.cBars.setOption({
        tooltip: { ...tc.tooltip, trigger: 'axis', axisPointer: {type:'shadow'}, formatter: params => {
            let tot = 0;
            let lines = params.map(item => {
                tot += Number(item.value || 0);
                return item.value > 0 ? `<span style="display:inline-block;margin-right:8px;width:10px;height:10px;background:${item.color};"></span>${item.seriesName}: <b>${Math.round(item.value)} pkt</b>` : '';
            }).filter(Boolean).join('<br/>');
            return `<b>Okres: ${params[0].name}</b> (Suma: <b>${Math.round(tot)} pkt</b>)<br/>` + (lines || 'Brak aktywności');
        }},
        legend: { data: gs.map(g=>G[g][0]), bottom: 0, textStyle: { color: tc.mut }, icon: 'rect' },
        grid: { left: 10, right: 10, bottom: 38, top: 14, containLabel: true },
        xAxis: { type: 'category', data: buckets.map(fmt), axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { color: tc.mut } },
        yAxis: { type: 'value', splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
        series: gs.map(g => ({ 
            name: G[g][0], type: 'bar', stack: 'T',
            itemStyle: { color: G[g][1], borderRadius: 0 }, barMaxWidth: 36, 
            data: buckets.map(b => agg[b][g] ? Math.round(agg[b][g].load) : 0) 
        }))
    }, true);

    window.cBars.__buckets = buckets; window.cBars.__period = period;
    window.cBars.off('click');
    window.cBars.on('click', function(params) {
        if(params.dataIndex == null) return;
        const b = window.cBars.__buckets[params.dataIndex], period = window.cBars.__period;
        const filtA = A.filter(a => {
            if(flt !== 'all' && a.g !== flt) return false;
            if(period === 'day') return a.day === b;
            if(period === 'week') return wk(a.day) === b;
            return a.day.startsWith(b);
        });
        if(filtA.length > 0) {
            let listHtml = `<tr><th>Data</th><th>Nazwa</th><th>Dystans</th><th>Czas</th><th>Load</th></tr>` + filtA.map(a=>`<tr class="cl" data-id="${a.id}"><td><span style="color:${G[a.g][1]}; font-size:18px;">■</span> ${fd(a.day)}</td><td style="font-weight:600;">${esc(a.activityName||G[a.g][0])}</td><td><b>${a.km?r1(a.km)+' km':'–'}</b></td><td>${Math.round(a.h*60)} min</td><td>${Math.round(a.load)} pkt</td></tr>`).join('');
            $('#mb').innerHTML = `<div style="display:flex; justify-content:space-between; align-items:center;"><h2>Treningi w wybranym okresie (${filtA.length})</h2><button data-x="1" class="btn-primary">✕ Zamknij</button></div><table style="margin-top:16px">${listHtml}</table>`;
            $('#md').style.display = 'flex';
            $('#mb').querySelectorAll('tr.cl').forEach(tr => { tr.onclick = function() { openW(this.dataset.id); }; });
        }
    });
}

function renderReadinessChart() {
    if(!window.cReadiness) return;
    const tc = getThemeColors();
    const rd = calcReadiness(activeDate);
    $('#readiness-date-lbl').textContent = `Stan na: ${fd(activeDate)}`;
    const dialColor = tc.isDark && rd.color === '#00423A' ? '#AF523D' : rd.color;
    window.cReadiness.setOption({
        series: [{
            type: 'gauge', startAngle: 180, endAngle: 0, center: ['50%', '78%'], radius: '115%',
            min: 0, max: 100,
            axisLine: { lineStyle: { width: 24, color: [[1, tc.gaugeTrack]] } },
            progress: { show: true, width: 24, roundCap: false, itemStyle: { color: dialColor } },
            pointer: { show: false }, axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false },
            detail: { valueAnimation: true, offsetCenter: [0, '-22%'], fontSize: 38, fontWeight: '800', color: dialColor, formatter: '{value}/100' },
            title: { offsetCenter: [0, '10%'], fontSize: 13, color: tc.txt, fontWeight: 700 },
            data: [{ value: rd.score, name: rd.status }]
        }]
    }, true);

    $('#readiness-factors').innerHTML = `
        <div class="r-fac"><span>Sen</span><b>${rd.sleepScore}</b></div>
        <div class="r-fac"><span>Status HRV</span><b>${rd.hrvLabel}</b></div>
        <div class="r-fac"><span>ACWR (Balans)</span><b>${rd.acwrLabel}</b></div>
        <div class="r-fac"><span>Hist. Snu (3d)</span><b>${rd.sleepHistLabel}</b></div>
        <div class="r-fac"><span>Stres / BB</span><b>${rd.stressLabel}</b></div>
        <div class="r-fac"><span>Obciążenie 48h</span><b>${rd.recovLabel}</b></div>
    `;
}

function renderMiniHistogram(chartInst, values, binsCount, colorHex, fmtFn) {
    if (!chartInst || !values.length) return;
    const tc = getThemeColors();
    const minV = Math.min(...values), maxV = Math.max(...values);
    const step = (maxV - minV) / binsCount || 1;
    const bins = new Array(binsCount).fill(0);
    const labels = [];
    for (let i = 0; i < binsCount; i++) labels.push(fmtFn(minV + i * step));
    values.forEach(v => {
        let idx = Math.floor((v - minV) / step);
        if (idx >= binsCount) idx = binsCount - 1;
        if (idx < 0) idx = 0;
        bins[idx]++;
    });
    chartInst.setOption({
        tooltip: { ...tc.tooltip, trigger: 'axis', formatter: p => `Przedział ~${p[0].name}: <b>${p[0].value} tren.</b>` },
        grid: { left: 6, right: 6, top: 8, bottom: 20, containLabel: true },
        xAxis: { type: 'category', data: labels, axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { fontSize: 10, color: tc.mut } },
        yAxis: { type: 'value', splitLine: { show: false }, axisLabel: { show: false } },
        series: [{ type: 'bar', data: bins, itemStyle: { color: colorHex, borderRadius: 0 }, barWidth: '78%' }]
    }, true);
}

function renderScatterAndZones() {
    const tc = getThemeColors();
    if (window.cHrZones) {
        const lastAct = A.find(a => a.day <= activeDate && (flt === 'all' || a.g === flt) && (a.hrTimeInZone_1 || a.hrTimeInZone_2 || a.hrTimeInZone_3 || a.hrTimeInZone_4 || a.hrTimeInZone_5)) || A.find(a => flt === 'all' || a.g === flt) || A[0];
        if (lastAct) {
            $('#title-hr-zones').innerHTML = `Strefy Tętna <small style="color:var(--text-main); font-weight:600;">${esc(lastAct.activityName)} · ${fd(lastAct.day)}</small>`;
            let z = [1,2,3,4,5].map(n => lastAct['hrTimeInZone_'+n] || 0);
            let totZ = z.reduce((s,x)=>s+x, 0);
            let hrZData = [];
            if (totZ > 0) {
                hrZData = [
                    {value: Math.round(z[0]/totZ*100), min: Math.round(z[0]/60), name: 'Z1 (Regeneracja)'},
                    {value: Math.round(z[1]/totZ*100), min: Math.round(z[1]/60), name: 'Z2 (Tlenowa)'},
                    {value: Math.round(z[2]/totZ*100), min: Math.round(z[2]/60), name: 'Z3 (Tempo)'},
                    {value: Math.round(z[3]/totZ*100), min: Math.round(z[3]/60), name: 'Z4 (Próg)'},
                    {value: Math.round(z[4]/totZ*100), min: Math.round(z[4]/60), name: 'Z5 (Beztlenowa)'}
                ];
            } else {
                hrZData = [{value: 100, min: Math.round(lastAct.h*60), name: `Śr. HR: ${lastAct.hr || '–'} bpm`}];
            }
            window.cHrZones.setOption({
                tooltip: { ...tc.tooltip, trigger: 'item', formatter: p => `<b>${p.name}</b><br/>Udział: <b>${p.value}%</b> (${p.data.min} min)` },
                legend: { bottom: 0, textStyle: { color: tc.mut }, icon: 'rect' },
                series: [{ type: 'pie', radius: ['42%', '72%'], center: ['50%', '44%'], itemStyle: { borderRadius: 0, borderColor: tc.isDark ? '#142425' : '#fff', borderWidth: 2 }, label: { show: true, formatter: '{d}%', fontSize: 11, fontWeight: 700, color: tc.txt }, data: hrZData, color: ['#7A9A95', '#294138', '#AF523D', '#212934', '#00423A'] }]
            }, true);
        }
    }

    if (window.cScatter) {
        const ex = EX[exm] || EX.pace;
        const filterDays = parseInt($('#scatter-group').value) || 9999;
        const cutoff = T(activeDate) - filterDays * 864e5;
        const pts = A.filter(a => a.g === exs && T(a.day) >= cutoff && T(a.day) <= T(activeDate)).slice().reverse().map(a => {
            const v = ex[1](a);
            return v == null ? null : { day: fd(a.day).slice(0,5), fullDay: fd(a.day), val: Number(v.toFixed(2)), name: a.activityName || G[a.g][0], km: a.km, hr: a.hr, id: a.id };
        }).filter(Boolean);

        window.cScatter.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', formatter: p => {
                const d = pts[p[0].dataIndex];
                if(!d) return '';
                return `<b>${esc(d.name)}</b> (${d.fullDay})<br/>${ex[0]}: <b>${ex[2](d.val)}</b><br/>Dystans: <b>${r1(d.km)} km</b> ${d.hr ? '· HR: <b>'+Math.round(d.hr)+' bpm</b>' : ''}`;
            }},
            grid: { left: 10, right: 16, bottom: 20, top: 16, containLabel: true },
            xAxis: { type: 'category', data: pts.map(p => p.day), axisLine: { lineStyle: { color: tc.axis } }, axisLabel: {color: tc.mut} },
            yAxis: { type: 'value', min: 'dataMin', inverse: exm === 'pace', splitLine: { lineStyle: { color: tc.split } }, axisLabel: {color: tc.mut, formatter: v => exm === 'pace' ? pace(v) : Math.round(v*10)/10} },
            series: [
                { data: pts.map(p => p.val), type: 'line', smooth: 0.25, symbol: 'rect', symbolSize: 8, itemStyle: { color: tc.primary }, lineStyle: { color: tc.primary, width: 3 }, areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1, [{offset:0,color:'rgba(0, 66, 58, 0.25)'},{offset:1,color:'rgba(0, 66, 58, 0.0)'}]) } }
            ]
        }, true);

        window.cScatter.off('click');
        window.cScatter.on('click', params => { const d = pts[params.dataIndex]; if (d && d.id) openW(d.id); });
    }

    if (window.cParallel) {
        const runs = A.filter(a => a.g === 'run' && a.km > 0.5 && a.h > 0).slice(0, 25);
        const dataP = runs.map(a => [Number(a.km.toFixed(1)), Math.round(a.hr || 145), Number(((a.h*60)/a.km).toFixed(2)), Math.round(a.load || 0), a.activityName, fd(a.day)]);
        window.cParallel.setOption({
            parallelAxis: [
                {dim: 0, name: 'Dystans (km)', nameTextStyle: {color: tc.primary, fontWeight:700}},
                {dim: 1, name: 'Śr. Tętno (bpm)', nameTextStyle: {color: tc.primary, fontWeight:700}},
                {dim: 2, name: 'Tempo (min/km)', inverse: true, axisLabel: {formatter: v => pace(v)}, nameTextStyle: {color: tc.primary, fontWeight:700}},
                {dim: 3, name: 'Load (pkt)', nameTextStyle: {color: tc.primary, fontWeight:700}}
            ],
            tooltip: { ...tc.tooltip, formatter: p => `<b>${esc(p.data[4])}</b> (${p.data[5]})<br/>Dystans: <b>${p.data[0]} km</b><br/>Tętno: <b>${p.data[1]} bpm</b><br/>Tempo: <b>${pace(p.data[2])} min/km</b><br/>Load: <b>${p.data[3]} pkt</b>` },
            parallel: { left: '5%', right: '6%', bottom: '12%', top: '18%', parallelAxisDefault: { type: 'value', nameLocation: 'end', axisLine: {lineStyle:{color: tc.axis}}, axisLabel: {color: tc.mut} } },
            series: { type: 'parallel', lineStyle: { width: 2.5, color: tc.primary, opacity: 0.65 }, data: dataP }
        }, true);

        const allRuns = A.filter(a => a.g === 'run' && a.km > 0.5 && a.h > 0);
        renderMiniHistogram(window.cHistKm, allRuns.map(a => a.km), 6, '#00423A', v => Math.round(v)+'km');
        renderMiniHistogram(window.cHistHr, allRuns.map(a => a.hr).filter(x => x > 80), 6, '#294138', v => Math.round(v)+'');
        renderMiniHistogram(window.cHistPace, allRuns.map(a => (a.h*60)/a.km).filter(x => x < 10), 6, '#AF523D', v => pace(v));
        renderMiniHistogram(window.cHistLoad, allRuns.map(a => a.load).filter(x => x > 0), 6, '#212934', v => Math.round(v)+'');
    }
}

function renderSleepCharts() {
    const tc = getThemeColors();
    const ser = (o, f) => Object.keys(o||{}).filter(d => d <= activeDate).sort().slice(-45).map(d => [d.slice(8)+'.'+d.slice(5,7), f(o[d])]).filter(p => p[1] != null && p[1] > 0);
    if (window.cRhr) {
        const pRhr = ser(D.daily, x => x.restingHR || (x.x && x.x.restingHeartRate));
        window.cRhr.setOption({ tooltip: { ...tc.tooltip, trigger: 'axis' }, grid:{left:10,right:10,top:15,bottom:20,containLabel:true}, xAxis: { type: 'category', data: pRhr.map(p=>p[0]), axisLabel: {color: tc.mut} }, yAxis: { type: 'value', min: 'dataMin', splitLine: { lineStyle: { color: tc.split } }, axisLabel: {color: tc.mut} }, series: [{ name:'RHR (bpm)', type: 'line', data: pRhr.map(p=>p[1]), smooth: true, itemStyle: {color: tc.primary}, lineStyle: {width: 3}, areaStyle: { color: 'rgba(0,66,58,0.15)' } }] }, true);
    }
    if (window.cHrv) {
        const pHrv = ser(D.hrv, x => x.lastNight);
        window.cHrv.setOption({ tooltip: { ...tc.tooltip, trigger: 'axis' }, grid:{left:10,right:10,top:15,bottom:20,containLabel:true}, xAxis: { type: 'category', data: pHrv.map(p=>p[0]), axisLabel: {color: tc.mut} }, yAxis: { type: 'value', min: 'dataMin', splitLine: { lineStyle: { color: tc.split } }, axisLabel: {color: tc.mut} }, series: [{ name:'HRV (ms)', type: 'line', data: pHrv.map(p=>p[1]), smooth: true, itemStyle: {color: '#AF523D'}, lineStyle: {width: 3}, areaStyle: { color: 'rgba(175,82,61,0.22)' } }] }, true);
    }
    if (window.cSleep) {
        const period = $('#sleep-group').value;
        const range = parseInt($('#sleep-range').value) || 14;
        let buckets = []; let d = new Date(T(activeDate));
        for(let i=0; i<range; i++) {
            if(period === 'day') { buckets.unshift(iso(d)); d.setUTCDate(d.getUTCDate()-1); }
            else if(period === 'week') { const w = new Date(T(wk(iso(d)))); buckets.unshift(iso(w)); d.setUTCDate(d.getUTCDate()-7); }
            else if(period === 'month') { buckets.unshift(iso(d).slice(0,7)); d.setUTCMonth(d.getUTCMonth()-1); }
        }
        const agg = {}; buckets.forEach(b => agg[b] = {dp:0, rem:0, l:0, n:0});
        Object.keys(D.sleep||{}).forEach(k => {
            const r = D.sleep[k] || {};
            if (!r.total) return;
            let b = k; if(period==='week') b = wk(k); else if(period==='month') b = k.slice(0,7);
            if(agg[b]) { agg[b].dp += (r.deep||0)/3600; agg[b].rem += (r.rem||0)/3600; agg[b].l += (r.light||0)/3600; agg[b].n++; }
        });
        const fmt = b => (period==='day' || period==='week') ? b.slice(8)+'.'+b.slice(5,7) : b.slice(5,7)+'.'+b.slice(0,4);
        window.cSleep.setOption({
            tooltip: { ...tc.tooltip, trigger: 'axis', axisPointer: {type:'shadow'}, formatter: params => {
                let tot = params.reduce((s,p)=>s+(p.value||0), 0);
                return `<b>${params[0].name}</b> (Łącznie: <b>${hm(tot)}</b>)<br/>` + params.map(item => `<span style="display:inline-block;margin-right:8px;width:10px;height:10px;background:${item.color};"></span>${item.seriesName}: <b>${hm(item.value)}</b>`).join('<br/>');
            }},
            legend: { bottom: 0, textStyle: { color: tc.mut }, icon: 'rect' },
            grid: { left: 10, right: 10, bottom: 40, top: 20, containLabel: true },
            xAxis: { type: 'category', data: buckets.map(fmt), axisLabel: {color: tc.mut} },
            yAxis: { type: 'value', name: 'Godziny', splitLine: { lineStyle: { color: tc.split } }, axisLabel: {formatter: '{value}h', color: tc.mut} },
            series: [
                { name:'Sen Głęboki', type:'bar', stack:'S', data:buckets.map(b => agg[b].n ? Number((agg[b].dp/agg[b].n).toFixed(2)) : 0), itemStyle:{color:'#00423A', borderRadius:0}, barMaxWidth:34 },
                { name:'Faza REM', type:'bar', stack:'S', data:buckets.map(b => agg[b].n ? Number((agg[b].rem/agg[b].n).toFixed(2)) : 0), itemStyle:{color:'#212934', borderRadius:0}, barMaxWidth:34 },
                { name:'Sen Lekki', type:'bar', stack:'S', data:buckets.map(b => agg[b].n ? Number((agg[b].l/agg[b].n).toFixed(2)) : 0), itemStyle:{color:'#AF523D', borderRadius:0}, barMaxWidth:34 }
            ]
        }, true);
    }
}

// =========================================================
// 8. FILTROWANIE DYSCYPLIN, TABELE & MODAL TRENINGU
// =========================================================
function updateDisciplineChartsVisibility() {
    const isRunOrAll = (flt === 'all' || flt === 'run');
    document.querySelectorAll('.run-only-section').forEach(sec => {
        sec.style.display = isRunOrAll ? '' : 'none';
    });
    if (flt !== 'all') {
        exs = flt;
        if ($('#es')) $('#es').value = flt;
        if (flt === 'gym' || flt === 'foot') exm = 'hr';
        else if (flt === 'bike') exm = 'speed';
        else if (flt === 'run') exm = 'pace';
        if ($('#em')) $('#em').value = exm;
    }
}

var wq = '', wn = 15;

function renderAllUI() {
    $('#sub').textContent = `${A.length} Aktywności w bazie`;
    $('#chips').innerHTML = ['all', ...PG].map(g => `<button class="${g===flt?'on':''}" data-g="${g}">${g==='all'?'Wszystkie dyscypliny':G[g][0]}</button>`).join('');

    updateDisciplineChartsVisibility();

    const prevEs = $('#es').value || exs;
    const prevEm = $('#em').value || exm;
    $('#es').innerHTML = PG.map(g => `<option value="${g}" ${g===prevEs?'selected':''}>${G[g][0]}</option>`).join('');
    $('#em').innerHTML = Object.keys(EX).map(k => `<option value="${k}" ${k===prevEm?'selected':''}>${EX[k][0]}</option>`).join('');

    const ls = calcLoadStats(activeDate);
    const vo2 = getLatestVo2Max(activeDate);
    const st = getDailyMetric(activeDate, ['averageStressLevel', 'stressAvg', 'stress']);
    const rhr = getDailyMetric(activeDate, ['restingHR', 'restingHeartRate']);
    const sl = getSleepRecord(activeDate);
    const hv = getHrvRecord(activeDate);

    let acwrStatus = "Optymalny balans"; let acwrColor = "var(--accent-primary)";
    if(ls.acwr > 1.45) { acwrStatus = "Wysokie obciążenie!"; acwrColor = "#F43F5E"; }
    else if(ls.acwr < 0.75 && ls.acute7 > 0) { acwrStatus = "Niedotrenowanie"; acwrColor = "#AF523D"; }

    $('#kp-advanced').innerHTML = 
        `<div class="k"><small>Obciążenie 7 dni <i class="info-tip" data-info="Suma punktów obciążenia treningowego (Acute Load) z ostatnich 7 dni dla wybranej dyscypliny.">i</i></small><b>${Math.round(ls.acute7)} pkt</b><em>${r1(ls.km7)} km (${ls.count7} tren.)</em></div>` + 
        `<div class="k"><small>Wskaźnik ACWR <i class="info-tip" data-info="ACWR (Acute:Chronic Workload Ratio) = Obciążenie 7-dniowe podzielone przez średnie tygodniowe obciążenie z 28 dni.&#10;• 0.80–1.30: Bezpieczna strefa rozwoju&#10;• >1.50: Ryzyko przeciążenia / kontuzji">i</i></small><b style="color:${acwrColor}">${ls.acwr.toFixed(2)}</b><em style="color:${acwrColor}">${acwrStatus}</em></div>` + 
        `<div class="k"><small>Pułap Tlenowy (VO2Max) <i class="info-tip" data-info="Maksymalny pobór tlenu w ml/kg/min. Wiek sprawnościowy wg Twojego zegarka Garmin Forerunner 965 to 24,5 lat.">i</i></small><b style="color:var(--accent-primary)">${vo2 ? vo2.val : '–'}</b><em>ml/kg/min · Wiek spr.: ${getFitnessAge(activeDate)} lat</em></div>` + 
        `<div class="k"><small>Stres / Tętno Spocz.</small><b>${st ? Math.round(st.val)+'/100' : '–'}</b><em>RHR: ${rhr ? Math.round(rhr.val)+' bpm' : '–'}</em></div>`;

    const totH = sl ? (sl.total || 0)/3600 : 0;
    $('#kp-sleep-stats').innerHTML = 
        `<div class="k"><small>Ocena Snu</small><b style="color:var(--accent-primary)">${sl && sl.score ? sl.score : '–'}/100</b><em>Noc: ${sl ? fd(sl.date) : '–'}</em></div>` + 
        `<div class="k"><small>Czas Snu</small><b>${totH > 0 ? hm(totH) : '–'}</b><em>Głęboki: ${totH > 0 ? hm((sl.deep||0)/3600) : '–'}</em></div>` + 
        `<div class="k"><small>Tętno Spoczynkowe</small><b style="color:var(--accent-primary)">${rhr ? Math.round(rhr.val) : '–'} bpm</b><em>Pomiar: ${rhr ? fd(rhr.date) : '–'}</em></div>` + 
        `<div class="k"><small>HRV Nocne</small><b>${hv ? Math.round(hv.lastNight) : '–'} ms</b><em>Śr. tyg.: ${hv && hv.weeklyAvg ? Math.round(hv.weeklyAvg)+' ms' : '–'}</em></div>`;

    const slList = Object.keys(D.sleep||{}).filter(k => D.sleep[k].total > 0 || D.sleep[k].score > 0).sort().reverse().slice(0, 20);
    $('#sleep-table').innerHTML = `<tr><th>Data</th><th>Ocena Snu</th><th>Łączny Czas</th><th>Faza Głęboka</th><th>Faza REM</th></tr>` + slList.map(k => {
        const r = D.sleep[k];
        const th = (r.total||0)/3600, dh = (r.deep||0)/3600, rh = (r.rem||0)/3600;
        const dpct = r.total > 0 ? Math.round(r.deep/r.total*100) : 0;
        const rpct = r.total > 0 ? Math.round(r.rem/r.total*100) : 0;
        return `<tr><td><b>${fd(k)}</b></td><td><b style="color:var(--accent-primary)">${r.score||'–'}/100</b></td><td>${hm(th)}</td><td>${hm(dh)} (${dpct}%)</td><td>${hm(rh)} (${rpct}%)</td></tr>`;
    }).join('');

    renderWorkoutTable();
    renderRecords();
    renderEvoLabAndBullseye();
    renderHealthTab();
    renderBiomechTab();
    generateDailyInsights();
    renderTodayTab();
}

function renderWorkoutTable() {
    const F = A.filter(a => (flt === 'all' || a.g === flt) && (a.activityName || G[a.g][0]).toLowerCase().includes(wq));
    const rows = F.slice(0, wn).map(a => {
        const p = a.g === 'run' && a.km > 0.3 && a.h > 0 ? pace((a.h*60)/a.km) + ' /km' : (a.km > 0.3 && a.h > 0 ? r1(a.km/a.h) + ' km/h' : '–');
        const sv = surveyData[String(a.id)];
        const svBadge = sv ? `<span style="padding:2px 7px; border-radius:4px; background:rgba(0,66,58,0.14); color:var(--accent-primary); font-weight:700; font-size:11px;">RPE ${sv.rpe} · ACL ${sv.knee}/10</span>` : `<span style="color:var(--text-dim); font-size:11px;">+ Oceń (1–10)</span>`;
        return `<tr class="cl" data-id="${a.id}">
            <td><span style="color:${G[a.g][1]}; font-size:16px;">■</span> <b>${fd(a.day)}</b></td>
            <td style="font-weight:600;">${esc(a.activityName || G[a.g][0])}</td>
            <td><b>${a.km > 0 ? r1(a.km) + ' km' : '–'}</b></td>
            <td>${Math.round(a.h * 60)} min</td>
            <td style="color:var(--accent-primary); font-weight:600;">${p}</td>
            <td>${a.hr ? Math.round(a.hr) + ' bpm' : '–'}</td>
            <td><b>${a.load ? Math.round(a.load) + ' pkt' : '–'}</b></td>
            <td>${svBadge}</td>
        </tr>`;
    }).join('');
    $('#wl').innerHTML = `<tr><th>Data</th><th>Nazwa Aktywności</th><th>Dystans</th><th>Czas</th><th>Tempo / Prędkość</th><th>Śr. HR</th><th>Obciążenie</th><th>Ankieta (1–10)</th></tr>` + (rows || '<tr><td colspan="8" style="text-align:center; padding:24px;">Brak pasujących treningów</td></tr>');
    $('#wl').querySelectorAll('tr.cl').forEach(tr => { tr.onclick = function() { openW(this.dataset.id); }; });
}

function renderRecords() {
    const F = A.filter(a => flt === 'all' || a.g === flt);
    const row = (l, v, t, id) => `<tr ${id?`class="cl" data-id="${id}"`:''}><td>${l}</td><td style="font-weight:800; color:var(--accent-primary);">${v}</td><td><span style="color:var(--text-mut); font-size:12.5px;">${t}</span></td></tr>`;
    const top = (l, f, fm, fl=()=>true) => {
        const c = F.filter(fl).filter(a => f(a) > 0).sort((a,b) => f(b) - f(a))[0];
        return c ? row(l, fm(f(c)), fd(c.day) + ' · ' + esc(c.activityName || G[c.g][0]), c.id) : '';
    };
    $('#rc').innerHTML = (
        top('Najdłuższy dystans', a=>a.km, v=>r1(v)+' km') +
        top('Najdłuższy czas treningu', a=>a.h, v=>Math.round(v*60)+' min') +
        top('Największe obciążenie (Load)', a=>a.load, v=>Math.round(v)+' pkt') +
        top('Największe przewyższenie', a=>a.elevationGain, v=>Math.round(v)+' m') +
        top('Najszybsze tempo (bieg ≥ 3 km)', a=>a.km>=3&&a.h>0?a.km/a.h:0, v=>pace(60/v)+' min/km', a=>a.g==='run')
    ) || '<tr><td colspan="3">Brak danych</td></tr>';

    const days = {};
    F.forEach(a => { const d = days[a.day] = days[a.day] || {km:0, h:0, load:0, id:a.id}; d.km += a.km; d.h += a.h; d.load += a.load; });
    const dk = Object.keys(days).sort((a,b) => days[b].load - days[a].load).slice(0, 5);
    $('#bd').innerHTML = dk.map(d => row(fd(d), Math.round(days[d].load)+' pkt', `${r1(days[d].km)} km · ${Math.round(days[d].h*60)} min`, days[d].id)).join('') || '<tr><td colspan="3">Brak danych</td></tr>';

    $('#rc').querySelectorAll('tr.cl').forEach(tr => { tr.onclick = function() { openW(this.dataset.id); }; });
    $('#bd').querySelectorAll('tr.cl').forEach(tr => { tr.onclick = function() { openW(this.dataset.id); }; });
}

function createEsriLayers() {
    const topo = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, attribution: 'Esri Topo' });
    const street = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, attribution: 'Esri Street' });
    const light = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}', { maxZoom: 16, attribution: 'Esri Light' });
    const sat = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 19, attribution: 'Esri Sat' });
    return { topo, street, light, sat };
}

window.openW = function(id) {
    const a = A.find(x => String(x.id) === String(id));
    if(!a) return;
    const tc = getThemeColors();

    const M_COLS = [
        ['Dystans', a.km > 0 ? r1(a.km) + ' km' : null],
        ['Czas trwania', a.h > 0 ? Math.round(a.h * 60) + ' min' : null],
        ['Tempo śr.', a.g === 'run' && a.km > 0.2 ? pace((a.h*60)/a.km) + ' min/km' : null],
        ['Prędkość śr.', a.g !== 'run' && a.km > 0.2 ? r1(a.km/a.h) + ' km/h' : null],
        ['Średnie HR', a.hr > 0 ? Math.round(a.hr) + ' bpm' : null],
        ['Maks. HR', a.maxHr > 0 ? Math.round(a.maxHr) + ' bpm' : null],
        ['Obciążenie (Load)', a.load > 0 ? Math.round(a.load) + ' pkt' : null],
        ['Przewyższenie', a.elevationGain != null ? Math.round(a.elevationGain) + ' m' : null]
    ].filter(x => x[1] != null);

    const cells = M_COLS.map(m => `<div class="k" style="padding:14px 16px;"><small>${m[0]}</small><b style="font-size:22px;">${m[1]}</b></div>`).join('');
    const L_splits = (D.splits || {})[String(a.id)] || [];
    const track = (D.tracks || {})[String(a.id)] || [];

    const hasLaps = L_splits.length > 0;
    const hasTrack = track.length > 0;

    let visualGrid = '';
    if (hasLaps || hasTrack) {
        visualGrid = `<div class="grid2" style="margin-top:20px; margin-bottom:20px;">
            ${hasLaps ? `<div class="card" style="padding:20px;"><h2>Wykres Odcinków (Tempo & Tętno)</h2><div id="modal-chart-laps" style="height:280px; width:100%;"></div></div>` : ''}
            ${hasTrack ? `<div class="card" style="padding:20px;"><h2>Mapa Trasy GPS</h2><div id="modal-map" style="height:280px; width:100%; border-radius:12px; border:1px solid var(--ln); z-index:1;"></div></div>` : ''}
        </div>`;
    }

    let lapsTable = '';
    if (hasLaps) {
        lapsTable = `<h2 style="margin-top:16px;">Szczegółowa Tabela Międzyczasów (Laps)</h2>
        <div style="max-height:240px; overflow-y:auto; border:1px solid var(--ln); border-radius:12px; margin-bottom:20px;">
        <table><tr style="background:var(--bg); position:sticky; top:0;"><th>Odcinek</th><th>Dystans</th><th>Czas</th><th>Tempo</th><th>Śr. Tętno</th><th>Przewyższenie</th></tr>` +
        L_splits.map((l, i) => {
            const p = l.v > 0 ? 60 / (l.v * 3.6) : (l.d > 0 && l.t > 0 ? (l.t / 60) / (l.d / 1000) : null);
            return `<tr>
                <td style="font-weight:700; color:var(--accent-primary);">#${i+1}</td>
                <td>${l.d >= 1000 ? r1(l.d/1000, 2)+' km' : Math.round(l.d||0)+' m'}</td>
                <td style="font-weight:600;">${mmss(l.t||0)}</td>
                <td><b style="color:var(--accent-primary)">${p ? pace(p)+' /km' : '–'}</b></td>
                <td>${l.hr ? Math.round(l.hr)+' bpm' : '–'}</td>
                <td>${l.el != null ? '+'+Math.round(l.el)+' m' : '–'}</td>
            </tr>`;
        }).join('') + `</table></div>`;
    }

    $('#mb').innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;">
            <div>
                <small style="color:var(--accent-primary); font-weight:800; letter-spacing:1px; text-transform:uppercase;">${G[a.g][0]} · ${fd(a.day)}</small>
                <h2 style="font-size:26px; margin:4px 0 0; color:var(--text-main);">${esc(a.activityName || G[a.g][0])}</h2>
            </div>
            <button data-x="1" class="btn-primary" style="height:42px; padding:0 22px;">✕ Zamknij</button>
        </div>
        <div class="kp" style="grid-template-columns:repeat(auto-fit, minmax(140px, 1fr)); gap:12px; margin-bottom:16px;">${cells}</div>
        ${visualGrid}
        ${lapsTable}
        ${buildSurveyWidgetHtml(a, 'modal-sv')}
    `;
    $('#md').style.display = 'flex';

    setTimeout(() => {
        if (hasLaps) {
            const cC = document.getElementById('modal-chart-laps');
            if (cC) {
                if (window.modalChart) window.modalChart.dispose();
                window.modalChart = echarts.init(cC);
                const lapLabels = L_splits.map((_, i) => '#' + (i + 1));
                const paces = L_splits.map(l => {
                    const p = l.v > 0 ? 60 / (l.v * 3.6) : (l.d > 0 && l.t > 0 ? (l.t / 60) / (l.d / 1000) : null);
                    return p ? Number(p.toFixed(2)) : 0;
                });
                const hrs = L_splits.map(l => l.hr ? Math.round(l.hr) : null);
                const validPaces = paces.filter(x => x > 0);
                const minP = validPaces.length ? Math.max(0, Math.floor(Math.min(...validPaces) * 0.85)) : 0;

                window.modalChart.setOption({
                    tooltip: { ...tc.tooltip, trigger: 'axis', formatter: params => {
                        const idx = params[0].dataIndex;
                        return `<b>Odcinek #${idx+1}</b><br/>Tempo: <b>${pace(paces[idx])} min/km</b><br/>Tętno: <b>${hrs[idx] ? hrs[idx]+' bpm' : '–'}</b>`;
                    }},
                    legend: { data: ['Tempo (min/km)', 'Tętno (bpm)'], bottom: 0, textStyle: { color: tc.mut } },
                    grid: { left: 10, right: 10, top: 16, bottom: 36, containLabel: true },
                    xAxis: { type: 'category', data: lapLabels, axisLabel: {color: tc.mut} },
                    yAxis: [
                        { type: 'value', name: 'Tempo', min: minP, splitLine: { lineStyle: { color: tc.split } }, axisLabel: {formatter: v => pace(v), color: tc.mut} },
                        { type: 'value', name: 'HR', min: 'dataMin', splitLine: {show: false}, axisLabel: {formatter: '{value}', color: '#AF523D'} }
                    ],
                    series: [
                        { name: 'Tempo (min/km)', type: 'bar', data: paces, yAxisIndex: 0, itemStyle: {color: '#00423A', borderRadius: 0}, barMaxWidth: 32 },
                        { name: 'Tętno (bpm)', type: 'line', data: hrs, yAxisIndex: 1, smooth: true, itemStyle: {color: '#AF523D'}, lineStyle: {width: 3, color: '#AF523D'} }
                    ]
                });
            }
        }
        if (hasTrack) {
            const mC = document.getElementById('modal-map');
            if (mC) {
                if (window.modalMap) { window.modalMap.remove(); window.modalMap = null; }
                const layers = createEsriLayers();
                window.modalMap = L.map(mC, { center: [52, 19], zoom: 12, layers: [layers.topo] });
                L.control.layers({ "Mapa Terenowa (Topo)": layers.topo, "Mapa Jasna (Drogowa)": layers.street, "Satelita": layers.sat }).addTo(window.modalMap);
                const pl = L.polyline(track, { color: '#00423A', weight: 5, opacity: 0.92 }).addTo(window.modalMap);
                window.modalMap.fitBounds(pl.getBounds(), { padding: [24, 24] });
                setTimeout(() => window.modalMap.invalidateSize(), 120);
            }
        }
    }, 100);
};

window.closeW = () => {
    $('#md').style.display = 'none';
    if (window.modalMap) { window.modalMap.remove(); window.modalMap = null; }
};
$('#md').onclick = e => { if(e.target.id === 'md' || e.target.dataset.x) closeW(); };
addEventListener('keydown', e => { if(e.key === 'Escape') closeW(); });

// =========================================================
// 9. ZAKŁADKA MAPY & KOMPOZYCJA CIAŁA
// =========================================================
window.mainMap = null; window.mainPolyline = null; window.mainMarkers = [];
function initMap() {
    if (!window.mainMap) {
        const layers = createEsriLayers();
        window.mainMap = L.map('map-container', { center: [52.2, 18.5], zoom: 6, layers: [layers.topo] });
        L.control.layers({ "Mapa Terenowa (Topo)": layers.topo, "Mapa Jasna (Drogowa)": layers.street, "Mapa Jasna (Minimal)": layers.light, "Satelita": layers.sat }).addTo(window.mainMap);
    }
}

function drawMapForActivity(id) {
    initMap();
    const tc = getThemeColors();
    if (window.mainPolyline) window.mainMap.removeLayer(window.mainPolyline);
    window.mainMarkers.forEach(m => window.mainMap.removeLayer(m));
    window.mainMarkers = [];

    const a = A.find(x => String(x.id) === String(id)) || A[0];
    const track = D.tracks[String(id)];
    const splits = (D.splits || {})[String(id)] || [];

    if (a) {
        const p = a.g === 'run' && a.km > 0.2 ? pace((a.h*60)/a.km) + ' /km' : r1(a.km/(a.h||1)) + ' km/h';
        $('#race-map-banner').innerHTML = `
            <div><small style="color:#AF523D; font-weight:700; text-transform:uppercase; letter-spacing:1px;">${G[a.g][0]} · ${fd(a.day)}</small><h3>${esc(a.activityName || G[a.g][0])}</h3></div>
            <div class="race-banner-stats">
                <div class="race-stat"><span>Dystans</span><b>${r1(a.km)} km</b></div>
                <div class="race-stat"><span>Czas</span><b>${Math.round(a.h*60)} min</b></div>
                <div class="race-stat"><span>Przewyższenie</span><b>+${Math.round(a.elevationGain||0)} m</b></div>
                <div class="race-stat"><span>Śr. Tempo</span><b>${p}</b></div>
                <div class="race-stat"><span>Śr. Tętno</span><b>${a.hr ? Math.round(a.hr)+' bpm' : '–'}</b></div>
            </div>`;
    }

    if (track && track.length) {
        window.mainPolyline = L.polyline(track, { color: '#00423A', weight: 5, opacity: 0.92, lineCap: 'round' }).addTo(window.mainMap);
        const startM = L.circleMarker(track[0], { radius: 7, fillColor: '#10B981', color: '#fff', weight: 2, fillOpacity: 1 }).bindPopup('Start trasy').addTo(window.mainMap);
        const endM = L.circleMarker(track[track.length - 1], { radius: 7, fillColor: '#F43F5E', color: '#fff', weight: 2, fillOpacity: 1 }).bindPopup('Meta trasy').addTo(window.mainMap);
        window.mainMarkers.push(startM, endM);
        window.mainMap.fitBounds(window.mainPolyline.getBounds(), { padding: [30, 30] });
        setTimeout(() => window.mainMap.invalidateSize(), 100);
    }

    if (window.cMapProfile) {
        if (splits.length > 0) {
            const labels = splits.map((_, i) => (i+1) + ' km');
            const paces = splits.map(l => {
                const p = l.v > 0 ? 60 / (l.v * 3.6) : (l.d > 0 && l.t > 0 ? (l.t / 60) / (l.d / 1000) : null);
                return p ? Number(p.toFixed(2)) : 0;
            });
            const hrs = splits.map(l => l.hr ? Math.round(l.hr) : null);
            const validP = paces.filter(x => x > 0);
            const minP = validP.length ? Math.max(0, Math.floor(Math.min(...validP) * 0.85)) : 0;
            window.cMapProfile.setOption({
                tooltip: { ...tc.tooltip, trigger: 'axis', formatter: p => `<b>Odcinek ${p[0].name}</b><br/>Tempo: <b>${pace(paces[p[0].dataIndex])} /km</b><br/>Tętno: <b>${hrs[p[0].dataIndex] || '–'} bpm</b>` },
                grid: { left: 10, right: 10, top: 10, bottom: 20, containLabel: true },
                xAxis: { type: 'category', data: labels, axisLabel: { fontSize: 10, color: tc.mut } },
                yAxis: [
                    { type: 'value', min: minP, splitLine: { lineStyle: { color: tc.split } }, axisLabel: { formatter: v => pace(v), fontSize: 10, color: tc.mut } },
                    { type: 'value', min: 'dataMin', splitLine: { show: false }, axisLabel: { fontSize: 10, color: '#AF523D' } }
                ],
                series: [
                    { name: 'Tempo', type: 'bar', data: paces, yAxisIndex: 0, itemStyle: { color: '#00423A', borderRadius: 0 }, barMaxWidth: 26 },
                    { name: 'Tętno', type: 'line', data: hrs, yAxisIndex: 1, smooth: true, itemStyle: { color: '#AF523D' }, lineStyle: { width: 2.5 } }
                ]
            }, true);
        }
    }
}

function renderMapList() {
    const hasTrack = A.filter(a => D.tracks[String(a.id)] && D.tracks[String(a.id)].length > 0);
    $('#mlist').innerHTML = `<tr><th>Data</th><th>Nazwa Trasy</th><th>Dystans</th></tr>` + hasTrack.map(a => `<tr class="cl" data-mid="${a.id}"><td><span style="color:${G[a.g][1]}">■</span> <b>${fd(a.day)}</b></td><td style="font-weight:600;">${esc(a.activityName || G[a.g][0])}</td><td><b>${r1(a.km)} km</b></td></tr>`).join('') || '<tr><td colspan="3">Brak tras GPS</td></tr>';
    $('#mlist').querySelectorAll('tr.cl').forEach(tr => { tr.onclick = function() { drawMapForActivity(this.dataset.mid); }; });
    if (hasTrack.length > 0) setTimeout(() => drawMapForActivity(hasTrack[0].id), 200);
}

var bodyData = [];
try {
    bodyData = JSON.parse(localStorage.getItem('bdt_body_comp') || '[]');
    if (!Array.isArray(bodyData)) bodyData = [];
} catch(e) { bodyData = []; }

if (D.weight && typeof D.weight === 'object') {
    Object.keys(D.weight).forEach(k => {
        const wObj = D.weight[k];
        const wVal = typeof wObj === 'number' ? wObj : (wObj && (wObj.weight || wObj.value));
        if (wVal && wVal > 30 && !bodyData.some(x => x.date === k)) {
            bodyData.push({ date: k, weight: Number((wVal > 500 ? wVal/1000 : wVal).toFixed(1)), fat: wObj.bodyFat || null, muscle: null, bone: null, water: wObj.bodyWater || null, kcal: null });
        }
    });
    bodyData.sort((a,b) => a.date > b.date ? 1 : -1);
}

function getLatestBodyComp(upToDate) {
    if (!Array.isArray(bodyData) || bodyData.length === 0) return null;
    const cand = bodyData.filter(x => x.date <= upToDate).sort((a,b) => a.date < b.date ? 1 : -1);
    return cand[0] || bodyData[bodyData.length - 1] || null;
}

window.saveBodyComp = function() {
    const date = $('#comp-date').value || activeDate;
    const entry = {
        date,
        weight: parseFloat($('#comp-weight').value) || null,
        fat: parseFloat($('#comp-fat').value) || null,
        muscle: parseFloat($('#comp-muscle').value) || null,
        bone: parseFloat($('#comp-bone').value) || null,
        water: parseFloat($('#comp-water').value) || null,
        kcal: parseFloat($('#comp-kcal').value) || null
    };
    const idx = bodyData.findIndex(x => x.date === date);
    if(idx > -1) bodyData[idx] = entry; else bodyData.push(entry);
    bodyData.sort((a,b) => a.date > b.date ? 1 : -1);
    localStorage.setItem('bdt_body_comp', JSON.stringify(bodyData));
    renderBodyTable(); renderBodyCompChart(); generateDailyInsights();
};

window.delBody = function(date) {
    bodyData = bodyData.filter(x => x.date !== date);
    localStorage.setItem('bdt_body_comp', JSON.stringify(bodyData));
    renderBodyTable(); renderBodyCompChart(); generateDailyInsights();
};

function renderBodyTable() {
    $('#body-table').innerHTML = `<tr><th>Data</th><th>Waga (kg)</th><th>BMI (193cm)</th><th>Tk. Tłuszczowa (%)</th><th>Mięśnie (%)</th><th>Nawodnienie (%)</th><th>Kcal</th><th>Akcja</th></tr>` +
    [...bodyData].reverse().map(x => {
        const bmi = x.weight ? (x.weight / (1.93 * 1.93)).toFixed(1) : '–';
        return `<tr>
            <td><b>${fd(x.date)}</b></td>
            <td><b style="color:var(--accent-primary)">${x.weight ? r1(x.weight)+' kg' : '–'}</b></td>
            <td><b>${bmi}</b></td>
            <td>${x.fat ? r1(x.fat)+'%' : '–'}</td>
            <td>${x.muscle ? r1(x.muscle)+'%' : '–'}</td>
            <td>${x.water ? r1(x.water)+'%' : '–'}</td>
            <td>${x.kcal ? x.kcal+' kcal' : '–'}</td>
            <td><button onclick="delBody('${x.date}')" style="padding:4px 10px; font-size:11px; background:#FEE2E2; color:#EF4444; border:none;">Usuń</button></td>
        </tr>`;
    }).join('');
}

function renderBodyCompChart() {
    if(!window.cBody) return;
    const tc = getThemeColors();
    const dates = bodyData.length ? bodyData.map(x => x.date) : [activeDate];
    const weights = bodyData.length ? bodyData.map(x => x.weight) : [88.0];
    const fats = bodyData.length ? bodyData.map(x => x.fat) : [14.5];
    const loads = dates.map(dt => {
        const wkStart = T(wk(dt)), wkEnd = wkStart + 7*864e5;
        return Math.round(A.filter(a => T(a.day) >= wkStart && T(a.day) < wkEnd).reduce((s,a)=>s+a.load, 0));
    });

    const validW = weights.filter(v => v != null && v > 0);
    const minW = validW.length ? Math.floor((Math.min(...validW) - 0.8) * 10) / 10 : 84;
    const maxW = validW.length ? Math.ceil((Math.max(...validW) + 0.8) * 10) / 10 : 92;

    const validF = fats.filter(v => v != null && v > 0);
    const minF = validF.length ? Math.max(0, Math.floor((Math.min(...validF) - 0.8) * 10) / 10) : 10;
    const maxF = validF.length ? Math.ceil((Math.max(...validF) + 0.8) * 10) / 10 : 20;

    window.cBody.setOption({
        tooltip: { ...tc.tooltip, trigger: 'axis' },
        legend: { top: 0, icon: 'rect', data: ['Obciążenie Tygodniowe (Load pkt)', 'Waga Ciała (kg)', 'Tkanka Tłuszczowa (%)'], textStyle: { color: tc.txt, fontWeight: 700, fontSize: 12.5 } },
        grid: { left: 16, right: 85, bottom: 30, top: 52, containLabel: true },
        xAxis: { type: 'category', data: dates.map(fd), axisLine: { lineStyle: { color: tc.axis } }, axisLabel: { color: tc.txt, fontWeight: 600 } },
        yAxis: [
            { type: 'value', name: 'Load (pkt)', position: 'left', nameTextStyle: { color: tc.mut, fontWeight: 700 }, splitLine: { lineStyle: { color: tc.split } }, axisLabel: { color: tc.mut } },
            { type: 'value', name: 'Waga (kg)', position: 'right', min: minW, max: maxW, nameTextStyle: { color: tc.primary, fontWeight: 700 }, splitLine: { show: false }, axisLabel: { formatter: '{value} kg', color: tc.primary, fontWeight: 700 } },
            { type: 'value', name: 'Fat (%)', position: 'right', offset: 68, min: minF, max: maxF, nameTextStyle: { color: '#AF523D', fontWeight: 700 }, splitLine: { show: false }, axisLabel: { formatter: '{value}%', color: '#AF523D', fontWeight: 700 } }
        ],
        series: [
            { name: 'Obciążenie Tygodniowe (Load pkt)', type: 'bar', data: loads, yAxisIndex: 0, itemStyle: { color: tc.isDark ? 'rgba(255,255,255,0.14)' : '#CBD5E1', borderRadius: 0 }, barMaxWidth: 36 },
            { name: 'Waga Ciała (kg)', type: 'line', data: weights, yAxisIndex: 1, smooth: 0.2, symbol: 'circle', symbolSize: 10, label: { show: true, position: 'top', formatter: '{c} kg', fontWeight: 700, color: tc.primary }, itemStyle: { color: tc.primary }, lineStyle: { width: 3.5, color: tc.primary } },
            { name: 'Tkanka Tłuszczowa (%)', type: 'line', data: fats, yAxisIndex: 2, smooth: 0.2, symbol: 'rect', symbolSize: 10, label: { show: true, position: 'bottom', formatter: '{c}%', fontWeight: 700, color: '#AF523D' }, itemStyle: { color: '#AF523D' }, lineStyle: { width: 3, type: 'dashed', color: '#AF523D' } }
        ]
    }, true);
}

// =========================================================
// 10. COACH CARTER (AI) Z DANYMI ANKIET 1-10 I SIŁOWNI
// =========================================================
var chatHistory = [];
try {
    const rawHist = JSON.parse(localStorage.getItem('bdt_chat_history') || '[]');
    if(Array.isArray(rawHist)) {
        rawHist.forEach(item => {
            if (!item || !item.text) return;
            const prev = chatHistory[chatHistory.length - 1];
            if (prev && prev.role === item.role && prev.text.trim() === item.text.trim()) return;
            chatHistory.push(item);
        });
    }
} catch(e) { chatHistory = []; }

const COACH_CARTER_PROMPT = `WIRTUALNY TRENER PERSONALNY – COACH CARTER
1. Rola: Jesteś moim długoterminowym wirtualnym trenerem personalnym, trenerem przygotowania motorycznego oraz analitykiem sportowym.
2. Mój profil:
- Mężczyzna, 193 cm, 86–90 kg, Wiek sprawnościowy wg zegarka Garmin Forerunner 965: 24,5 lat.
- Wyniki sprzed kontuzji: 5 km – 21:00, 10 km – ok. 45:00.
- Rekonstrukcja prawego ACL (29.09.2025, przeszczep ST+GR). Lewonożny, prawa noga podporowa.
- Deficyt siły zginaczy kolana (badanie 23.10.2026): prawa noga ~14,4 kg, lewa 24,4 kg (LSI max ~59%, śr. ~54%). Regularnie uwzględniaj wzmacnianie dwugłowych uda (zginanie kolana + wyprost biodra).
- Nawracająca niestabilność tylnej barków (unikam pompek na podłodze, preferuję podwyższenie); w przeszłości epizod szybkiego bicia serca podczas wysiłku.
3. Sprzęt w domu: hantle do 2x24 kg, gumy oporowe, stepper, skrzynia/box, dysk równoważny.
4. Zawsze uwzględniaj moje oceny z ankiet potreningowych (skala 1-10: RPE, komfort kolana ACL, stan dwugłowego), dziennik siłowy, międzyczasy (Laps), dryf tętna i kończ odpowiedź wnioskami praktycznymi.`;

function renderChat() {
    const hist = $('#chat-history');
    hist.innerHTML = `<div class="msg ai">Cześć! Jestem <b>Coach Carter</b>. Widzę Twoje biegi z Garmina, wyniki ankiet potreningowych (1–10), dziennik siłowy ACL oraz bilans kaloryczny. O co chcesz zapytać?</div>`;
    chatHistory.forEach(m => {
        if(m.role === 'user') hist.innerHTML += `<div class="msg user">${esc(m.text)}</div>`;
        else hist.innerHTML += `<div class="msg ai">${marked.parse(m.text)}</div>`;
    });
    hist.scrollTop = hist.scrollHeight;
}

window.clearChat = function() {
    if(confirm("Wyczyścić historię rozmowy z Coachem Carterem?")) {
        chatHistory = []; localStorage.removeItem('bdt_chat_history'); renderChat();
    }
};

function filterValidChatModels(rawModelNames) {
    const banned = ['1.5', '1.0', 'tts', 'image', 'imagen', 'veo', 'embedding', 'aqa', 'robotics', 'audio', 'computer-use', 'customtools', 'bisheng', 'learnlm'];
    return rawModelNames.filter(name => {
        const low = name.toLowerCase();
        if (!low.startsWith('gemini-') && !low.startsWith('gemma-')) return false;
        return !banned.some(b => low.includes(b));
    });
}

window.loadModels = async function(silent = false) {
    const key = ($('#gemini-key').value || localStorage.getItem('gemini_key') || '').trim();
    if(!key) { if(!silent) alert("Najpierw wklej klucz API!"); return []; }
    const sel = $('#gemini-model-select');
    try {
        const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models?key=${key}`);
        const data = await res.json();
        if(data.error) throw new Error(data.error.message);
        const allSupported = (data.models || [])
            .filter(m => m.supportedGenerationMethods && m.supportedGenerationMethods.includes("generateContent"))
            .map(m => m.name.replace('models/', ''));
        const validModels = filterValidChatModels(allSupported);
        if (validModels.length > 0) {
            const priorityOrder = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.0-flash', 'gemini-3-flash-preview', 'gemini-3.1-flash-lite-preview', 'gemini-2.5-pro', 'gemma-3-27b-it'];
            validModels.sort((a, b) => {
                const ia = priorityOrder.indexOf(a), ib = priorityOrder.indexOf(b);
                if (ia !== -1 && ib !== -1) return ia - ib;
                return ia !== -1 ? -1 : (ib !== -1 ? 1 : a.localeCompare(b));
            });
            localStorage.setItem('gemini_available_models', JSON.stringify(validModels));
            const currentSaved = localStorage.getItem('gemini_model');
            sel.innerHTML = validModels.map(m => `<option value="${m}">${m}</option>`).join('');
            sel.value = (currentSaved && validModels.includes(currentSaved)) ? currentSaved : validModels[0];
            localStorage.setItem('gemini_model', sel.value);
            if($('#api-status-msg')) $('#api-status-msg').textContent = `Połączono z API Google (${validModels.length} aktywnych modeli). Aktywny model: ${sel.value}`;
            if(!silent) alert(`Wczytano ${validModels.length} modeli! Wybrano: ${sel.value}`);
            return validModels;
        }
        return [];
    } catch(err) {
        if(!silent) alert("Błąd pobierania modeli: " + err.message);
        return [];
    }
};

window.saveKey = function() {
    const k = $('#gemini-key').value.trim(), m = $('#gemini-model-select').value;
    if(!k) return alert("Wklej klucz API!");
    localStorage.setItem('gemini_key', k);
    localStorage.setItem('gemini_model', m);
    loadModels(true);
    alert('Zapisano klucz API oraz model: ' + m);
};

function generateLocalCoachCarterResponse() {
    const lastRun = A.find(a => a.g === 'run') || A[0];
    const ls = calcLoadStats(activeDate);
    const rd = calcReadiness(activeDate);
    if (!lastRun) return "Brak zarejestrowanych biegów w bazie danych do analizy.";
    const sv = surveyData[String(lastRun.id)];
    const svText = sv ? `Twoja ocena z ankiety potreningowej: **RPE ${sv.rpe}/10**, Komfort kolana ACL: **${sv.knee}/10**, Stan dwugłowego: **${sv.ham}/10**, Energia: **${sv.energy}/10** (${sv.note || 'brak uwag'}).` : `Brak wypełnionej ankiety 1–10 dla tego biegu (możesz ją uzupełnić w zakładce *Dzisiaj*).`;
    const avgPace = lastRun.km > 0.2 ? pace((lastRun.h * 60) / lastRun.km) : '–';
    return `### Analiza Treningowa Coach Carter: ${esc(lastRun.activityName)} (${fd(lastRun.day)})
- **Parametry:** Dystans: **${r1(lastRun.km)} km** | Czas: **${Math.round(lastRun.h*60)} min** | Tempo: **${avgPace} /km** | Śr. HR: **${lastRun.hr || '–'} bpm** | Load: **${Math.round(lastRun.load)} pkt**
- **Ankieta Zawodnika (1–10):** ${svText}
- **Wnioski i Rekomendacja:** Aktualna gotowość wynosi **${rd.score}/100**, a 7-dniowe obciążenie to **${Math.round(ls.acute7)} pkt** (ACWR: **${ls.acwr.toFixed(2)}**). W kolejnej jednostce włącz protokół z zakładki **Siłownia** ukierunkowany na zginacze prawego kolana (uginania z gumą z 3-sekundową fazą ekscentryczną + RDL jednonóż z hantlem 24 kg).`;
}

window.quickAnalyzeLastRun = function() {
    const lastRun = A.find(a => a.g === 'run') || A[0];
    $('#chat-input').value = `Podsumuj szczegółowo mój ostatni bieg (${lastRun ? lastRun.activityName + ' z dnia ' + fd(lastRun.day) : ''}), uwzględnij moją ankietę potreningową 1-10, międzyczasy oraz podaj plusy i minusy wraz z zaleceniami pod kątem ACL.`;
    sendToGemini();
};

const sleepMs = ms => new Promise(res => setTimeout(res, ms));

window.sendToGemini = async function() {
    const key = ($('#gemini-key').value || localStorage.getItem('gemini_key') || '').trim();
    const input = $('#chat-input');
    const msg = input.value.trim();
    if(!msg) return;

    const prevMsg = chatHistory[chatHistory.length - 1];
    if (!prevMsg || prevMsg.role !== 'user' || prevMsg.text !== msg) {
        chatHistory.push({role: 'user', text: msg});
        localStorage.setItem('bdt_chat_history', JSON.stringify(chatHistory));
    }
    renderChat();
    input.value = '';

    $('#chat-history').innerHTML += `<div class="msg ai" id="loading-msg">Coach Carter analizuje Twoje dane z Garmina, ankiety 1–10 i dziennik siłowy...</div>`;
    $('#chat-history').scrollTop = $('#chat-history').scrollHeight;

    if (!key) {
        chatHistory.push({role: 'ai', text: generateLocalCoachCarterResponse()});
        localStorage.setItem('bdt_chat_history', JSON.stringify(chatHistory));
        renderChat();
        return;
    }
    localStorage.setItem('gemini_key', key);

    const ls = calcLoadStats(activeDate);
    const rd = calcReadiness(activeDate);
    const detailedRecent = A.slice(0, 6).map(a => {
        const p = a.g === 'run' && a.km > 0.2 ? pace((a.h*60)/a.km)+'/km' : r1(a.km/(a.h||1))+'km/h';
        const sv = surveyData[String(a.id)];
        const svInfo = sv ? ` [ANKIETA 1-10: RPE=${sv.rpe}, KolanoACL=${sv.knee}/10, Dwugłowy=${sv.ham}/10, Energia=${sv.energy}/10, Notatka="${sv.note}"]` : '';
        return `* ${a.day} [${G[a.g][0]}] "${a.activityName}": ${a.km.toFixed(2)}km, ${Math.round(a.h*60)}min, Tempo:${p}, ŚrHR:${a.hr||'-'}, Load:${Math.round(a.load)}${svInfo}`;
    }).join('\n');

    const gymSummary = gymWorkouts.slice(-4).map(g => `* ${g.date} "${g.title}" (RPE ${g.rpe}/10): ${(g.exercises||[]).map(e=>`${e.name}[${e.part}] ${e.sets}x${e.reps} P:${e.rightKg}kg/L:${e.leftKg}kg`).join(', ')}`).join('\n');
    const fullPrompt = `${COACH_CARTER_PROMPT}\n\n[STAN NA ${activeDate}]\nGotowość: ${rd.score}/100, Obciążenie 7d: ${Math.round(ls.acute7)} pkt, ACWR: ${ls.acwr.toFixed(2)}, Wiek spr.: ${getFitnessAge(activeDate)} lat\n\n[OSTATNIE TRENINGI Z ANKIETAMI 1-10]\n${detailedRecent}\n\n[OSTATNIE SESJE SIŁOWE]\n${gymSummary}\n\n[PYTANIE ZAWODNIKA]\n${msg}`;

    let avail = [];
    try { avail = filterValidChatModels(JSON.parse(localStorage.getItem('gemini_available_models') || '[]')); } catch(e){}
    if (avail.length === 0) avail = await loadModels(true);

    const selectedModel = $('#gemini-model-select').value;
    const defaultFallbacks = ['gemini-2.5-flash', 'gemini-2.5-flash-lite', 'gemini-2.0-flash', 'gemini-3-flash-preview', 'gemini-2.5-pro'];
    const modelQueue = [...new Set(filterValidChatModels([selectedModel, ...avail, ...defaultFallbacks]))].slice(0, 5);

    for (let i = 0; i < modelQueue.length; i++) {
        const mToTry = modelQueue[i];
        try {
            if (i > 0) await sleepMs(1100);
            const res = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${mToTry}:generateContent?key=${key}`, {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ contents: [{role: "user", parts: [{text: fullPrompt}]}], generationConfig: { temperature: 0.65 } })
            });
            const data = await res.json();
            if (data.error) throw new Error(data.error.message);
            const replyText = data.candidates && data.candidates[0] && data.candidates[0].content && data.candidates[0].content.parts[0].text;
            if (!replyText) throw new Error("Pusta odpowiedź");
            chatHistory.push({role: 'ai', text: replyText});
            localStorage.setItem('bdt_chat_history', JSON.stringify(chatHistory));
            renderChat();
            return;
        } catch(err) { console.warn(err.message); }
    }

    chatHistory.push({role: 'ai', text: generateLocalCoachCarterResponse()});
    localStorage.setItem('bdt_chat_history', JSON.stringify(chatHistory));
    renderChat();
};

// =========================================================
// 11. NAWIGACJA I START APLIKACJI (DOMYŚLNA ZAKŁADKA: DZISIAJ)
// =========================================================
window.switchTab = function(targetId) {
    document.querySelectorAll('.nav-btn[data-target]').forEach(b => {
        b.classList.remove('active');
        if(b.dataset.target === targetId) b.classList.add('active');
    });
    document.querySelectorAll('.tab-content').forEach(c => {
        c.classList.remove('active');
        c.style.display = 'none';
    });
    const targetTab = document.getElementById(targetId);
    if(targetTab) {
        targetTab.style.display = 'block';
        void targetTab.offsetWidth;
        targetTab.classList.add('active');
    }
    setTimeout(() => {
        if(targetId === 'tab-today') { renderTodayTab(); if(window.cTodayRpe) window.cTodayRpe.resize(); }
        else if(targetId === 'tab-summary') { [window.cBars, window.cReadiness, window.cRunFit, window.cRadialBullseye, window.cScatter, window.cHrZones, window.cParallel, window.cHistKm, window.cHistHr, window.cHistPace, window.cHistLoad].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-calendar') { renderCalendarTab(); }
        else if(targetId === 'tab-gym') { renderGymTab(); [window.cGymUni, window.cGymMuscles].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-diet') { renderDietTab(); [window.cDietMacros, window.cDietBalance].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-health') { renderHealthTab(); [window.cPmc, window.cTeMatrix, window.cDecoupling].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-biomech') { renderBiomechTab(); [window.cAclLsi, window.cAclStiff, window.cGctCad, window.cStrideOsc].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-sleep') { renderSleepCharts(); [window.cRhr, window.cHrv, window.cSleep].forEach(c => { if(c) c.resize(); }); }
        else if(targetId === 'tab-maps') { initMap(); if(window.mainMap) window.mainMap.invalidateSize(); if(window.cMapProfile) window.cMapProfile.resize(); }
        else if(targetId === 'tab-body') { renderBodyCompChart(); if(window.cBody) window.cBody.resize(); }
    }, 60);
};

window.closeWelcome = function(targetId) {
    const w = document.getElementById('welcome-screen');
    if(w) w.classList.add('hidden');
    switchTab(targetId || 'tab-today');
};

window.showWelcome = function() {
    const w = document.getElementById('welcome-screen');
    if(w) w.classList.remove('hidden');
};

function bootApp() {
    if (window.__booted) return;
    window.__booted = true;

    // Globalny interceptor ECharts wymuszający ostre prostokąty (borderRadius: 0)
    const origInit = echarts.init;
    echarts.init = function(dom, theme, opts) {
        const inst = origInit.call(echarts, dom, theme, opts);
        const origSet = inst.setOption;
        inst.setOption = function(opt, notMerge, lazyUpdate) {
            if (opt && Array.isArray(opt.series)) {
                opt.series.forEach(s => {
                    if (s && s.type === 'bar' && s.coordinateSystem !== 'polar') {
                        s.roundCap = false;
                        s.itemStyle = Object.assign({}, s.itemStyle || {}, { borderRadius: 0 });
                    }
                });
            }
            return origSet.call(inst, opt, notMerge, lazyUpdate);
        };
        return inst;
    };

    if (localStorage.getItem('bdt_theme') === 'dark') {
        document.body.classList.add('dark-mode');
        $('#theme-btn').innerHTML = '☀️ Tryb Jasny';
    }

    renderCleanLogos();
    initCharts();

    $('#global-date').value = activeDate;
    $('#comp-date').value = activeDate;
    $('#acl-date').value = activeDate;
    if($('#gym-date')) $('#gym-date').value = activeDate;
    if($('#diet-date')) $('#diet-date').value = activeDate;
    if($('#plan-date')) $('#plan-date').value = activeDate;

    $('#global-date').onchange = function() {
        activeDate = this.value || latestDataDate;
        renderAllUI(); renderBarChart(); renderReadinessChart(); renderScatterAndZones(); renderSleepCharts(); renderBodyCompChart(); renderTodayTab(); renderDietTab();
    };
    $('#chips').onclick = e => {
        if(e.target.dataset.g) {
            flt = e.target.dataset.g;
            if(flt !== 'all') exs = flt;
            renderAllUI(); renderBarChart(); renderScatterAndZones();
        }
    };
    $('#bar-group').onchange = () => renderBarChart();
    $('#bar-range').onchange = () => renderBarChart();
    $('#scatter-group').onchange = () => renderScatterAndZones();
    $('#es').onchange = e => { exs = e.target.value; renderScatterAndZones(); };
    $('#em').onchange = e => { exm = e.target.value; renderScatterAndZones(); };
    $('#sleep-group').onchange = () => renderSleepCharts();
    $('#sleep-range').onchange = () => renderSleepCharts();
    $('#wq').oninput = e => { wq = e.target.value.toLowerCase(); wn = 15; renderWorkoutTable(); };
    $('#wm').onclick = () => { wn += 20; renderWorkoutTable(); };
    $('#chat-input').addEventListener('keydown', e => { if(e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendToGemini(); } });

    if(localStorage.getItem('gemini_key')) {
        $('#gemini-key').value = localStorage.getItem('gemini_key');
        loadModels(true);
    }

    renderAllUI();
    renderBarChart();
    renderReadinessChart();
    renderScatterAndZones();
    renderSleepCharts();
    renderMapList();
    renderBodyTable();
    renderBodyCompChart();
    renderTodayTab();
    renderCalendarTab();
    renderGymTab();
    renderDietTab();
    renderChat();
    switchTab('tab-today');
}

document.addEventListener('DOMContentLoaded', bootApp);
window.addEventListener('load', bootApp);

window.onresize = () => {
    [window.cTodayRpe, window.cGymUni, window.cGymMuscles, window.cDietMacros, window.cDietBalance, window.cBars, window.cReadiness, window.cRunFit, window.cRadialBullseye, window.cScatter, window.cHrZones, window.cParallel, window.cHistKm, window.cHistHr, window.cHistPace, window.cHistLoad, window.cRhr, window.cHrv, window.cSleep, window.cBody, window.cMapProfile, window.cPmc, window.cTeMatrix, window.cDecoupling, window.cAclLsi, window.cAclStiff, window.cGctCad, window.cStrideOsc].forEach(c => {
        if(c && typeof c.resize === 'function') c.resize();
    });
};
</script></body></html>'''

# --- AUTOMATYCZNA PODMIANA PALETY NA TERAKOTĘ (#AF523D) I KOREKTA DARK MODE ---
TEMPLATE = (
    TEMPLATE
    # 1. Zamiana koloru piaskowego (#D4B297) na Akcentową Terakotę (#AF523D / RGB: 175, 82, 61)
    .replace("#D4B297", "#AF523D")
    .replace("#d4b297", "#AF523D")
    .replace("212, 178, 151", "175, 82, 61")
    .replace("212,178,151", "175,82,61")
    .replace("bd[i] = 212; bd[i+1] = 178; bd[i+2] = 151;", "bd[i] = 175; bd[i+1] = 82; bd[i+2] = 61;")
    
    # 2. Logo na Welcome Page w kolorze Terakoty (#AF523D / RGB: 175, 82, 61)
    .replace("wd[i] = 255; wd[i+1] = 255; wd[i+2] = 255;", "wd[i] = 175; wd[i+1] = 82; wd[i+2] = 61;")
    .replace("if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#FFFFFF');", "if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#AF523D');")
    .replace("id=\"welcome-logo\" alt=\"BDT\" src=\"data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 260'%3E%3Cg fill='%23FFFFFF'", "id=\"welcome-logo\" alt=\"BDT\" src=\"data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 260'%3E%3Cg fill='%23AF523D'")
    .replace("stroke='%23FFFFFF'", "stroke='%23AF523D'")
    
    # 3. Usunięcie emotikonów z przełącznika trybu jasnego / ciemnego
    .replace("🌙 Tryb Ciemny (Dark Mode)", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny (Light Mode)", "Tryb Jasny")
    .replace("🌙 Tryb Ciemny", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny", "Tryb Jasny")
)

# --- MODUŁ AKTUALIZUJĄCY: PALETA TERAKOTY, WIDOCZNOŚĆ CHIPSÓW I EDYCJA TRENINGÓW ---
TEMPLATE = (
    TEMPLATE
    # 1. Podmiana piaskowego (#D4B297) na Terakotę (#AF523D) + jaśniejsze odcienie na wykresach
    .replace("#D4B297", "#AF523D")
    .replace("#d4b297", "#AF523D")
    .replace("212, 178, 151", "175, 82, 61")
    .replace("212,178,151", "175,82,61")
    .replace("bd[i] = 212; bd[i+1] = 178; bd[i+2] = 151;", "bd[i] = 175; bd[i+1] = 82; bd[i+2] = 61;")
    .replace("wd[i] = 255; wd[i+1] = 255; wd[i+2] = 255;", "wd[i] = 175; wd[i+1] = 82; wd[i+2] = 61;")
    .replace("if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#FFFFFF');", "if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#AF523D');")
    .replace("fill='%23FFFFFF'", "fill='%23AF523D'")
    .replace("stroke='%23FFFFFF'", "stroke='%23AF523D'")
    # Nowe, kontrastowe kolory dyscyplin (Piłka nożna -> Jasna Terakota #D47A66, Inne -> Pastelowa Terakota #E8A598)
    .replace("foot: ['Piłka nożna', '#294138']", "foot: ['Piłka nożna', '#D47A66']")
    .replace("foot:['Piłka nożna','#294138']", "foot:['Piłka nożna','#D47A66']")
    .replace("oth: ['Inne', '#7A9A95']", "oth: ['Inne', '#E8A598']")
    .replace("oth:['Inne','#9EA0A4']", "oth:['Inne','#E8A598']")
    # Strefy tętna z jaśniejszymi odcieniami terakoty zamiast zlewających się zieleni
    .replace("['#7A9A95', '#294138', '#AF523D', '#212934', '#00423A']", "['#9EA0A4', '#00423A', '#E8A598', '#D47A66', '#AF523D']")
    .replace("['#9EA0A4', '#294138', '#AF523D', '#212934', tc.primary]", "['#9EA0A4', '#00423A', '#E8A598', '#D47A66', '#AF523D']")
    # Usunięcie emotek z przełącznika trybu
    .replace("🌙 Tryb Ciemny (Dark Mode)", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny (Light Mode)", "Tryb Jasny")
    .replace("🌙 Tryb Ciemny", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny", "Tryb Jasny")
)

CUSTOM_ENHANCEMENTS = r"""
<style>
body.dark-mode { --text-mut: #E5E7EB !important; }
body.dark-mode .nav-btn { color: #FFFFFF !important; }
body.dark-mode .nav-btn.active { background: #AF523D !important; color: #FFFFFF !important; }
body.dark-mode .chips button { color: #FFFFFF !important; }
body.dark-mode .chips button.on { background: #AF523D !important; color: #FFFFFF !important; border-color: #AF523D !important; }
.cal-tag.foot { background: #D47A66 !important; color: #FFFFFF !important; }
.cal-tag.oth { background: #E8A598 !important; color: #112222 !important; }
/* Domyślnie ukryj pasek dyscyplin (pokaże się tylko w zakładce Trening) */
#chips { display: none; }
.top-bar { justify-content: flex-end; }
.top-bar.with-chips { justify-content: space-between; }
</style>
<script>
(function() {
    // 1. Wczytanie zapisanych edycji treningów z localStorage
    let actEdits = {};
    try { actEdits = JSON.parse(localStorage.getItem('bdt_act_edits') || '{}') || {}; } catch(e) { actEdits = {}; }

    function applyActivityEdits() {
        if (typeof A === 'undefined' || !Array.isArray(A)) return;
        A.forEach(a => {
            const ed = actEdits[String(a.id)];
            if (ed) {
                if (ed.g && G[ed.g]) a.g = ed.g;
                if (ed.name) a.activityName = ed.name;
                if (ed.km != null && !isNaN(ed.km)) a.km = Number(ed.km);
                if (ed.load != null && !isNaN(ed.load)) a.load = Number(ed.load);
            }
        });
        // Odświeżenie listy dostępnych dyscyplin PG po ewentualnej zmianie kategorii
        if (typeof PG !== 'undefined' && Array.isArray(PG)) {
            PG.length = 0;
            Object.keys(G).forEach(g => { if (A.some(a => a.g === g)) PG.push(g); });
        }
    }

    window.saveActivityEdit = function(actId) {
        const a = A.find(x => String(x.id) === String(actId));
        if (!a) return;
        const newG = document.getElementById('edit-act-g').value;
        const newName = document.getElementById('edit-act-name').value.trim();
        const newKm = parseFloat(document.getElementById('edit-act-km').value);
        const newLoad = parseFloat(document.getElementById('edit-act-load').value);

        actEdits[String(actId)] = {
            g: newG,
            name: newName || a.activityName,
            km: !isNaN(newKm) ? newKm : a.km,
            load: !isNaN(newLoad) ? newLoad : a.load
        };
        localStorage.setItem('bdt_act_edits', JSON.stringify(actEdits));
        applyActivityEdits();

        if (typeof renderAllUI === 'function') renderAllUI();
        if (typeof renderBarChart === 'function') renderBarChart();
        if (typeof renderScatterAndZones === 'function') renderScatterAndZones();
        if (typeof renderCalendarTab === 'function') renderCalendarTab();
        openW(actId);
    };

    window.resetActivityEdit = function(actId) {
        delete actEdits[String(actId)];
        localStorage.setItem('bdt_act_edits', JSON.stringify(actEdits));
        location.reload();
    };

    window.addEventListener('load', function() {
        applyActivityEdits();
        if (typeof renderAllUI === 'function') renderAllUI();
        if (typeof renderBarChart === 'function') renderBarChart();

        // 2. Pokazywanie przycisków dyscyplin (#chips) TYLKO w zakładce "Trening" (tab-summary)
        const origSwitchTab = window.switchTab;
        if (typeof origSwitchTab === 'function') {
            window.switchTab = function(targetId) {
                const chipsEl = document.getElementById('chips');
                const topBarEl = document.querySelector('.top-bar');
                if (chipsEl && topBarEl) {
                    if (targetId === 'tab-summary') {
                        chipsEl.style.display = 'flex';
                        topBarEl.classList.add('with-chips');
                    } else {
                        chipsEl.style.display = 'none';
                        topBarEl.classList.remove('with-chips');
                    }
                }
                origSwitchTab(targetId);
            };
            const activeBtn = document.querySelector('.nav-btn.active');
            const curTab = activeBtn ? activeBtn.dataset.target : 'tab-today';
            const chipsEl = document.getElementById('chips');
            const topBarEl = document.querySelector('.top-bar');
            if (chipsEl && topBarEl) {
                chipsEl.style.display = (curTab === 'tab-summary') ? 'flex' : 'none';
                topBarEl.classList.toggle('with-chips', curTab === 'tab-summary');
            }
        }

        // 3. Wstrzyknięcie panelu edycji treningu (zmiana dyscypliny, nazwy, dystansu, Loadu) do Modala
        const origOpenW = window.openW;
        if (typeof origOpenW === 'function') {
            window.openW = function(id) {
                origOpenW(id);
                const a = A.find(x => String(x.id) === String(id));
                const mb = document.getElementById('mb');
                if (!a || !mb || document.getElementById('edit-act-panel')) return;

                const opts = Object.keys(G).map(k => `<option value="${k}" ${a.g === k ? 'selected' : ''}>${G[k][0]}</option>`).join('');
                const editHtml = `
                <div id="edit-act-panel" style="background:var(--card-hover); border:1px solid var(--ln); border-left:5px solid #AF523D; border-radius:10px; padding:14px 18px; margin-bottom:18px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <small style="font-weight:800; color:var(--accent-primary); text-transform:uppercase; letter-spacing:0.6px;">✎ Edytuj Trening (Zmień Dyscyplinę / Nazwę / Parametry)</small>
                        ${actEdits[String(a.id)] ? `<button onclick="resetActivityEdit('${a.id}')" style="padding:3px 8px; font-size:11px; background:transparent; border:1px solid var(--ln); color:var(--text-dim);">Przywróć oryginał z Garmina</button>` : ''}
                    </div>
                    <div style="display:grid; grid-template-columns: 1.3fr 2fr 0.9fr 0.9fr auto; gap:10px; align-items:end;">
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Dyscyplina</label>
                            <select id="edit-act-g" style="width:100%; font-weight:700;">${opts}</select>
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Nazwa treningu</label>
                            <input id="edit-act-name" value="${esc(a.activityName || G[a.g][0])}" style="width:100%;">
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Dystans (km)</label>
                            <input type="number" step="0.01" id="edit-act-km" value="${(a.km || 0).toFixed(2)}" style="width:100%;">
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Load (pkt)</label>
                            <input type="number" step="1" id="edit-act-load" value="${Math.round(a.load || 0)}" style="width:100%;">
                        </div>
                        <button class="btn-primary" onclick="saveActivityEdit('${a.id}')" style="height:36px; padding:0 18px;">Zapisz zmiany</button>
                    </div>
                </div>`;

                const kpBox = mb.querySelector('.kp');
                if (kpBox) kpBox.insertAdjacentHTML('beforebegin', editHtml);
            };
        }
    });
})();
</script>
</body></html>"""

TEMPLATE = TEMPLATE.replace("</body></html>", CUSTOM_ENHANCEMENTS, 1)

# --- PRZYWRÓCENIE PALETY PIASKOWEJ (#D4B297) + ZACHOWANIE USPRAWNIEŃ ---
TEMPLATE = (
    TEMPLATE
    # 1. Przywrócenie koloru piaskowego (#D4B297 / RGB: 212, 178, 151) w całym szablonie
    .replace("#AF523D", "#D4B297")
    .replace("#af523d", "#D4B297")
    .replace("175, 82, 61", "212, 178, 151")
    .replace("175,82,61", "212,178,151")
    .replace("bd[i] = 175; bd[i+1] = 82; bd[i+2] = 61;", "bd[i] = 212; bd[i+1] = 178; bd[i+2] = 151;")
    # 2. Logo na Welcome Page w kolorze piaskowym (#D4B297)
    .replace("wd[i] = 255; wd[i+1] = 255; wd[i+2] = 255;", "wd[i] = 212; wd[i+1] = 178; wd[i+2] = 151;")
    .replace("wd[i] = 175; wd[i+1] = 82; wd[i+2] = 61;", "wd[i] = 212; wd[i+1] = 178; wd[i+2] = 151;")
    .replace("if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#FFFFFF');", "if(wlImg) wlImg.src = makeFallbackSvgDataUrl('#D4B297');")
    .replace("fill='%23FFFFFF'", "fill='%23D4B297'")
    .replace("stroke='%23FFFFFF'", "stroke='%23D4B297'")
    # 3. Kontrastowe odcienie piaskowe dla dyscyplin na wykresach słupkowych
    .replace("foot: ['Piłka nożna', '#294138']", "foot: ['Piłka nożna', '#B88E6E']")
    .replace("foot:['Piłka nożna','#294138']", "foot:['Piłka nożna','#B88E6E']")
    .replace("foot: ['Piłka nożna', '#D47A66']", "foot: ['Piłka nożna', '#B88E6E']")
    .replace("oth: ['Inne', '#E8A598']", "oth: ['Inne', '#7A9A95']")
    .replace("oth:['Inne','#9EA0A4']", "oth:['Inne','#7A9A95']")
    # 4. Strefy tętna w palecie piaskowo-zielonej
    .replace("['#9EA0A4', '#00423A', '#E8A598', '#D47A66', '#D4B297']", "['#7A9A95', '#294138', '#E6CEBA', '#D4B297', '#00423A']")
    .replace("['#7A9A95', '#294138', '#D4B297', '#212934', '#00423A']", "['#7A9A95', '#294138', '#E6CEBA', '#D4B297', '#00423A']")
    # 5. Usunięcie emotikonów z przełącznika trybu jasnego / ciemnego
    .replace("🌙 Tryb Ciemny (Dark Mode)", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny (Light Mode)", "Tryb Jasny")
    .replace("🌙 Tryb Ciemny", "Tryb Ciemny")
    .replace("☀️ Tryb Jasny", "Tryb Jasny")
)

CUSTOM_ENHANCEMENTS = r"""
<style>
body.dark-mode { --text-mut: #E5E7EB !important; --accent-primary: #D4B297 !important; --accent-tertiary: #D4B297 !important; }
body.dark-mode .nav-btn { color: #FFFFFF !important; }
body.dark-mode .nav-btn.active { background: #D4B297 !important; color: #0E1B1C !important; }
body.dark-mode .chips button { color: #FFFFFF !important; }
body.dark-mode .chips button.on { background: #D4B297 !important; color: #0E1B1C !important; border-color: #D4B297 !important; }
.cal-tag.foot { background: #B88E6E !important; color: #0E1B1C !important; }
.cal-tag.oth { background: #7A9A95 !important; color: #FFFFFF !important; }
#chips { display: none; }
.top-bar { justify-content: flex-end; }
.top-bar.with-chips { justify-content: space-between; }
</style>
<script>
(function() {
    let actEdits = {};
    try { actEdits = JSON.parse(localStorage.getItem('bdt_act_edits') || '{}') || {}; } catch(e) { actEdits = {}; }

    function applyActivityEdits() {
        if (typeof A === 'undefined' || !Array.isArray(A)) return;
        A.forEach(a => {
            const ed = actEdits[String(a.id)];
            if (ed) {
                if (ed.g && G[ed.g]) a.g = ed.g;
                if (ed.name) a.activityName = ed.name;
                if (ed.km != null && !isNaN(ed.km)) a.km = Number(ed.km);
                if (ed.load != null && !isNaN(ed.load)) a.load = Number(ed.load);
            }
        });
        if (typeof PG !== 'undefined' && Array.isArray(PG)) {
            PG.length = 0;
            Object.keys(G).forEach(g => { if (A.some(a => a.g === g)) PG.push(g); });
        }
    }

    window.saveActivityEdit = function(actId) {
        const a = A.find(x => String(x.id) === String(actId));
        if (!a) return;
        const newG = document.getElementById('edit-act-g').value;
        const newName = document.getElementById('edit-act-name').value.trim();
        const newKm = parseFloat(document.getElementById('edit-act-km').value);
        const newLoad = parseFloat(document.getElementById('edit-act-load').value);

        actEdits[String(actId)] = {
            g: newG,
            name: newName || a.activityName,
            km: !isNaN(newKm) ? newKm : a.km,
            load: !isNaN(newLoad) ? newLoad : a.load
        };
        localStorage.setItem('bdt_act_edits', JSON.stringify(actEdits));
        applyActivityEdits();

        if (typeof renderAllUI === 'function') renderAllUI();
        if (typeof renderBarChart === 'function') renderBarChart();
        if (typeof renderScatterAndZones === 'function') renderScatterAndZones();
        if (typeof renderCalendarTab === 'function') renderCalendarTab();
        openW(actId);
    };

    window.resetActivityEdit = function(actId) {
        delete actEdits[String(actId)];
        localStorage.setItem('bdt_act_edits', JSON.stringify(actEdits));
        location.reload();
    };

    window.addEventListener('load', function() {
        applyActivityEdits();
        if (typeof renderAllUI === 'function') renderAllUI();
        if (typeof renderBarChart === 'function') renderBarChart();

        const origSwitchTab = window.switchTab;
        if (typeof origSwitchTab === 'function') {
            window.switchTab = function(targetId) {
                const chipsEl = document.getElementById('chips');
                const topBarEl = document.querySelector('.top-bar');
                if (chipsEl && topBarEl) {
                    if (targetId === 'tab-summary') {
                        chipsEl.style.display = 'flex';
                        topBarEl.classList.add('with-chips');
                    } else {
                        chipsEl.style.display = 'none';
                        topBarEl.classList.remove('with-chips');
                    }
                }
                origSwitchTab(targetId);
            };
            const activeBtn = document.querySelector('.nav-btn.active');
            const curTab = activeBtn ? activeBtn.dataset.target : 'tab-today';
            const chipsEl = document.getElementById('chips');
            const topBarEl = document.querySelector('.top-bar');
            if (chipsEl && topBarEl) {
                chipsEl.style.display = (curTab === 'tab-summary') ? 'flex' : 'none';
                topBarEl.classList.toggle('with-chips', curTab === 'tab-summary');
            }
        }

        const origOpenW = window.openW;
        if (typeof origOpenW === 'function') {
            window.openW = function(id) {
                origOpenW(id);
                const a = A.find(x => String(x.id) === String(id));
                const mb = document.getElementById('mb');
                if (!a || !mb || document.getElementById('edit-act-panel')) return;

                const opts = Object.keys(G).map(k => `<option value="${k}" ${a.g === k ? 'selected' : ''}>${G[k][0]}</option>`).join('');
                const editHtml = `
                <div id="edit-act-panel" style="background:var(--card-hover); border:1px solid var(--ln); border-left:5px solid #D4B297; border-radius:10px; padding:14px 18px; margin-bottom:18px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <small style="font-weight:800; color:var(--accent-primary); text-transform:uppercase; letter-spacing:0.6px;">Edytuj Trening (Zmień Dyscyplinę / Nazwę / Parametry)</small>
                        ${actEdits[String(a.id)] ? `<button onclick="resetActivityEdit('${a.id}')" style="padding:3px 8px; font-size:11px; background:transparent; border:1px solid var(--ln); color:var(--text-dim);">Przywróć oryginał z Garmina</button>` : ''}
                    </div>
                    <div style="display:grid; grid-template-columns: 1.3fr 2fr 0.9fr 0.9fr auto; gap:10px; align-items:end;">
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Dyscyplina</label>
                            <select id="edit-act-g" style="width:100%; font-weight:700;">${opts}</select>
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Nazwa treningu</label>
                            <input id="edit-act-name" value="${esc(a.activityName || G[a.g][0])}" style="width:100%;">
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Dystans (km)</label>
                            <input type="number" step="0.01" id="edit-act-km" value="${(a.km || 0).toFixed(2)}" style="width:100%;">
                        </div>
                        <div>
                            <label style="font-size:10.5px; font-weight:700; color:var(--text-mut); display:block; margin-bottom:4px; text-transform:uppercase;">Load (pkt)</label>
                            <input type="number" step="1" id="edit-act-load" value="${Math.round(a.load || 0)}" style="width:100%;">
                        </div>
                        <button class="btn-primary" onclick="saveActivityEdit('${a.id}')" style="height:36px; padding:0 18px;">Zapisz zmiany</button>
                    </div>
                </div>`;

                const kpBox = mb.querySelector('.kp');
                if (kpBox) kpBox.insertAdjacentHTML('beforebegin', editHtml);
            };
        }
    });
})();
</script>
</body></html>"""

TEMPLATE = TEMPLATE.replace("</body></html>", CUSTOM_ENHANCEMENTS, 1)

html = TEMPLATE.replace("__DATA__", json.dumps(D, ensure_ascii=False).replace("</", "<\\/")).replace("__LOGO_B64__", LOGO_B64)
with open(OUT, "w", encoding="utf-8") as f: f.write(html)
print(f"Zapisano {OUT} (Wersja PRO+ Piaskowy Beż #D4B297, {len(html)//1024} KB)")
if __name__ == "__main__" and "--no-open" not in sys.argv: webbrowser.open("file:///" + OUT.replace("\\", "/"))