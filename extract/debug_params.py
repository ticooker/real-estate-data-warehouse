from curl_cffi import requests as cffi_requests
import json
import re

session = cffi_requests.Session(impersonate="chrome120")
session.get("https://www.nhatot.com/", timeout=15)

url = "https://www.nhatot.com/mua-ban-nha-dat-tp-ho-chi-minh-gia-tu-1-ty-den-2-ty-sdpr2"
resp = session.get(url, timeout=15)

match = re.search(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
    resp.text, re.DOTALL,
)
data = json.loads(match.group(1))
ads = data["props"]["pageProps"]["initialState"]["adlisting"]["data"]["ads"]

# In ra toàn bộ id xuất hiện trong params của 5 tin đầu
all_ids = set()
for ad in ads[:5]:
    print(f"\n--- Tin: {ad.get('subject', '')[:50]} ---")
    for p in ad.get("params", []):
        print(f"  id={p['id']!r}  label={p.get('label')!r}  value={p.get('value')!r}")
        all_ids.add(p["id"])

print("\n\nTất cả id duy nhất tìm thấy:", all_ids)