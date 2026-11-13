"""Pobiera odcinki (kilometry) i trasy GPS do data/splits.json i data/tracks.json.
Korzysta z plików .fit pobieranych z Garmin Connect.
Działa przyrostowo: pobiera tylko te, których jeszcze nie ma."""
import re
import urllib.error
import urllib.request
import io
import zipfile

from pull import Api, load_json, save_json

PATH = "/download-service/files/activity/{id}"

def get_raw_bytes(api, path):
    """Wykonuje zapytanie API, ale zwraca surowe bajty, omijając ewentualne parsowanie JSON."""
    original_urlopen = urllib.request.urlopen
    raw_data = None
    captured_exc = None

    def mock_urlopen(req, *args, **kwargs):
        nonlocal raw_data, captured_exc
        try:
            resp = original_urlopen(req, *args, **kwargs)
            raw_data = resp.read()
        except Exception as e:
            captured_exc = e
            raise
        
        class DummyResponse:
            def read(self): return b'{}'
            def close(self): pass
            def __enter__(self): return self
            def __exit__(self, *a): pass
            @property
            def status(self): return getattr(resp, 'status', 200)
            def getcode(self): return getattr(resp, 'getcode', lambda: 200)()
        return DummyResponse()

    urllib.request.urlopen = mock_urlopen
    try:
        api.get(path)
    except Exception:
        pass
    finally:
        urllib.request.urlopen = original_urlopen
        
    if captured_exc:
        raise captured_exc
        
    return raw_data

def parse_fit_data(fit_bytes):
    import fitparse
    try:
        fitfile = fitparse.FitFile(fit_bytes)
    except Exception:
        return [], []
        
    # 1. Wyciąganie okrążeń (Laps)
    laps = []
    for index, msg in enumerate(fitfile.get_messages('lap'), 1):
        lap_data = {r.name: r.value for r in msg}
        
        d = lap_data.get("total_distance")
        t = lap_data.get("total_timer_time") or lap_data.get("total_elapsed_time")
        v = lap_data.get("avg_speed")
        hr = lap_data.get("avg_heart_rate")
        hx = lap_data.get("max_heart_rate")
        
        cad = lap_data.get("avg_running_cadence") or lap_data.get("avg_cadence")
        if cad is not None and 0 < cad < 130:
            cad = cad * 2
            
        eg = lap_data.get("total_ascent")
        el = lap_data.get("total_descent")
        p = lap_data.get("avg_power")
        
        intensity_val = lap_data.get("intensity")
        mapping = {0: "ACTIVE", 1: "REST", 2: "WARMUP", 3: "COOLDOWN", 4: "RECOVERY", 5: "INTERVAL"}
        it = mapping.get(intensity_val)
        
        l = {
            "i": index, "d": d, "t": t, "v": v, "hr": hr, "hx": hx,
            "cad": cad, "eg": eg, "el": el, "p": p, "it": it
        }
        laps.append({k: round(v, 2) if isinstance(v, float) else v for k, v in l.items() if v is not None})
        
    # 2. Wyciąganie trasy GPS (Records)
    track = []
    records = list(fitfile.get_messages('record'))
    
    # Skracamy gęstość punktów do maksymalnie ~500 na trening by nie zabić przeglądarki
    step = max(1, len(records) // 500) 
    
    for msg in records[::step]:
        lat, lon = None, None
        for r in msg:
            if r.name == 'position_lat': lat = r.value
            elif r.name == 'position_long': lon = r.value
            
        if lat is not None and lon is not None:
            # Konwersja jednostek semicircles na stopnie geograficzne
            lat_deg = lat * (180.0 / (2**31))
            lon_deg = lon * (180.0 / (2**31))
            track.append([round(lat_deg, 5), round(lon_deg, 5)])
            
    return laps, track

def process_activity_data(raw_data):
    if not raw_data:
        return [], []
        
    try:
        with zipfile.ZipFile(io.BytesIO(raw_data)) as z:
            fit_filename = next((name for name in z.namelist() if name.lower().endswith('.fit')), None)
            if not fit_filename:
                return [], []
            fit_bytes = z.read(fit_filename)
    except zipfile.BadZipFile:
        fit_bytes = raw_data
        
    return parse_fit_data(fit_bytes)

def main():
    acts = load_json("activities.json", [])
    splits = load_json("splits.json", {})
    tracks = load_json("tracks.json", {})
    
    # Szukamy biegów i rowerów, które nie mają jeszcze wyciągniętych tras GPS LUB okrążeń
    todo = [a for a in acts if re.search("run|bike|cycl", a.get("type") or "") and (str(a["id"]) not in tracks)]
    
    print(f"Treningi do przetworzenia (FIT): {len(todo)} (już w bazie: {len(tracks)})")
    if not todo:
        return
        
    api = Api()
    fails = 0
    
    for n, a in enumerate(todo, 1):
        print(f"\r  Pobieranie plików i tras: {n}/{len(todo)}   ", end="", flush=True)
        act_id = a["id"]
        
        try:
            raw_data = get_raw_bytes(api, PATH.format(id=act_id))
            if raw_data:
                laps, track = process_activity_data(raw_data)
                splits[str(act_id)] = laps if laps else []
                tracks[str(act_id)] = track if track else []
            else:
                splits[str(act_id)] = []
                tracks[str(act_id)] = []
            fails = 0
            
        except urllib.error.HTTPError as e:
            if e.code == 404:
                # Plik nie istnieje (np. ręcznie dodany wpis)
                splits[str(act_id)] = []
                tracks[str(act_id)] = []
                fails = 0
            else:
                fails += 1
                if fails >= 3:
                    print(f"\n\nGarmin odrzuca pobieranie (HTTP {e.code}).")
                    break
        except Exception as e:
            splits[str(act_id)] = []
            tracks[str(act_id)] = []
            fails = 0
            continue
            
        save_json("splits.json", splits)
        save_json("tracks.json", tracks)
        
    print(f"\nGotowe. Zaktualizowano bazy odcinków i tras.")

if __name__ == "__main__":
    main()