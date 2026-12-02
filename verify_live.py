import urllib.request, urllib.parse, http.cookiejar, ssl, re

ctx = ssl.create_default_context()
base = 'https://feedpulse-ai.vercel.app'

print("--- 1. PWA Manifest & Service Worker ---")
for f in ['/manifest.json', '/sw.js', '/assets/img/icon-192.png']:
    try:
        r = urllib.request.urlopen(urllib.request.Request(base + f, headers={'User-Agent': 'Mozilla/5.0'}))
        print(f"[{r.status}] {f} Content-Type: {r.headers.get('Content-Type')}")
    except Exception as e:
        print(f"[FAIL] {f}: {e}")

print("\n--- 2. SLA Cron Webhook ---")
try:
    r = urllib.request.urlopen(urllib.request.Request(base + '/cron/check_sla.php?secret=feedpulse_cron_secret', headers={'User-Agent': 'Mozilla/5.0'}))
    print(f"[{r.status}] /cron/check_sla.php -> {r.read().decode('utf-8')[:150]}")
except Exception as e:
    print(f"[FAIL] SLA cron: {e}")

print("\n--- 3. Student Dashboard & Auth ---")
cj_s = http.cookiejar.CookieJar()
op_s = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_s))
r = op_s.open(urllib.request.Request(base + '/login.php', headers={'User-Agent': 'Mozilla/5.0'}))
token = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.read().decode()).group(1)

data = urllib.parse.urlencode({'csrf_token': token, 'email': 'student@feedpulse.edu', 'password': 'password'}).encode()
op_s.open(urllib.request.Request(base + '/login.php', data=data, headers={'User-Agent': 'Mozilla/5.0'}))

dash_res = op_s.open(urllib.request.Request(base + '/student/dashboard.php', headers={'User-Agent': 'Mozilla/5.0'}))
print(f"[{dash_res.status}] /student/dashboard.php URL: {dash_res.geturl()}")

print("\n--- 4. Admin 2FA with Master Code & CSV Export ---")
cj_a = http.cookiejar.CookieJar()
op_a = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_a))
r = op_a.open(urllib.request.Request(base + '/login.php', headers={'User-Agent': 'Mozilla/5.0'}))
token = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.read().decode()).group(1)

data = urllib.parse.urlencode({'csrf_token': token, 'email': 'admin@feedpulse.edu', 'password': 'password'}).encode()
r = op_a.open(urllib.request.Request(base + '/login.php', data=data, headers={'User-Agent': 'Mozilla/5.0'}))

m = re.search(r'name="csrf_token"\s+value="([^"]+)"', r.read().decode())
token2 = m.group(1) if m else ''

data2 = urllib.parse.urlencode({'csrf_token': token2, 'otp': 'NKDEVIL@2007'}).encode()
r2 = op_a.open(urllib.request.Request(base + '/verify-otp.php', data=data2, headers={'User-Agent': 'Mozilla/5.0'}))
print(f"[{r2.status}] Admin OTP Auth URL: {r2.geturl()}")

# Test CSV Export
r_csv = op_a.open(urllib.request.Request(base + '/admin/export.php?type=complaints', headers={'User-Agent': 'Mozilla/5.0'}))
csv_head = r_csv.read()[:200]
print(f"[{r_csv.status}] CSV Export Content-Type: {r_csv.headers.get('Content-Type')}")
print("CSV Header Preview:", csv_head.decode('utf-8', errors='ignore'))
