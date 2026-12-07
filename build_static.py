import os
import json
import importlib
from dotenv import load_dotenv

load_dotenv()
load_dotenv(".env.local")

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "").strip()
ADMIN_USER = os.environ.get("BTD_USERNAME", "damian")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "damianodk/btd")


def build():
    os.makedirs(DIST, exist_ok=True)

    import btd
    importlib.reload(btd)

    # 1. Manifest PWA dostosowany do podścieżki /btd/ na GitHub Pages
    manifest = {
        "name": "BTD Performance OS",
        "short_name": "BTD OS",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#0B1415",
        "theme_color": "#00423A",
        "orientation": "portrait-primary",
        "icons": [
            {
                "src": "data:image/svg+xml;utf8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 192 192'%3E%3Crect width='192' height='192' rx='36' fill='%2300423A'/%3E%3Ctext x='96' y='124' text-anchor='middle' fill='%23D4B297' font-family='Georgia,serif' font-size='84' font-weight='bold'%3Ebtd%3C/text%3E%3C/svg%3E",
                "sizes": "192x192",
                "type": "image/svg+xml",
            }
        ],
    }
    with open(os.path.join(DIST, "manifest.json"), "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, ensure_ascii=False, indent=2)

    # 2. Złożenie głównego HTML z danych btd.D + btd.TEMPLATE
    html = (
        btd.TEMPLATE
        .replace("__DATA__", json.dumps(btd.D, ensure_ascii=False).replace("</", "<\\/"))
        .replace("__LOGO_B64__", btd.LOGO_B64)
    )

    fonts_head = (
        '<link rel="manifest" href="./manifest.json">'
        '<meta name="theme-color" content="#00423A">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
        '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:'
        'ital,wght@0,400;0,500;0,600;0,700;1,400&family=Source+Serif+4:'
        'ital,opsz,wght@0,8..60,400;0,8..60,500;0,8..60,600;0,8..60,700&display=swap" rel="stylesheet">'
        '<script src="https://unpkg.com/konva@9.3.15/konva.min.js" defer></script>'
        '<style>a[href="/logout"] { display: none !important; }</style>'
    )
    html = html.replace("</head>", fonts_head + "\n</head>", 1)

    # 3. Adapter dla GitHub Pages: /api/state -> Supabase REST (obsługa sb_publishable_ i eyJ) + /api/sync-garmin -> Actions
    db_connected = "true" if (SUPABASE_URL and SUPABASE_ANON_KEY) else "false"
    static_bridge = f"""<script>
    window.BTD_STATIC_PAGES = true;
    window.BTD_CLOUD_CONNECTED = {db_connected};
    (function() {{
        const SB_URL = {json.dumps(SUPABASE_URL)};
        const SB_KEY = {json.dumps(SUPABASE_ANON_KEY)};
        const USER = {json.dumps(ADMIN_USER)};
        const ACTIONS_URL = "https://github.com/{GITHUB_REPO}/actions/workflows/deploy.yml";
        const PROTECT_ARRAYS = new Set([
            "bdt_body_comp", "btd_races_library", "btd_training_plans_v3",
            "bdt_planned_workouts", "bdt_gym_workouts"
        ]);
        const origFetch = window.fetch.bind(window);
        const origSet = localStorage.setItem.bind(localStorage);

        function sbHeaders(extra) {{
            const h = Object.assign({{ apikey: SB_KEY }}, extra || {{}});
            if (SB_KEY.startsWith("eyJ")) {{
                h.Authorization = `Bearer ${{SB_KEY}}`;
            }}
            return h;
        }}

        async function sbGetState() {{
            if (!SB_URL || !SB_KEY) return {{}};
            try {{
                const res = await origFetch(
                    `${{SB_URL}}/rest/v1/btd_user_state?username=eq.${{encodeURIComponent(USER)}}&select=state`,
                    {{ headers: sbHeaders() }}
                );
                if (!res.ok) return {{}};
                const rows = await res.json();
                return (Array.isArray(rows) && rows[0] && rows[0].state) ? rows[0].state : {{}};
            }} catch (e) {{ return {{}}; }}
        }}

        async function sbSaveState(incoming) {{
            if (!SB_URL || !SB_KEY) return false;
            try {{
                const existing = await sbGetState();
                const merged = Object.assign({{}}, existing);
                Object.keys(incoming || {{}}).forEach(k => {{
                    const v = incoming[k];
                    const oldV = existing[k];
                    if ((v === "" || v === "[]" || v === "{{}}") && oldV && oldV !== "[]" && oldV !== "{{}}") return;
                    if (PROTECT_ARRAYS.has(k) && typeof v === "string" && typeof oldV === "string") {{
                        try {{
                            const na = JSON.parse(v), oa = JSON.parse(oldV);
                            if (Array.isArray(na) && Array.isArray(oa) && na.length === 0 && oa.length > 0) return;
                        }} catch (e) {{}}
                    }}
                    merged[k] = v;
                }});
                const res = await origFetch(`${{SB_URL}}/rest/v1/btd_user_state`, {{
                    method: "POST",
                    headers: sbHeaders({{
                        "Content-Type": "application/json",
                        Prefer: "resolution=merge-duplicates"
                    }}),
                    body: JSON.stringify({{ username: USER, state: merged }})
                }});
                return res.ok;
            }} catch (e) {{ return false; }}
        }}

        // Przechwycenie zapytań do lokalnego backendu Flask na GitHub Pages
        window.fetch = async function(input, init) {{
            const url = typeof input === "string" ? input : (input && input.url) || "";
            if (url === "/api/state" || url.endsWith("/api/state")) {{
                const method = (init && init.method || "GET").toUpperCase();
                if (method === "POST") {{
                    let body = {{}};
                    try {{ body = JSON.parse((init && init.body) || "{{}}"); }} catch (e) {{}}
                    const ok = await sbSaveState(body);
                    return new Response(JSON.stringify({{ saved: ok }}), {{
                        status: 200, headers: {{ "Content-Type": "application/json" }}
                    }});
                }}
                const st = await sbGetState();
                return new Response(JSON.stringify(st), {{
                    status: 200, headers: {{ "Content-Type": "application/json" }}
                }});
            }}
            if (url === "/api/sync-garmin" || url.endsWith("/api/sync-garmin")) {{
                window.open(ACTIONS_URL, "_blank", "noopener");
                return new Response(JSON.stringify({{
                    ok: false,
                    error: "Synchronizacja Garmina na GitHub Pages działa automatycznie (08:00 i 21:00) lub przez przycisk Run workflow w otwartej karcie GitHub Actions."
                }}), {{ status: 200, headers: {{ "Content-Type": "application/json" }} }});
            }}
            return origFetch(input, init);
        }};

        // Wczytanie stanu z Supabase po starcie strony (bez nadpisywania bogatszych tablic lokalnych)
        if (SB_URL && SB_KEY) {{
            sbGetState().then(cloud => {{
                if (!cloud || typeof cloud !== "object") return;
                let updated = false;
                Object.keys(cloud).forEach(k => {{
                    const cv = cloud[k];
                    if (cv === undefined || cv === null || cv === "") return;
                    const lv = localStorage.getItem(k);
                    if (lv && PROTECT_ARRAYS.has(k)) {{
                        try {{
                            const ca = JSON.parse(cv), la = JSON.parse(lv);
                            if (Array.isArray(la) && Array.isArray(ca) && la.length > ca.length) return;
                        }} catch (e) {{}}
                    }}
                    if (lv !== cv) {{ origSet(k, cv); updated = true; }}
                }});
                if (updated && !sessionStorage.getItem("btd_cloud_hydrated")) {{
                    sessionStorage.setItem("btd_cloud_hydrated", "1");
                    location.reload();
                }}
            }});
        }}

        // Automatyczny zapis zmian z localStorage do Supabase (z debouncingiem 800 ms)
        let saveTimer = null;
        localStorage.setItem = function(k, v) {{
            origSet(k, v);
            if (!SB_URL || !SB_KEY) return;
            clearTimeout(saveTimer);
            saveTimer = setTimeout(() => {{
                const payload = {{}};
                for (let i = 0; i < localStorage.length; i++) {{
                    const key = localStorage.key(i);
                    if (key && key !== "gemini_api_key") payload[key] = localStorage.getItem(key);
                }}
                sbSaveState(payload);
            }}, 800);
        }};
    }})();
    </script>"""
    html = html.replace("<script>", static_bridge + "\n<script>", 1)

    # 4. Dołączenie przycisku sync w sidebarze (dla spójności z v3_suite.html)
    sidebar_actions = """
    <div style="padding:0 12px 12px; display:flex; flex-direction:column; gap:6px;">
      <button type="button" id="btd-sync-garmin-btn" style="width:100%; padding:9px; border-radius:10px; background:#00423A; color:#FFFFFF; border:none; font-family:'IBM Plex Sans',sans-serif; font-size:11.5px; font-weight:700; cursor:pointer; letter-spacing:0.3px;">↻ Pobierz z Garmina</button>
    </div>"""
    html = html.replace("</aside>", sidebar_actions + "\n</aside>", 1)

    # 5. Wstrzyknięcie całego v3_suite.html (V4–V10)
    v3_path = os.path.join(HERE, "v3_suite.html")
    if os.path.exists(v3_path):
        with open(v3_path, "r", encoding="utf-8") as vf:
            v3_html = vf.read()
        if "</body>" in html:
            html = html.replace("</body>", v3_html + "\n</body>", 1)
        else:
            html += v3_html

    out_path = os.path.join(DIST, "index.html")
    with open(out_path, "w", encoding="utf-8") as out:
        out.write(html)

    # Pusty plik .nojekyll zapewnia czyste serwowanie na GitHub Pages
    open(os.path.join(DIST, ".nojekyll"), "w").close()
    print(f"OK: Zbudowano statyczny raport -> {out_path} ({os.path.getsize(out_path) // 1024} KB)")


if __name__ == "__main__":
    build()