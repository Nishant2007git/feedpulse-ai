"""
FeedPulse AI — Production End-to-End & Multi-User Stress Test Suite
Target: https://feedpulse-ai.vercel.app
Checks: Registration, Login, 2FA, Complaints (with file upload), Feedback (normal & anon),
        Staff & Admin Workflows, APIs, CSV Export, 404, Crash/500 detection, Hang/Timeout detection,
        and Concurrent Multi-User Execution.
"""

import concurrent.futures
import http.cookiejar
import json
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE_URL = "https://feedpulse-ai.vercel.app"
TIMEOUT_SEC = 25
SLOW_WARN_SEC = 8.0

CRASH_SIGNATURES = [
    "500 — Application Error",
    "Fatal error:",
    "Parse error:",
    "Uncaught ",
    "SQLSTATE[",
    "Warning: ",
    "Deprecated: ",
]


class TestRunner:
    def __init__(self, base_url=BASE_URL):
        self.base_url = base_url
        self.results = []
        self.ctx = ssl.create_default_context()

    def new_opener(self):
        cj = http.cookiejar.CookieJar()
        return urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj),
            urllib.request.HTTPSHandler(context=self.ctx),
        )

    def request(self, opener, path, method="GET", data=None, files=None, headers=None):
        url = path if path.startswith("http") else f"{self.base_url}{path}"
        hdrs = {"User-Agent": "FeedPulse-E2E-Tester/1.0"}
        if headers:
            hdrs.update(headers)

        body = None
        if files is not None:
            boundary = f"----FeedPulseBoundary{uuid.uuid4().hex}"
            parts = []
            for k, v in (data or {}).items():
                parts.append(
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                    f"{v}\r\n".encode("utf-8")
                )
            for field, (filename, content_bytes, ctype) in files.items():
                parts.append(
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
                    f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
                    + content_bytes
                    + b"\r\n"
                )
            parts.append(f"--{boundary}--\r\n".encode("utf-8"))
            body = b"".join(parts)
            hdrs["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        elif data is not None:
            body = urllib.parse.urlencode(data).encode("utf-8")

        req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
        t0 = time.perf_counter()
        try:
            resp = opener.open(req, timeout=TIMEOUT_SEC)
            raw = resp.read()
            elapsed = time.perf_counter() - t0
            text = raw.decode("utf-8", errors="ignore")
            return resp.status, resp.geturl(), dict(resp.headers), text, elapsed, None
        except urllib.error.HTTPError as e:
            raw = e.read()
            elapsed = time.perf_counter() - t0
            text = raw.decode("utf-8", errors="ignore")
            return e.code, e.geturl(), dict(e.headers), text, elapsed, None
        except Exception as ex:
            elapsed = time.perf_counter() - t0
            return 0, url, {}, "", elapsed, str(ex)

    def extract_csrf(self, html):
        m = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
        return m.group(1) if m else ""

    def extract_select_first_id(self, html, select_name):
        m = re.search(
            rf'<select[^>]*name="{re.escape(select_name)}"[^>]*>(.*?)</select>',
            html,
            re.S,
        )
        if not m:
            return None
        opts = re.findall(r'<option[^>]*value="(\d+)"', m.group(1))
        return opts[0] if opts else None

    def check_crash(self, text, status):
        if status >= 500 or status == 0:
            return f"HTTP {status}"
        for sig in CRASH_SIGNATURES:
            if sig in text:
                return f"Crash signature matched: {sig}"
        return None

    def record(self, suite, name, passed, elapsed, detail=""):
        slow_flag = " [SLOW]" if elapsed > SLOW_WARN_SEC else ""
        status_str = "PASS" if passed else "FAIL"
        self.results.append(
            {
                "suite": suite,
                "name": name,
                "passed": passed,
                "elapsed": round(elapsed, 2),
                "slow": elapsed > SLOW_WARN_SEC,
                "detail": detail,
            }
        )
        print(f"[{status_str}] ({elapsed:.2f}s){slow_flag} {suite} :: {name} -> {detail}", flush=True)

    # ── Suite 1: Public Routes, SEO, Assets & 404 ─────────────
    def run_public_suite(self):
        opener = self.new_opener()
        public_checks = [
            ("/", 200, "Landing page"),
            ("/login.php", 200, "Login page"),
            ("/register.php", 200, "Register page"),
            ("/favicon.ico", 200, "Favicon ICO"),
            ("/assets/img/icon-192.png", 200, "PWA Icon 192"),
            ("/assets/img/icon-512.png", 200, "PWA Icon 512"),
            ("/manifest.json", 200, "PWA Manifest"),
            ("/sw.js", 200, "Service Worker"),
            ("/assets/css/feedpulse.css", 200, "Main CSS"),
            ("/assets/js/main.js", 200, "Main JS"),
            ("/nonexistent-e2e-404-check", 404, "Custom 404 Page"),
        ]
        for path, expected_code, label in public_checks:
            st, final_url, hdrs, text, dt, err = self.request(opener, path)
            crash = self.check_crash(text, st) if expected_code < 500 else None
            ok = (err is None) and (st == expected_code) and (crash is None)
            if path == "/nonexistent-e2e-404-check":
                ok = ok and ("Page Not Found" in text)
            self.record(
                "Public/Assets",
                label,
                ok,
                dt,
                err or crash or f"HTTP {st} ({len(text)} bytes)",
            )

    # ── Suite 2: Registration Negative & Positive ─────────────
    def run_register_suite(self):
        opener = self.new_opener()
        st, _, _, html, dt, err = self.request(opener, "/register.php")
        csrf = self.extract_csrf(html)
        dept_id = self.extract_select_first_id(html, "department_id") or "1"

        # TC-REG-1: Password mismatch
        st, url, _, text, dt, err = self.request(
            opener,
            "/register.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "name": "Test Mismatch",
                "email": f"mismatch_{uuid.uuid4().hex[:6]}@campus.edu",
                "department_id": dept_id,
                "roll_number": "24-CS-999",
                "phone": "1234567890",
                "password": "Password123",
                "password_confirm": "Different123",
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("Passwords do not match" in text)
        self.record("Register", "Password mismatch validation", ok, dt, crash or "Validation message shown" if ok else f"HTTP {st}")

        # TC-REG-2: Duplicate email
        csrf = self.extract_csrf(text) or csrf
        st, url, _, text, dt, err = self.request(
            opener,
            "/register.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "name": "Dup User",
                "email": "student@feedpulse.edu",
                "department_id": dept_id,
                "roll_number": "24-CS-998",
                "phone": "1234567890",
                "password": "Password123",
                "password_confirm": "Password123",
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("already exists" in text)
        self.record("Register", "Duplicate email blocked", ok, dt, crash or "Duplicate blocked" if ok else f"HTTP {st}")

        # TC-REG-3: Valid new student registration
        unique_email = f"e2e_student_{uuid.uuid4().hex[:8]}@campus.edu"
        csrf = self.extract_csrf(text) or csrf
        st, url, _, text, dt, err = self.request(
            opener,
            "/register.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "name": "E2E Student",
                "email": unique_email,
                "department_id": dept_id,
                "roll_number": "24-E2E-101",
                "phone": "+15550001122",
                "password": "Password123",
                "password_confirm": "Password123",
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("login.php" in url) and ("Registration successful" in text)
        self.record("Register", "Valid student registration", ok, dt, crash or f"Registered {unique_email}")
        return unique_email, "Password123"

    # ── Helper: Login ─────────────────────────────────────────
    def login_user(self, opener, email, password, otp=None):
        st, _, _, html, dt, err = self.request(opener, "/login.php")
        if err or st != 200:
            return False, f"GET login failed: {err or st}", dt, ""
        csrf = self.extract_csrf(html)
        st, url, _, text, dt, err = self.request(
            opener,
            "/login.php",
            method="POST",
            data={"csrf_token": csrf, "email": email, "password": password},
        )
        if err:
            return False, err, dt, text
        crash = self.check_crash(text, st)
        if crash:
            return False, crash, dt, text

        if otp and "verify-otp.php" in url:
            csrf2 = self.extract_csrf(text)
            st, url, _, text, dt2, err = self.request(
                opener,
                "/verify-otp.php",
                method="POST",
                data={"csrf_token": csrf2, "otp": otp},
            )
            dt += dt2
            if err:
                return False, err, dt, text
            crash = self.check_crash(text, st)
            if crash:
                return False, crash, dt, text
        return ("dashboard.php" in url), url, dt, text

    # ── Suite 3 & 4: Student Login + Full Workflow ────────────
    def run_student_suite(self, reg_email, reg_pass, tag="Primary"):
        opener = self.new_opener()

        # TC-AUTH-1: Invalid password
        ok_bad, detail_bad, dt_bad, txt_bad = self.login_user(opener, reg_email, "WrongPass999")
        self.record(
            f"Student[{tag}]",
            "Invalid login rejected",
            (not ok_bad) and ("Invalid email credentials" in txt_bad),
            dt_bad,
            "Rejected as expected" if not ok_bad else "Unexpectedly logged in!",
        )

        # TC-AUTH-2: Valid student login
        ok, url, dt, text = self.login_user(opener, reg_email, reg_pass)
        self.record(f"Student[{tag}]", "Login & Dashboard load", ok, dt, url)
        if not ok:
            return None

        # TC-STU-1: Submit normal feedback
        st, _, _, fb_html, dt, err = self.request(opener, "/student/submit-feedback.php")
        csrf = self.extract_csrf(fb_html)
        dept_id = self.extract_select_first_id(fb_html, "department_id") or "1"
        cat_id = self.extract_select_first_id(fb_html, "category_id") or "1"
        st, url, _, text, dt, err = self.request(
            opener,
            "/student/submit-feedback.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "department_id": dept_id,
                "category_id": cat_id,
                "rating": "5",
                "title": f"E2E Great Facilities [{tag}]",
                "comment": "The new lab equipment is excellent and great for student projects.",
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("dashboard.php" in url) and ("+10 civic engagement points" in text)
        self.record(f"Student[{tag}]", "Submit normal feedback (+10 pts)", ok, dt, crash or "Feedback submitted")

        # TC-STU-2: Submit anonymous feedback
        st, _, _, fb_html, dt, err = self.request(opener, "/student/submit-feedback.php")
        csrf = self.extract_csrf(fb_html)
        st, url, _, text, dt, err = self.request(
            opener,
            "/student/submit-feedback.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "department_id": dept_id,
                "category_id": cat_id,
                "rating": "2",
                "title": f"E2E Anonymous Concern [{tag}]",
                "comment": "The restroom ventilation is bad and broken since Monday.",
                "is_anonymous": "1",
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("dashboard.php" in url) and ("anonymous feedback" in text.lower())
        self.record(f"Student[{tag}]", "Submit anonymous feedback", ok, dt, crash or "Anonymous feedback submitted")

        # TC-STU-3: Lodge complaint with attachment
        st, _, _, cmp_html, dt, err = self.request(opener, "/student/new-complaint.php")
        csrf = self.extract_csrf(cmp_html)
        c_dept = self.extract_select_first_id(cmp_html, "department_id") or "1"
        c_cat = self.extract_select_first_id(cmp_html, "category_id") or "1"
        st, url, _, text, dt, err = self.request(
            opener,
            "/student/new-complaint.php",
            method="POST",
            data={
                "csrf_token": csrf,
                "department_id": c_dept,
                "category_id": c_cat,
                "title": f"E2E Wi-Fi Drop Issue [{tag}]",
                "priority": "high",
                "description": "Automated E2E test complaint with text evidence attachment.",
            },
            files={
                "attachment": ("evidence.txt", b"Sample E2E attachment content for FeedPulse AI.", "text/plain")
            },
        )
        crash = self.check_crash(text, st)
        ok = (not err) and (not crash) and ("complaint-details.php" in url) and ("Complaint registered successfully" in text)
        self.record(f"Student[{tag}]", "Log complaint + file attachment", ok, dt, crash or f"URL={url}")

        # Extract created complaint ID
        m_cid = re.search(r'id=(\d+)', url) or re.search(r'complaint-details\.php\?id=(\d+)', text)
        complaint_id = m_cid.group(1) if m_cid else None

        # TC-STU-4: View Complaint Details & Attachment blob
        if complaint_id:
            st, _, _, det_html, dt, err = self.request(opener, f"/student/complaint-details.php?id={complaint_id}")
            crash = self.check_crash(det_html, st)
            has_blob = "data:text/plain;base64," in det_html
            ok = (not err) and (not crash) and st == 200 and has_blob
            self.record(f"Student[{tag}]", "Complaint details & base64 attachment", ok, dt, crash or f"ID={complaint_id}, blob={has_blob}")

        # TC-STU-5: My Feedback, APIs, Profile, Notifications
        for p, lbl in [
            ("/student/my-feedback.php", "My Feedback page"),
            ("/api/notifications.php?action=count", "Notifications API"),
            ("/profile.php", "Profile page"),
            ("/notifications.php", "Notifications inbox"),
        ]:
            st, _, _, txt, dt, err = self.request(opener, p)
            crash = self.check_crash(txt, st)
            ok = (not err) and (not crash) and st == 200
            self.record(f"Student[{tag}]", lbl, ok, dt, crash or f"HTTP {st}")

        # TC-STU-6: AI Sentiment API
        st, _, _, txt, dt, err = self.request(
            opener,
            "/api/ai-sentiment.php",
            method="POST",
            data={"text": "The library internet is terrible and broken all day!"},
        )
        crash = self.check_crash(txt, st)
        try:
            j = json.loads(txt)
            ok = (not err) and (not crash) and st == 200 and "sentiment" in j
        except Exception:
            ok = False
        self.record(f"Student[{tag}]", "AI Sentiment API", ok, dt, crash or txt[:80])

        # TC-STU-7: Logout
        st, url, _, txt, dt, err = self.request(opener, "/logout.php")
        crash = self.check_crash(txt, st)
        ok = (not err) and (not crash) and ("login.php" in url or st == 200)
        self.record(f"Student[{tag}]", "Logout", ok, dt, crash or url)
        return complaint_id

    # ── Suite 5: Staff Workflow ───────────────────────────────
    def run_staff_suite(self):
        opener = self.new_opener()
        ok, url, dt, text = self.login_user(opener, "staff.cs@feedpulse.edu", "password")
        self.record("Staff", "Login & Staff Desk", ok, dt, url)
        if not ok:
            return

        st, _, _, comp_html, dt, err = self.request(opener, "/staff/complaints.php")
        crash = self.check_crash(comp_html, st)
        self.record("Staff", "Department Complaints Queue", (not err) and (not crash) and st == 200, dt, crash or f"HTTP {st}")

        m = re.search(r'complaint-details\.php\?id=(\d+)', comp_html)
        if m:
            cid = m.group(1)
            st, _, _, det_html, dt, err = self.request(opener, f"/staff/complaint-details.php?id={cid}")
            crash = self.check_crash(det_html, st)
            self.record("Staff", f"View Ticket #{cid} Details", (not err) and (not crash) and st == 200, dt, crash or f"HTTP {st}")

    # ── Suite 6: Admin 2FA + Full Workflow ────────────────────
    def run_admin_suite(self):
        opener = self.new_opener()

        # TC-ADM-1: Invalid 2FA code blocked
        st, _, _, html, dt, _ = self.request(opener, "/login.php")
        csrf = self.extract_csrf(html)
        st, url, _, text, dt, _ = self.request(
            opener, "/login.php", method="POST",
            data={"csrf_token": csrf, "email": "admin@feedpulse.edu", "password": "password"}
        )
        if "verify-otp.php" in url:
            csrf2 = self.extract_csrf(text)
            st, url2, _, text2, dt2, err = self.request(
                opener, "/verify-otp.php", method="POST",
                data={"csrf_token": csrf2, "otp": "000000"}
            )
            self.record("Admin", "Invalid 2FA OTP rejected", "Invalid or expired" in text2, dt2, "Rejected 000000")

        # TC-ADM-2: Master 2FA login
        ok, url, dt, text = self.login_user(opener, "admin@feedpulse.edu", "password", otp="NKDEVIL@2007")
        self.record("Admin", "2FA Master Code Login", ok, dt, url)
        if not ok:
            return

        admin_pages = [
            ("/admin/dashboard.php", "Command Center Dashboard"),
            ("/admin/complaints.php", "All Complaints"),
            ("/admin/feedback-moderation.php", "Feedback Moderation"),
            ("/admin/analytics.php", "AI Analytics"),
            ("/admin/users.php", "Users Directory"),
            ("/api/analytics.php?type=sla_compliance", "Analytics API (SLA)"),
            ("/api/analytics.php?type=sentiment_distribution", "Analytics API (Sentiment)"),
            ("/admin/export.php?type=complaints", "CSV Export (Complaints)"),
            ("/admin/export.php?type=feedback", "CSV Export (Feedback)"),
        ]
        for p, lbl in admin_pages:
            st, _, hdrs, txt, dt, err = self.request(opener, p)
            crash = self.check_crash(txt, st)
            ok_p = (not err) and (not crash) and st == 200
            self.record("Admin", lbl, ok_p, dt, crash or f"HTTP {st} ({len(txt)} bytes)")

    # ── Suite 7: Multi-User Concurrent Stress Test ────────────
    def run_concurrency_suite(self):
        def worker(idx):
            op = self.new_opener()
            # Register unique user
            st, _, _, html, dt1, err = self.request(op, "/register.php")
            if err or st != 200:
                return f"Worker-{idx}: GET register failed ({err or st})"
            csrf = self.extract_csrf(html)
            dept_id = self.extract_select_first_id(html, "department_id") or "1"
            email = f"conc_{idx}_{uuid.uuid4().hex[:6]}@campus.edu"
            st, url, _, text, dt2, err = self.request(
                op, "/register.php", method="POST",
                data={
                    "csrf_token": csrf, "name": f"Concurrent User {idx}", "email": email,
                    "department_id": dept_id, "roll_number": f"24-CONC-{idx}", "phone": "5550101",
                    "password": "Password123", "password_confirm": "Password123",
                },
            )
            if err or self.check_crash(text, st) or "login.php" not in url:
                return f"Worker-{idx}: Register failed ({err or st})"
            ok, l_url, dt3, l_txt = self.login_user(op, email, "Password123")
            if not ok:
                m_err = re.search(r'fp-alert--danger[^>]*>.*?<div>(.*?)</div>', l_txt, re.S)
                err_msg = m_err.group(1).strip() if m_err else l_url
                return f"Worker-{idx}: Login failed ({err_msg})"
            return f"Worker-{idx}: OK ({dt1+dt2+dt3:.2f}s)"

        t0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            outs = list(pool.map(worker, [1, 2, 3]))
        total_dt = time.perf_counter() - t0
        all_ok = all("OK" in o for o in outs)
        self.record("Concurrency", "3 simultaneous users (Register + Login)", all_ok, total_dt, " | ".join(outs))

    def run_all(self):
        print(f"=== Starting FeedPulse AI Production E2E Suite against {self.base_url} ===")
        self.run_public_suite()
        reg_email, reg_pass = self.run_register_suite()
        self.run_student_suite(reg_email, reg_pass, tag="NewUser")
        self.run_staff_suite()
        self.run_admin_suite()
        self.run_concurrency_suite()

        passed = sum(1 for r in self.results if r["passed"])
        failed = sum(1 for r in self.results if not r["passed"])
        slow = sum(1 for r in self.results if r["slow"])
        print(f"\n=== SUMMARY: {passed}/{len(self.results)} PASSED, {failed} FAILED, {slow} SLOW (>{SLOW_WARN_SEC}s) ===")
        return 0 if failed == 0 else 1


if __name__ == "__main__":
    runner = TestRunner()
    raise SystemExit(runner.run_all())
