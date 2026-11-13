"""Krok 3: test połączenia. Pokazuje 5 ostatnich aktywności. Nie wypisuje klucza."""
from common import load_key, get_token, api_get

print("Klucz w .env.local:", "ustawiony" if load_key() else "PUSTY")
token = get_token()
print("Token: OK")
items = api_get("/activitylist-service/activities/search/activities?start=0&limit=5", token) or []
print(f"\nOstatnie aktywności ({len(items)}):")
for a in items:
    date = (a.get("startTimeLocal") or "")[:10]
    typ = (a.get("activityType") or {}).get("typeKey", "?")
    km = (a.get("distance") or 0) / 1000
    print(f"  {date}  {typ:<20} {km:6.2f} km")
print("\nPołączenie działa.")
