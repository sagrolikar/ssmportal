"""HELLO SSM conversation page + Admin Analytics/Feedback log viewer."""

import csv
import io
import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone

from flask import Blueprint, Response, jsonify, render_template, request, session
from sqlalchemy import text

_IST = timezone(timedelta(hours=5, minutes=30))
_GEO_CACHE = {}
_ADMIN_LOGIN_ATTEMPTS = {}

_UNANSWERED_PHRASES = (
    "सापडला नाही", "सापडले नाही", "सापडली नाही", "माहिती नाही",
    "उपलब्ध नाही", "मिळाला नाही", "मिळाले नाही", "मिळाली नाही",
    "समजला नाही", "समजले नाही", "माफ करा", "पुन्हा प्रयत्न",
    "नोंद नाही", "डेटा नाही", "माहिती उपलब्ध नाही",
    "नहीं मिला", "नहीं मिली", "नहीं मिले", "उपलब्ध नहीं",
    "जानकारी नहीं", "समझ नहीं", "क्षमा करें", "दोबारा प्रयास",
    "not found", "couldn't find", "could not find", "no data",
    "no record", "not available", "sorry", "try again", "failed",
    "didn't understand", "did not understand",
)


def _extract_client_ip():
    xff = (request.headers.get("X-Forwarded-For") or "").strip()
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first[:64]
    xri = (request.headers.get("X-Real-IP") or "").strip()
    if xri:
        return xri[:64]
    return (request.remote_addr or "unknown")[:64]


def _is_private_ip(ip):
    if not ip or ip in ("unknown", "localhost", "::1"):
        return True
    if ip.startswith(("127.", "10.", "192.168.", "169.254.", "fc", "fd", "fe80:")):
        return True
    if ip.startswith("172."):
        parts = ip.split(".")
        if len(parts) >= 2 and parts[1].isdigit() and 16 <= int(parts[1]) <= 31:
            return True
    return False


def _resolve_ip_location(ip):
    # Check proxy-supplied geo headers first (zero network latency)
    city = (
        request.headers.get("CF-IPCity")
        or request.headers.get("X-Vercel-IP-City")
        or request.headers.get("X-AppEngine-City")
        or ""
    ).strip()
    region = (
        request.headers.get("CF-Region")
        or request.headers.get("X-Vercel-IP-Country-Region")
        or ""
    ).strip()
    country = (
        request.headers.get("CF-IPCountry")
        or request.headers.get("X-Vercel-IP-Country")
        or ""
    ).strip()
    header_parts = [p for p in (city, region, country) if p and p.upper() != "XX"]
    if header_parts:
        return ", ".join(header_parts)[:200]

    if _is_private_ip(ip):
        return "Local / Internal"

    if ip in _GEO_CACHE:
        return _GEO_CACHE[ip]

    loc = ""
    try:
        url = f"http://ip-api.com/json/{ip}?fields=status,city,regionName,country"
        req = urllib.request.Request(url, headers={"User-Agent": "SSM-Portal/1.0"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            if data.get("status") == "success":
                parts = [data.get("city"), data.get("regionName"), data.get("country")]
                loc = ", ".join(p for p in parts if p)[:200]
    except Exception:
        loc = ""

    if len(_GEO_CACHE) > 2000:
        _GEO_CACHE.clear()
    _GEO_CACHE[ip] = loc
    return loc


def _classify_answered(answer_text, status_hint, answered_hint):
    if isinstance(answered_hint, bool):
        return answered_hint
    st = (status_hint or "").strip().lower()
    if st in ("not_found", "no_data_year", "error", "unanswered", "fallback"):
        return False
    low = (answer_text or "").lower()
    if any(p in low for p in _UNANSWERED_PHRASES):
        return False
    return bool((answer_text or "").strip())


def _get_db(app):
    ext = app.extensions.get("sqlalchemy")
    if ext is not None:
        return ext
    import organization_app as oa
    return oa.db


def _admin_login_rate_limited(ip_address):
    now = time.monotonic()
    recent = [
        attempt for attempt in _ADMIN_LOGIN_ATTEMPTS.get(ip_address, [])
        if now - attempt < 900
    ]
    if len(recent) >= 5:
        _ADMIN_LOGIN_ATTEMPTS[ip_address] = recent
        return True
    recent.append(now)
    _ADMIN_LOGIN_ATTEMPTS[ip_address] = recent
    if len(_ADMIN_LOGIN_ATTEMPTS) > 5000:
        _ADMIN_LOGIN_ATTEMPTS.clear()
    return False


def _csv_safe(value):
    value = str(value or "")
    if value.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def _ensure_logs_table(db):
    try:
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS hello_ssm_chat_logs (
                id SERIAL PRIMARY KEY,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                answered BOOLEAN DEFAULT TRUE,
                status VARCHAR(40) DEFAULT 'answered',
                language VARCHAR(10) DEFAULT 'mr',
                ip_address VARCHAR(64) DEFAULT '',
                location VARCHAR(200) DEFAULT '',
                user_agent VARCHAR(300) DEFAULT ''
            )
        """))
        db.session.commit()
    except Exception:
        db.session.rollback()
        db.session.execute(text("""
            CREATE TABLE IF NOT EXISTS hello_ssm_chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                answered BOOLEAN DEFAULT 1,
                status VARCHAR(40) DEFAULT 'answered',
                language VARCHAR(10) DEFAULT 'mr',
                ip_address VARCHAR(64) DEFAULT '',
                location VARCHAR(200) DEFAULT '',
                user_agent VARCHAR(300) DEFAULT ''
            )
        """))
        db.session.commit()


def _format_ist(dt_val):
    if not dt_val:
        return "", ""
    if isinstance(dt_val, str):
        try:
            dt_val = datetime.fromisoformat(dt_val.replace("Z", "+00:00"))
        except Exception:
            return dt_val, dt_val[:10]
    if dt_val.tzinfo is None:
        dt_val = dt_val.replace(tzinfo=timezone.utc)
    ist_dt = dt_val.astimezone(_IST)
    return ist_dt.strftime("%d-%m-%Y %I:%M %p"), ist_dt.strftime("%Y-%m-%d")


def register_hello_ssm_demo_routes(app):
    """Register the HELLO SSM page, chat logger, and SANTHA Admin analytics viewer."""
    bp = Blueprint("hello_ssm_demo", __name__)

    @bp.get("/hello")
    def hello_ssm_demo():
        return render_template("hello-ssm/live.html")

    @bp.post("/api/hello-ssm/log")
    def log_hello_ssm_interaction():
        try:
            db = _get_db(app)
            _ensure_logs_table(db)
            payload = request.get_json(silent=True) or {}
            question = str(payload.get("question") or "").strip()[:1000]
            answer = str(payload.get("answer") or "").strip()[:3000]
            if not question:
                return jsonify({"success": False, "error": "empty_question"}), 400
            language = str(payload.get("language") or "mr").strip().lower()[:10]
            status = str(payload.get("status") or "").strip().lower()[:40]
            answered = _classify_answered(answer, status, payload.get("answered"))
            if not status:
                status = "answered" if answered else "not_found"
            ip_address = _extract_client_ip()
            location = _resolve_ip_location(ip_address)
            user_agent = (request.headers.get("User-Agent") or "")[:300]

            db.session.execute(
                text("""
                    INSERT INTO hello_ssm_chat_logs
                        (question, answer, answered, status, language, ip_address, location, user_agent)
                    VALUES
                        (:q, :a, :ans, :st, :lang, :ip, :loc, :ua)
                """),
                {
                    "q": question,
                    "a": answer,
                    "ans": bool(answered),
                    "st": status,
                    "lang": language,
                    "ip": ip_address,
                    "loc": location,
                    "ua": user_agent,
                },
            )
            db.session.commit()
            return jsonify({"success": True})
        except Exception as e:
            try:
                _get_db(app).session.rollback()
            except Exception:
                pass
            print(f"⚠️ Hello SSM log error: {e}")
            return jsonify({"success": False, "error": str(e)}), 500

    @bp.post("/api/hello-ssm/suggestions")
    def save_hello_ssm_suggestion():
        """Save an improvement suggestion with explicit consent to store contact details."""
        try:
            db = _get_db(app)
            payload = request.get_json(silent=True) or {}
            suggestion = str(payload.get("suggestion") or "").strip()
            name = str(payload.get("name") or "").strip()
            mobile = str(payload.get("mobile") or "").strip()
            postal_address = str(payload.get("address") or "").strip()
            consent = payload.get("consent") is True
            language = str(payload.get("language") or "mr").strip().lower()[:10]

            if not consent:
                return jsonify({"success": False, "error": "consent_required"}), 400
            if not suggestion or len(suggestion) > 3000:
                return jsonify({"success": False, "error": "suggestion_invalid"}), 400
            if not name or len(name) > 160:
                return jsonify({"success": False, "error": "name_invalid"}), 400
            if not mobile or len(mobile) > 32:
                return jsonify({"success": False, "error": "mobile_invalid"}), 400
            digits = "".join(ch for ch in mobile if ch.isdigit())
            normalized_mobile = re.sub(r"[\s().-]", "", mobile)
            if (
                len(digits) < 10
                or len(digits) > 13
                or not re.fullmatch(r"\+?[0-9]{10,13}", normalized_mobile)
            ):
                return jsonify({"success": False, "error": "mobile_invalid"}), 400
            if not postal_address or len(postal_address) > 1000:
                return jsonify({"success": False, "error": "address_invalid"}), 400

            db.session.execute(
                text("""
                    INSERT INTO hello_ssm_suggestions
                        (suggestion, name, mobile, postal_address, consent, language)
                    VALUES
                        (:suggestion, :name, :mobile, :address, :consent, :language)
                """),
                {
                    "suggestion": suggestion,
                    "name": name,
                    "mobile": mobile,
                    "address": postal_address,
                    "consent": True,
                    "language": language,
                },
            )
            db.session.commit()
            return jsonify({"success": True})
        except Exception as e:
            try:
                _get_db(app).session.rollback()
            except Exception:
                pass
            print(f"⚠️ Hello SSM suggestion save error: {e}")
            return jsonify({"success": False, "error": "save_failed"}), 500

    @bp.post("/api/hello-ssm/admin-login")
    def hello_ssm_admin_login():
        """Establish server-side admin session for viewing personal feedback details."""
        payload = request.get_json(silent=True) or {}
        username = str(payload.get("username") or "").strip()[:80]
        password = str(payload.get("password") or "")
        if not username or not password or len(password) > 256:
            return jsonify({"success": False, "error": "invalid_credentials"}), 401
        client_ip = _extract_client_ip()
        if _admin_login_rate_limited(client_ip):
            return jsonify({"success": False, "error": "too_many_attempts"}), 429
        try:
            import organization_app as oa
            admin_user = oa.OrganizationUser.query.filter_by(
                username=username, is_active=True
            ).first()
            allowed = bool(
                admin_user
                and admin_user.check_password(password)
                and (
                    str(admin_user.role or "").lower() == "admin"
                    or (
                        str(admin_user.department or "").upper() == "SANTHA"
                        and str(admin_user.role or "").lower() == "coordinator"
                    )
                )
            )
            if not allowed:
                return jsonify({"success": False, "error": "invalid_credentials"}), 401
            _ADMIN_LOGIN_ATTEMPTS.pop(client_ip, None)
            session["hello_ssm_admin_authenticated"] = True
            session["hello_ssm_admin_username"] = username
            return jsonify({"success": True})
        except Exception as e:
            print(f"⚠️ HELLO SSM admin login error: {e}")
            return jsonify({"success": False, "error": "login_unavailable"}), 500

    @bp.post("/api/hello-ssm/admin-logout")
    def hello_ssm_admin_logout():
        session.pop("hello_ssm_admin_authenticated", None)
        session.pop("hello_ssm_admin_username", None)
        return jsonify({"success": True})

    @bp.get("/api/admin/hello-ssm-suggestions")
    def api_admin_hello_ssm_suggestions():
        if not session.get("hello_ssm_admin_authenticated"):
            return jsonify({"success": False, "error": "unauthorized"}), 401
        try:
            db = _get_db(app)
            rows = db.session.execute(text("""
                SELECT id, created_at, suggestion, name, mobile, postal_address, language
                FROM hello_ssm_suggestions
                ORDER BY id DESC
                LIMIT 1000
            """)).fetchall()
            items = []
            for row in rows:
                dt_display, dt_iso = _format_ist(row[1])
                items.append({
                    "id": row[0],
                    "datetime_ist": dt_display,
                    "date_iso": dt_iso,
                    "suggestion": row[2] or "",
                    "name": row[3] or "",
                    "mobile": row[4] or "",
                    "address": row[5] or "",
                    "language": row[6] or "mr",
                })
            return jsonify({"success": True, "suggestions": items, "count": len(items)})
        except Exception as e:
            print(f"⚠️ HELLO SSM suggestions read error: {e}")
            return jsonify({"success": False, "error": "load_failed"}), 500

    @bp.get("/api/admin/hello-ssm-suggestions/export")
    def api_admin_hello_ssm_suggestions_export():
        if not session.get("hello_ssm_admin_authenticated"):
            return jsonify({"success": False, "error": "unauthorized"}), 401
        try:
            db = _get_db(app)
            rows = db.session.execute(text("""
                SELECT created_at, suggestion, name, mobile, postal_address, language
                FROM hello_ssm_suggestions
                ORDER BY id DESC
                LIMIT 5000
            """)).fetchall()
            out = io.StringIO()
            out.write("\ufeff")
            writer = csv.writer(out)
            writer.writerow([
                "दिनांक व वेळ (IST)", "सुधारणा सूचना", "नाव",
                "मोबाईल", "पत्ता", "भाषा",
            ])
            for row in rows:
                dt_display, _ = _format_ist(row[0])
                writer.writerow([
                    dt_display, _csv_safe(row[1]), _csv_safe(row[2]),
                    _csv_safe(row[3]), _csv_safe(row[4]), _csv_safe(row[5] or "mr"),
                ])
            filename = f"hello_ssm_suggestions_{datetime.now(_IST).strftime('%Y%m%d_%H%M')}.csv"
            return Response(
                out.getvalue(),
                mimetype="text/csv; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            )
        except Exception as e:
            print(f"⚠️ HELLO SSM suggestions export error: {e}")
            return jsonify({"success": False, "error": "export_failed"}), 500

    @bp.get("/admin/hello-ssm-logs")
    def admin_hello_ssm_logs_page():
        if not session.get("hello_ssm_admin_authenticated"):
            return Response("HELLO SSM Admin login आवश्यक आहे.", status=401)
        return render_template("hello-ssm/admin_logs.html")

    def _fetch_filtered_logs(db, filter_mode="all", search_q="", date_from="", date_to="", limit=500):
        _ensure_logs_table(db)
        rows = db.session.execute(
            text("""
                SELECT id, created_at, question, answer, answered, status, language,
                       ip_address, location, user_agent
                FROM hello_ssm_chat_logs
                ORDER BY id DESC
                LIMIT :lim
            """),
            {"lim": max(1, min(int(limit or 500), 2000))},
        ).fetchall()

        today_ist = datetime.now(_IST).strftime("%Y-%m-%d")
        all_items = []
        total_cnt = 0
        answered_cnt = 0
        unanswered_cnt = 0
        today_cnt = 0
        unanswered_freq = {}

        for r in rows:
            dt_display, dt_iso = _format_ist(r[1])
            ans_flag = bool(r[4])
            total_cnt += 1
            if ans_flag:
                answered_cnt += 1
            else:
                unanswered_cnt += 1
                q_norm = (r[2] or "").strip()
                if q_norm:
                    unanswered_freq[q_norm] = unanswered_freq.get(q_norm, 0) + 1
            if dt_iso == today_ist:
                today_cnt += 1

            item = {
                "id": r[0],
                "datetime_ist": dt_display,
                "date_iso": dt_iso,
                "question": r[2] or "",
                "answer": r[3] or "",
                "answered": ans_flag,
                "status": r[5] or ("answered" if ans_flag else "not_found"),
                "language": r[6] or "mr",
                "ip_address": r[7] or "",
                "location": r[8] or "",
                "user_agent": r[9] or "",
            }
            all_items.append(item)

        filtered = []
        q_low = (search_q or "").strip().lower()
        for item in all_items:
            if filter_mode == "unanswered" and item["answered"]:
                continue
            if filter_mode == "answered" and not item["answered"]:
                continue
            if date_from and item["date_iso"] and item["date_iso"] < date_from:
                continue
            if date_to and item["date_iso"] and item["date_iso"] > date_to:
                continue
            if q_low:
                hay = " ".join([
                    item["question"], item["answer"],
                    item["ip_address"], item["location"],
                ]).lower()
                if q_low not in hay:
                    continue
            filtered.append(item)

        top_unanswered = [
            {"question": q, "count": c}
            for q, c in sorted(unanswered_freq.items(), key=lambda x: (-x[1], x[0]))[:10]
        ]

        stats = {
            "total": total_cnt,
            "answered": answered_cnt,
            "unanswered": unanswered_cnt,
            "today": today_cnt,
        }
        return stats, top_unanswered, filtered

    @bp.get("/api/admin/hello-ssm-logs")
    def api_admin_hello_ssm_logs():
        if not session.get("hello_ssm_admin_authenticated"):
            return jsonify({"success": False, "error": "unauthorized"}), 401
        try:
            db = _get_db(app)
            filter_mode = (request.args.get("filter") or "all").strip().lower()
            search_q = (request.args.get("q") or "").strip()
            date_from = (request.args.get("date_from") or "").strip()
            date_to = (request.args.get("date_to") or "").strip()
            stats, top_unanswered, logs = _fetch_filtered_logs(
                db, filter_mode=filter_mode, search_q=search_q,
                date_from=date_from, date_to=date_to, limit=500,
            )
            return jsonify({
                "success": True,
                "stats": stats,
                "top_unanswered": top_unanswered,
                "logs": logs,
            })
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @bp.get("/api/admin/hello-ssm-logs/export")
    def api_admin_hello_ssm_logs_export():
        if not session.get("hello_ssm_admin_authenticated"):
            return jsonify({"success": False, "error": "unauthorized"}), 401
        try:
            db = _get_db(app)
            filter_mode = (request.args.get("filter") or "all").strip().lower()
            search_q = (request.args.get("q") or "").strip()
            date_from = (request.args.get("date_from") or "").strip()
            date_to = (request.args.get("date_to") or "").strip()
            _stats, _top, logs = _fetch_filtered_logs(
                db, filter_mode=filter_mode, search_q=search_q,
                date_from=date_from, date_to=date_to, limit=2000,
            )
            out = io.StringIO()
            out.write("\ufeff")  # UTF-8 BOM for Marathi in Excel
            writer = csv.writer(out)
            writer.writerow([
                "अ.क्र.", "दिनांक व वेळ (IST)", "विचारलेला प्रश्न",
                "चॅटबॉटचे उत्तर", "स्थिती", "भाषा", "IP Address", "ठिकाण (Location)",
            ])
            for idx, row in enumerate(logs, 1):
                writer.writerow([
                    idx,
                    row["datetime_ist"],
                    row["question"],
                    row["answer"],
                    "उत्तर मिळाले" if row["answered"] else "उत्तर सापडले नाही",
                    row["language"],
                    row["ip_address"],
                    row["location"] or "-",
                ])
            filename = f"hello_ssm_logs_{datetime.now(_IST).strftime('%Y%m%d_%H%M')}.csv"
            return Response(
                out.getvalue(),
                mimetype="text/csv; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="{filename}"'},
            )
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    app.register_blueprint(bp)
