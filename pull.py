"""Krok 5: pobiera historię z Garmina do folderu data/ (JSON).
Ponowne uruchomienie dociąga tylko nowe dane.
  python pull.py          - zwykłe odświeżenie (przy pierwszym razie zapyta o zakres)
  python pull.py --full   - pobierz całą historię od początku
"""
import json
import os
import re
import sys
import time
import urllib.error
from datetime import date, timedelta

from common import DATA_DIR, TOKEN_FILE, api_get, get_token

PAUSE = 0.4
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")

ACT_FIELDS = [
    "startTimeLocal", "activityName", "distance", "duration", "movingDuration",
    "elevationGain", "averageHR", "maxHR", "calories", "activityTrainingLoad",
    "aerobicTrainingEffect", "anaerobicTrainingEffect", "averageSpeed", "maxSpeed",
    "averageRunningCadenceInStepsPerMinute", "avgPower", "normPower", "vO2MaxValue",
    "hrTimeInZone_1", "hrTimeInZone_2", "hrTimeInZone_3", "hrTimeInZone_4", "hrTimeInZone_5",
]


# ---------- pliki ----------
def load_json(name, default):
    path = os.path.join(DATA_DIR, name)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def save_json(name, obj):
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, name)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


# ---------- pomocnicze ----------
def dig(d, path):
    for part in path.split("."):
        if isinstance(d, dict):
            d = d.get(part)
        else:
            return None
    return d


def find_date(item):
    if not isinstance(item, dict):
        return None
    for k in ("calendarDate", "summaryDate", "date", "sleepDate", "startDate"):
        v = item.get(k)
        if isinstance(v, str) and DATE_RE.match(v):
            return v[:10]
    for v in item.values():
        if isinstance(v, str) and DATE_RE.match(v):
            return v[:10]
    return None


def to_list(resp, keys=()):
    if isinstance(resp, list):
        return resp
    if isinstance(resp, dict):
        for k in keys:
            if isinstance(resp.get(k), list):
                return resp[k]
        for v in resp.values():
            if isinstance(v, list):
                return v
    return []


def rng(dates):
    dates = sorted(dates)
    return f"{dates[0]} do {dates[-1]}" if dates else "brak danych"


def chunks(start, end, step):
    s = start
    while s <= end:
        e = min(s + timedelta(days=step - 1), end)
        yield s, e
        s = e + timedelta(days=1)


# ---------- klient API ----------
class Api:
    def __init__(self):
        self.token = get_token()

    def get(self, path):
        for attempt in range(3):
            time.sleep(PAUSE)
            try:
                try:
                    return api_get(path, self.token)
                except urllib.error.HTTPError as e:
                    if e.code == 401:  # token wygasł - weź nowy i spróbuj raz jeszcze
                        try:
                            os.remove(TOKEN_FILE)
                        except OSError:
                            pass
                        self.token = get_token()
                        return api_get(path, self.token)
                    raise
            except urllib.error.HTTPError:
                raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(3 * (attempt + 1))


def fetch_chunk(api, make_path, s, e, to_items, stats):
    """Pobiera zakres s..e. Przy HTTP 500 (za duża odpowiedź) dzieli zakres na pół."""
    try:
        return to_items(api.get(make_path(s.isoformat(), e.isoformat())))
    except urllib.error.HTTPError as err:
        if err.code == 500 and s < e:
            mid = s + (e - s) // 2
            return (fetch_chunk(api, make_path, s, mid, to_items, stats)
                    + fetch_chunk(api, make_path, mid + timedelta(days=1), e, to_items, stats))
        if err.code != 404:  # 404 = po prostu brak danych
            stats["errors"] += 1
        return []
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        stats["errors"] += 1
        return []


def pull_series(api, label, fname, make_path, step, start, end, to_items, build):
    data = load_json(fname, {})
    parts = list(chunks(start, end, step))
    stats = {"errors": 0}
    for i, (s, e) in enumerate(parts, 1):
        print(f"\r  {label}: {i}/{len(parts)}   ", end="", flush=True)
        for it in fetch_chunk(api, make_path, s, e, to_items, stats):
            d = find_date(it)
            rec = build(it)
            if d and rec:
                data[d] = rec
        save_json(fname, data)
    print(f"\r  {label}: gotowe ({len(data)} dni z danymi)" + " " * 10)
    if stats["errors"]:
        print(f"    uwaga: {stats['errors']} zapytań się nie powiodło, spróbuję ponownie przy następnym odświeżeniu")
    return data, stats["errors"] == 0


# ---------- budowanie rekordów ----------
def build_daily(it):
    rec = {
        "steps": dig(it, "movement.steps.value"),
        "restingHR": dig(it, "heartRate.restingValue"),
        "stress": dig(it, "stress.avgLevel"),
        "bbMax": dig(it, "bodyBattery.maxValue"),
        "bbMin": dig(it, "bodyBattery.minValue"),
        "modMin": dig(it, "intensityMinutes.moderate"),
        "vigMin": dig(it, "intensityMinutes.vigorous"),
        "resp": dig(it, "respiration.avgValue"),
    }
    return rec if any(v is not None for v in rec.values()) else None


def build_sleep(it):
    total = it.get("sleepTimeSeconds")
    if not total:
        return None
    return {
        "total": total,
        "deep": it.get("deepSleepSeconds"),
        "light": it.get("lightSleepSeconds"),
        "rem": it.get("remSleepSeconds"),
        "awake": it.get("awakeSleepSeconds"),
        "score": dig(it, "sleepScores.overall.value"),
        "raw": it,
    }


def build_hrv(it):
    rec = {
        "lastNight": it.get("lastNightAvg"),
        "weekly": it.get("weeklyAvg"),
        "status": it.get("status"),
        "baseline": it.get("baseline"),
    }
    return rec if (rec["lastNight"] is not None or rec["weekly"] is not None) else None


def build_weight(it):
    g = dig(it, "latestWeight.weight")
    return {"kg": round(g / 1000, 2)} if isinstance(g, (int, float)) and g > 0 else None


def slim_activity(a):
    out = {"id": a.get("activityId"), "type": dig(a, "activityType.typeKey")}
    for f in ACT_FIELDS:
        out[f] = a.get(f)
    return {k: v for k, v in out.items() if v is not None}


# ---------- aktywności ----------
def fetch_activity_page(api, start, limit):
    try:
        resp = api.get(f"/activitylist-service/activities/search/activities?start={start}&limit={limit}")
        return resp if isinstance(resp, list) else to_list(resp)
    except urllib.error.HTTPError as e:
        if e.code == 500 and limit > 1:
            h = limit // 2
            return fetch_activity_page(api, start, h) + fetch_activity_page(api, start + h, limit - h)
        if e.code == 500:
            return [None]  # pojedyncza aktywność, której nie da się pobrać - pomijamy
        raise


def pull_activities(api, cutoff, forced):
    known = {a["id"]: a for a in load_json("activities.json", []) if a.get("id") is not None}
    old_ids = set(known)
    start = 0
    while True:
        page = fetch_activity_page(api, start, 20)
        real = [slim_activity(a) for a in page if a and a.get("activityId") is not None]
        for a in real:
            day = (a.get("startTimeLocal") or "")[:10]
            if cutoff and day and day < cutoff.isoformat():
                continue
            known[a["id"]] = a
        print(f"\r  Aktywności: {len(known)} pobranych (strona {start // 20 + 1})   ", end="", flush=True)
        if len(page) < 20:
            break
        if cutoff and real and min((a.get("startTimeLocal") or "9999")[:10] for a in real) < cutoff.isoformat():
            break
        if old_ids and not forced and real and all(a["id"] in old_ids for a in real):
            break
        start += 20
    acts = sorted(known.values(), key=lambda a: a.get("startTimeLocal", ""), reverse=True)
    save_json("activities.json", acts)
    print(f"\r  Aktywności: gotowe ({len(acts)})" + " " * 20)
    return acts


# ---------- główny przebieg ----------
def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    state = load_json("state.json", {})
    forced = "--full" in sys.argv
    if forced:
        state["mode"] = "full"
        state["series_through"] = {}
    if not state.get("mode"):
        print("Jaki zakres danych pobrać?")
        print("  1 = ostatnie 12 miesięcy (szybko, domyślnie)")
        print("  2 = cała historia (kilka minut dłużej)")
        state["mode"] = "full" if input("Wybierz 1 lub 2 [1]: ").strip() == "2" else "12m"
        forced = state["mode"] == "full"
    state.setdefault("series_through", {})

    today = date.today()
    cutoff = None if state["mode"] == "full" else today - timedelta(days=365)
    print(f"\nPobieram dane ({'cała historia' if cutoff is None else 'ostatnie 12 miesięcy'})...")
    api = Api()

    acts = pull_activities(api, cutoff, forced)

    def series_start(name):
        through = state["series_through"].get(name)
        if through and not forced:
            return date.fromisoformat(through) - timedelta(days=7)
        if cutoff:
            return cutoff
        days = [a["startTimeLocal"][:10] for a in acts if a.get("startTimeLocal")]
        return date.fromisoformat(min(days)) - timedelta(days=30) if days else today - timedelta(days=365)

    series = [
        ("daily", "Podsumowania dni", "daily.json", 60,
         lambda s, e: f"/usersummary-service/v2/dailysummaries?startDate={s}&endDate={e}",
         lambda r: to_list(r, ("data",)), build_daily),
        ("sleep", "Sen", "sleep.json", 30,
         lambda s, e: f"/sleep-service/sleep/dailySleepSummariesByDate?startDate={s}&endDate={e}",
         lambda r: to_list(r), build_sleep),
        ("hrv", "HRV", "hrv.json", 365,
         lambda s, e: f"/hrv-service/hrv/daily/{s}/{e}",
         lambda r: to_list(r.get("hrvSummaries") if isinstance(r, dict) else r, ("hrvSummaries",)), build_hrv),
        ("weight", "Waga", "weight.json", 90,
         lambda s, e: f"/weight-service/weight/range/{s}/{e}",
         lambda r: to_list(r.get("dailyWeightSummaries") if isinstance(r, dict) else r, ("dailyWeightSummaries",)),
         build_weight),
    ]
    results = {}
    for key, label, fname, step, mk, items, build in series:
        data, ok = pull_series(api, label, fname, mk, step, series_start(key), today, items, build)
        results[key] = data
        if ok:
            state["series_through"][key] = today.isoformat()
        save_json("state.json", state)

    for name, path in [("fitness_age", f"/fitnessage-service/fitnessage/v2/{today.isoformat()}"),
                       ("hr_zones", "/biometric-service/heartRateZones/v2")]:
        try:
            save_json(name + ".json", api.get(path))
        except Exception:
            print(f"  {name}: pominięto (brak danych)")

    state["last_run"] = today.isoformat()
    save_json("state.json", state)

    adays = [a["startTimeLocal"][:10] for a in acts if a.get("startTimeLocal")]
    print("\n===== PODSUMOWANIE =====")
    print(f"Aktywności:   {len(acts)}  ({rng(adays)})")
    print(f"Dni:          {len(results['daily'])}  ({rng(results['daily'])})")
    print(f"Noce (sen):   {len(results['sleep'])}  ({rng(results['sleep'])})")
    print(f"Noce z HRV:   {len(results['hrv'])}")
    print(f"Ważenia:      {len(results['weight'])}")
    print("Dane zapisane w folderze data\\")


if __name__ == "__main__":
    main()
