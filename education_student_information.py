"""Password-gated, read-only student lookup for education administrators."""

import hmac
import json
import os
import re
import threading
import time
import unicodedata
from collections import defaultdict
from contextlib import contextmanager

from flask import Blueprint, jsonify, request, session
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from education_teacher_schedule import (
    latest_schedule_upload,
    teacher_assignments_for_class,
)


LOGIN_LIMIT = 5
LOGIN_WINDOW_SECONDS = 15 * 60
AUTH_TTL_SECONDS = 15 * 60
HELLO_CHAT_LIMIT = 30
HELLO_CHAT_WINDOW_SECONDS = 60
_login_failures = defaultdict(list)
_login_lock = threading.Lock()
_hello_chat_requests = defaultdict(list)
_hello_chat_lock = threading.Lock()
_hello_live_engine = None
_hello_live_engine_url = None
_hello_live_engine_lock = threading.Lock()


class _ReadOnlyModelProxy:
    """Bind a SQLAlchemy model's .query to an explicit read-only Session."""

    def __init__(self, model, db_session):
        self._model = model
        self._session = db_session

    @property
    def query(self):
        return self._session.query(self._model)

    def __getattr__(self, name):
        return getattr(self._model, name)


def _normalize_pg_url(url):
    cleaned = str(url or "").strip()
    if cleaned.startswith("postgres://"):
        cleaned = cleaned.replace("postgres://", "postgresql://", 1)
    return cleaned


def _hello_live_readonly_url():
    """Return the read-only live DB URL for HELLO Preview when configured."""
    if os.environ.get("REPLIT_DEPLOYMENT"):
        return None
    live_url = _normalize_pg_url(os.environ.get("NEON_DATABASE_URL"))
    if not live_url:
        return None
    app_url = _normalize_pg_url(os.environ.get("DATABASE_URL"))
    if app_url and live_url == app_url:
        return None
    return live_url


def _get_hello_live_engine():
    global _hello_live_engine, _hello_live_engine_url
    live_url = _hello_live_readonly_url()
    if not live_url:
        return None
    with _hello_live_engine_lock:
        if _hello_live_engine is not None and _hello_live_engine_url == live_url:
            return _hello_live_engine
        if _hello_live_engine is not None:
            try:
                _hello_live_engine.dispose()
            except Exception:
                pass
        connect_args = {}
        if live_url.startswith("postgresql"):
            connect_args["options"] = "-c default_transaction_read_only=on"
        _hello_live_engine = create_engine(
            live_url,
            connect_args=connect_args,
            pool_pre_ping=True,
            pool_recycle=300,
            pool_timeout=15,
            pool_size=2,
            max_overflow=2,
        )
        _hello_live_engine_url = live_url
        return _hello_live_engine


@contextmanager
def _hello_read_models(models):
    """Scope HELLO reads to the read-only live DB in Preview; never writes."""
    student_model = models.get("StudentData")
    if student_model is None or not hasattr(student_model, "__table__"):
        yield models
        return
    engine = _get_hello_live_engine()
    if engine is None:
        yield models
        return
    with Session(engine, autoflush=False, expire_on_commit=False) as ro_session:
        yield {
            key: (_ReadOnlyModelProxy(model, ro_session) if model is not None else None)
            for key, model in models.items()
        }

SEARCH_FIELDS = (
    "_english_display_name", "_marathi_display_name", "_report_name",
    "english_name", "marathi_name", "name", "student_name", "display_name",
    "first_name", "first_name_english", "first_name_marathi",
    "middle_name", "middle_name_english", "middle_name_marathi",
    "surname", "surname_english", "surname_marathi", "last_name", "father_name",
    "father_name_english", "father_name_marathi", "mother_name",
    "mother_name_english", "mother_name_marathi", "village", "city",
    "taluka", "district", "date_of_birth", "dob", "birth_date", "hostel",
    "hostel_name", "hostel_id", "mobile", "mobile_number", "phone",
    "aadhar", "aadhaar", "aadhar_number", "aadhaar_number", "aadhar_no",
    "aadhaar_no", "gr_no", "admission_number", "roll_no", "roll_number",
    "student_id",
)

PROFILE_FIELDS = (
    ("विद्यार्थ्याचे नाव (इंग्रजी)", ("_english_display_name", "english_name", "name", "student_name")),
    ("विद्यार्थ्याचे नाव (मराठी)", ("_marathi_display_name", "marathi_name")),
    ("विद्यार्थी ID / रोल नंबर", ("student_id", "gr_no", "admission_number", "roll_no", "roll_number")),
    ("रोल नंबर", ("roll_no", "roll_number")),
    ("वर्ग", ("class",)),
    ("प्रवेश क्रमांक", ("gr_no", "admission_number")),
    ("वडिलांचे नाव (इंग्रजी)", ("father_name_english", "father_name")),
    ("वडिलांचे नाव (मराठी)", ("father_name_marathi",)),
    ("आईचे नाव (इंग्रजी)", ("mother_name_english",)),
    ("आईचे नाव (मराठी)", ("mother_name_marathi", "mother_name")),
    ("जन्मतारीख", ("date_of_birth", "dob", "birth_date", "birthdate", "जन्मतारीख")),
    ("लिंग", ("gender", "sex", "लिंग")),
    ("मोबाइल नंबर", ("mobile", "mobile_number", "mobile_no", "phone", "contact_number", "student_mobile", "मोबाइल नंबर", "मोबाईल नंबर")),
    ("ईमेल", ("email_id", "email", "email_address", "ईमेल आयडी", "ईमेल")),
    ("आधार क्रमांक", ("aadhar", "aadhaar", "aadhar_number", "aadhaar_number", "aadhar_no", "aadhaar_no", "आधार नंबर", "आधार क्रमांक")),
    ("पत्ता", ("address", "home_address", "student_address", "पत्ता")),
    ("कायमचा पत्ता", ("permanent_address", "permanentAddress", "कायमचा पत्ता")),
    ("सध्याचा पत्ता", ("current_address", "residential_address", "currentAddress", "सध्याचा पत्ता")),
    ("गाव / शहर", ("village", "city")),
    ("शहर", ("city", "town")),
    ("तालुका", ("taluka",)),
    ("जिल्हा", ("district",)),
    ("पिन कोड", ("pin_code", "pincode", "postal_code", "पिन कोड")),
    ("वसतिगृह", ("hostel", "hostel_name", "hostel_id", "वसतिगृह", "वसतीगृह")),
    ("उंची", ("height", "height_cm", "student_height", "heightCm", "उंची", "उंची सेमी", "उंची (सेमी)")),
    ("वजन", ("weight", "weight_kg", "student_weight", "weightKg", "वजन", "वजन किलो")),
    ("वय", ("age", "student_age", "वय")),
    ("रक्तगट", ("blood_group", "bloodGroup", "bloodgroup", "रक्तगट", "रक्त गट", "ब्लड ग्रुप")),
    ("जन्मस्थान", ("birth_place", "birthplace", "place_of_birth", "birthPlace", "जन्मस्थान")),
    ("राष्ट्रीयत्व", ("nationality", "राष्ट्रीयत्व")),
    ("मातृभाषा", ("mother_tongue", "motherTongue", "मातृभाषा")),
    ("पालकाचे नाव", ("guardian_name", "parent_name", "guardianName", "पालकाचे नाव", "पालकाचे पूर्ण नाव")),
    ("पालकाचा मोबाइल", ("guardian_mobile", "guardian_phone", "parent_mobile", "parent_phone", "guardianMobile", "पालकाचा मोबाइल", "पालकाचा मोबाईल", "पालकांचा मोबाइल")),
    ("वडिलांचा व्यवसाय", ("father_occupation", "fatherOccupation", "वडिलांचा व्यवसाय", "वडिलांचा धंदा")),
    ("आईचा व्यवसाय", ("mother_occupation", "motherOccupation", "आईचा व्यवसाय", "आईचा धंदा")),
    ("दिव्यांगत्व / आरोग्यविषयक नोंद", ("disability", "medical_conditions", "health_notes", "health_condition", "दिव्यांगत्व", "आरोग्यविषयक नोंद")),
    ("जात", ("caste", "जात")),
    ("उपजात", ("sub_caste", "subcaste", "उपजात")),
    ("धर्म", ("religion", "धर्म")),
    ("प्रवर्ग", ("category", "caste_category", "प्रवर्ग", "श्रेणी")),
    ("प्रवेश दिनांक", ("admission_date", "date_of_admission", "प्रवेश दिनांक")),
    ("मागील शाळा", ("previous_school", "last_school", "मागील शाळा", "पूर्वीची शाळा")),
    # FeeDesk is authoritative when its synced value and an older alias both
    # exist; retain the old keys as a fallback for manually uploaded records.
    ("जमा फी", ("fee_paid", "deposit_fee")),
    ("बाकी फी", ("fee_remaining", "balance_fee")),
    ("शैक्षणिक वर्ष", ("academic_year",)),
    ("RTE", ("is_rte", "rte", "आरटीई")),
    ("बँकेचे नाव", ("bank_name",)),
    ("खाते क्रमांक", ("account_no", "account_number", "bank_account_no", "खाते क्रमांक", "खाते नंबर")),
    ("IFSC", ("ifsc", "ifsc_code", "ifscCode", "आयएफएससी")),
    ("टिप्पणी", ("remarks", "comment", "notes", "टिप्पणी")),
)


def _normalize(value):
    value = unicodedata.normalize("NFKC", str(value or "")).casefold()
    return " ".join(re.sub(r"[^\w\u0900-\u097f]+", " ", value).split())


def _normalize_field_key(value):
    """Treat camelCase, snake_case, and punctuation variants as the same key."""
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(value or ""))
    return _normalize(value)


def _one_edit_apart(left, right):
    """Small spelling suggestions only; never change the student's identity."""
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) == len(right):
        return sum(a != b for a, b in zip(left, right)) <= 1
    shorter, longer = sorted((left, right), key=len)
    for index, (a, b) in enumerate(zip(shorter, longer)):
        if a != b:
            return shorter[index:] == longer[index + 1:]
    return True


def student_query_match(student, query, search_text):
    """Order-independent words; conservative Latin, Marathi phonetic & cross-script matching."""
    terms = _normalize(query).split()
    if not terms:
        return None
    if all(term in search_text for term in terms):
        return "exact"
    if any(any(ch.isdigit() for ch in term) for term in terms):
        return None
    name_fields = [
        field for field in SEARCH_FIELDS
        if "name" in field and field not in ("hostel_name",)
    ]
    student_own_name_fields = (
        "_english_display_name", "_marathi_display_name", "_report_name",
        "english_name", "marathi_name", "name", "student_name",
        "display_name", "first_name", "first_name_english",
        "first_name_marathi", "middle_name", "middle_name_english",
        "middle_name_marathi", "surname", "surname_english",
        "surname_marathi", "last_name",
    )
    name_tokens = set(
        token
        for field in name_fields
        for token in _normalize(student.get(field)).split()
        if not any(ch.isdigit() for ch in token)
    )
    own_name_tokens = set(
        token
        for field in student_own_name_fields
        for token in _normalize(student.get(field)).split()
        if not any(ch.isdigit() for ch in token)
    )
    if not name_tokens:
        return None
    dev_phonetic_tokens = {
        _phonetic_token(token) for token in name_tokens if _has_devanagari(token)
    }
    if all(_has_devanagari(term) and _phonetic_token(term) in dev_phonetic_tokens for term in terms):
        return "exact"
    if len(terms) < 2 or not all(len(term) >= 3 for term in terms):
        return None

    own_has_dev = any(_has_devanagari(token) for token in own_name_tokens)
    own_has_latin = any(not _has_devanagari(token) for token in own_name_tokens)

    def _term_exact_or_cross(term):
        if term in name_tokens:
            return True
        t_is_dev = _has_devanagari(term)
        if t_is_dev and _phonetic_token(term) in dev_phonetic_tokens:
            return True
        if (t_is_dev and own_has_dev) or (not t_is_dev and own_has_latin):
            return False
        ct = _cross_script_key(term)
        if len(ct) >= 2:
            for token in own_name_tokens:
                if _has_devanagari(token) != t_is_dev and _cross_script_key(token) == ct:
                    return True
        return False

    def _term_matches(term):
        if _term_exact_or_cross(term):
            return True
        t_is_dev = _has_devanagari(term)
        pt = _phonetic_token(term) if t_is_dev else term
        ct = _cross_script_key(term)
        for token in name_tokens:
            n_is_dev = _has_devanagari(token)
            if t_is_dev == n_is_dev:
                pn = _phonetic_token(token) if n_is_dev else token
                if len(pt) >= 3 and len(pn) >= 3 and _one_edit_apart(pt, pn):
                    return True
            elif token in own_name_tokens and len(ct) >= 4:
                cn = _cross_script_key(token)
                if len(cn) >= 4 and _one_edit_apart(ct, cn):
                    return True
        return False

    # At least one complete name word must match cleanly (exact, Marathi phonetic, or cross-script).
    # Numeric identifiers, contact details, and addresses are never fuzzy-matched.
    if not any(_term_exact_or_cross(term) for term in terms):
        return None
    if all(_term_exact_or_cross(term) for term in terms):
        return "exact"
    if all(_term_matches(term) for term in terms):
        return "similar_name"
    return None


_DEVANAGARI_TRANSLATION = str.maketrans({
    "ी": "ि",
    "ू": "ु",
    "ळ": "ल",
    "ष": "श",
    "ँ": "ं",
    "़": "",
})

_MARATHI_NAME_SUFFIXES = (
    "बद्दल", "साठी", "कडून", "मध्ये", "च्या", "ची", "चा", "चे", "ला",
)


_DEV_VOWELS = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u",
    "ऋ": "ru", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "ऑ": "o", "ॲ": "a",
}
_DEV_MATRAS = {
    "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u",
    "ृ": "ru", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ॉ": "o", "ॅ": "a",
}
_DEV_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
}
_DEV_LABIALS = frozenset("पफबभम")


def _has_devanagari(text):
    return any("\u0900" <= ch <= "\u097f" for ch in str(text or ""))


def _devanagari_to_latin(word):
    """Transliterate Marathi/Hindi Devanagari into ASCII Latin for name matching."""
    out = []
    i = 0
    length = len(word)
    while i < length:
        ch = word[i]
        if ch == "ज" and i + 2 < length and word[i + 1] == "्" and word[i + 2] == "ञ":
            out.append("dny")
            i += 3
            if i < length and word[i] == "्":
                i += 1
            elif i < length and word[i] in _DEV_MATRAS:
                out.append(_DEV_MATRAS[word[i]])
                i += 1
            else:
                out.append("a")
            continue
        if ch == "क" and i + 2 < length and word[i + 1] == "्" and word[i + 2] == "ष":
            out.append("ksh")
            i += 3
            if i < length and word[i] == "्":
                i += 1
            elif i < length and word[i] in _DEV_MATRAS:
                out.append(_DEV_MATRAS[word[i]])
                i += 1
            else:
                out.append("a")
            continue
        if ch in _DEV_CONSONANTS:
            out.append(_DEV_CONSONANTS[ch])
            i += 1
            if i < length and word[i] == "़":
                i += 1
            if i < length and word[i] == "्":
                i += 1
            elif i < length and word[i] in _DEV_MATRAS:
                out.append(_DEV_MATRAS[word[i]])
                i += 1
            else:
                out.append("a")
            continue
        if ch in _DEV_VOWELS:
            out.append(_DEV_VOWELS[ch])
            i += 1
            continue
        if ch in ("ं", "ँ"):
            nxt = word[i + 1] if i + 1 < length else ""
            out.append("m" if nxt in _DEV_LABIALS else "n")
            i += 1
            continue
        if ch == "ः":
            out.append("h")
            i += 1
            continue
        if ch in ("्", "़"):
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _cross_script_key(token):
    """Phonetic Latin key used only when comparing Devanagari against Latin."""
    text = unicodedata.normalize("NFKC", str(token or "")).casefold().strip()
    if not text:
        return ""
    if _has_devanagari(text):
        text = _devanagari_to_latin(text)
    text = text.replace("w", "v").replace("q", "k").replace("z", "j").replace("x", "ksh")
    text = re.sub(r"ee|ii", "i", text)
    text = re.sub(r"oo|uu", "u", text)
    text = re.sub(r"au|ou", "o", text)
    text = re.sub(r"eo$", "ev", text)
    text = re.sub(r"ao$", "av", text)
    text = re.sub(r"(?<=.)a[iy]", "i", text)
    text = text.replace("ph", "f").replace("chh", "ch")
    text = text.replace("vh", "v").replace("nh", "n")
    text = re.sub(r"c(?=[eiy])", "s", text)
    text = re.sub(r"c(?!h)", "k", text)
    text = re.sub(r"dny|gny|jn|gy", "dny", text)
    text = re.sub(r"^h?r[iu]", "ri", text)
    text = re.sub(r"(?<=[kgtdpbmvs])r[iu]", "ri", text)
    text = re.sub(r"o[mn](?=[kg])", "on", text)
    text = re.sub(r"(.)\1+", r"\1", text)
    if len(text) > 1:
        text = text[0] + text[1:].replace("a", "")
    text = re.sub(r"(.)\1+", r"\1", text)
    return text


def _phonetic_token(token):
    return str(token or "").translate(_DEVANAGARI_TRANSLATION)


_HELLO_EN_DEPARTMENTS = {
    "SCSHS": "Shri Chhatrapati Shivaji High School and Junior College",
    "SCSSV": "Rajarshi Shri Chhatrapati Shahu Sainiki Vidyalaya",
    "JBS": "Shri Chhatrapati Shivaji Junior Basic School, Sagroli",
    "MES": "Millennium English School",
}

_HELLO_EN_SUBJECTS = {
    "मराठी": "Marathi",
    "इंग्रजी": "English",
    "गणित": "Mathematics",
    "गणित भाग 1": "Mathematics Part 1",
    "गणित भाग १": "Mathematics Part 1",
    "गणित भाग 2": "Mathematics Part 2",
    "गणित भाग २": "Mathematics Part 2",
    "गणित 1": "Mathematics Part 1",
    "गणित 2": "Mathematics Part 2",
    "विज्ञान": "Science",
    "विज्ञान भाग 1": "Science Part 1",
    "विज्ञान भाग १": "Science Part 1",
    "विज्ञान भाग 2": "Science Part 2",
    "विज्ञान भाग २": "Science Part 2",
    "विज्ञान 1": "Science Part 1",
    "विज्ञान 2": "Science Part 2",
    "इतिहास": "History",
    "भूगोल": "Geography",
    "हिंदी": "Hindi",
    "हिन्दी": "Hindi",
    "संस्कृत": "Sanskrit",
    "हिंदी/संस्कृत": "Hindi / Sanskrit",
    "हिंदी/ संस्कृत": "Hindi / Sanskrit",
    "सा. शास्त्र": "Social Science",
    "सामाजिक शास्त्र": "Social Science",
    "परिसर अभ्यास": "Environmental Studies",
    "परिसर अ.१": "Environmental Studies Part 1",
    "परिसर अ.1": "Environmental Studies Part 1",
    "परिसर अ.२": "Environmental Studies Part 2",
    "परिसर अ.2": "Environmental Studies Part 2",
    "कला": "Art",
    "चित्रकला": "Drawing",
    "कार्यानुभव": "Work Experience",
    "शारीरिक शिक्षण": "Physical Education",
    "शा. शिक्षण": "Physical Education",
    "संगणक": "Computer",
    "अर्थशास्त्र": "Economics",
    "राज्यशास्त्र": "Political Science",
    "समाजशास्त्र": "Sociology",
    "भौतिकशास्त्र": "Physics",
    "रसायनशास्त्र": "Chemistry",
    "जीवशास्त्र": "Biology",
    "वाणिज्य": "Commerce",
    "लेखाकर्म": "Accountancy",
}

_HELLO_EN_RESULTS = {
    "उत्तीर्ण": "Pass",
    "अनुत्तीर्ण": "Fail",
    "अनुपस्थित": "Absent",
    "गुण नोंद नाही": "Marks not entered",
}

_HELLO_EN_DIVISIONS = {
    "अ": "A", "ब": "B", "क": "C", "ड": "D", "इ": "E", "ई": "E", "फ": "F",
}

_HELLO_EN_DAYS = {
    "सोमवार": "Monday", "मंगळवार": "Tuesday", "बुधवार": "Wednesday",
    "गुरुवार": "Thursday", "शुक्रवार": "Friday", "शनिवार": "Saturday",
    "रविवार": "Sunday",
}

_HELLO_EN_WORD_MAP = {
    "श्री": "Shri",
    "श्रीमती": "Smt.",
    "सौ": "Sau.",
    "कु": "Ku.",
    "सर": "Sir",
    "मॅडम": "Madam",
    "वसतिगृह": "Hostel",
    "वसतीगृह": "Hostel",
    "मुलींचे": "Girls",
    "मुलांचे": "Boys",
    "क्रीडा": "Sports",
    "बेसिक": "Basic",
    "ॲडव्हान्स": "Advanced",
    "अॅडव्हान्स": "Advanced",
    "संगणक": "Computer",
    "योग": "Yoga",
    "संगीत": "Music",
    "नृत्य": "Dance",
    "चित्रकला": "Drawing",
    "संस्कृती": "Sanskruti",
    "शिवाजी": "Shivaji",
    "छत्रपती": "Chhatrapati",
    "छत्रपति": "Chhatrapati",
    "शाहू": "Shahu",
    "सैनिकी": "Sainiki",
    "विद्यालय": "Vidyalaya",
    "हायस्कूल": "High School",
}


def _devanagari_to_english_text(text):
    """Readable Indian-English transliteration for Devanagari names/labels."""
    raw = str(text or "").strip()
    if not raw or not _has_devanagari(raw):
        return raw
    translated = raw.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    parts = re.split(r"(\s+|[,/()\-–.]+)", translated)
    result = []
    for part in parts:
        if not part or not _has_devanagari(part):
            result.append(part)
            continue
        mapped = _HELLO_EN_WORD_MAP.get(part)
        if mapped:
            result.append(mapped)
            continue
        latin = _devanagari_to_latin(part)
        # Drop trailing inherent schwa on multi-letter Marathi words (e.g. "dipaka" -> "dipak")
        if len(latin) > 2 and latin.endswith("a") and not part.endswith("ा"):
            latin = latin[:-1]
        result.append(latin.capitalize())
    return " ".join("".join(result).split())


def _hello_en_subject(subject):
    raw = " ".join(str(subject or "").split())
    if not raw:
        return ""
    if raw in _HELLO_EN_SUBJECTS:
        return _HELLO_EN_SUBJECTS[raw]
    normalized_digits = raw.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    if normalized_digits in _HELLO_EN_SUBJECTS:
        return _HELLO_EN_SUBJECTS[normalized_digits]
    return _devanagari_to_english_text(raw)


def _hello_en_exam_title(title):
    raw = " ".join(str(title or "").split())
    if raw == "प्रथम सत्र":
        return "First Term"
    if raw == "द्वितीय सत्र":
        return "Second Term"
    match = re.fullmatch(r"घटक\s*चाचणी\s*([०-९\d]+)", raw)
    if match:
        num = match.group(1).translate(str.maketrans("०१२३४५६७८९", "0123456789"))
        return f"Unit Test {num}"
    return _devanagari_to_english_text(raw)


def _hello_en_division(division):
    raw = str(division or "").strip()
    return _HELLO_EN_DIVISIONS.get(raw, _devanagari_to_english_text(raw))


def _localize_hello_payload_en(data, dept_en_map):
    """Convert HELLO response display fields to English when language=='en'."""
    if not isinstance(data, dict):
        return data
    dept_en_map = dept_en_map or {}

    def en_dept(code, fallback=""):
        key = str(code or "").upper()
        if key in _HELLO_EN_DEPARTMENTS:
            return _HELLO_EN_DEPARTMENTS[key]
        if key in dept_en_map:
            return _devanagari_to_english_text(dept_en_map[key])
        return _devanagari_to_english_text(fallback or key)

    if data.get("status") == "conflict":
        data["message"] = (
            "There is a conflict in this class's records. "
            "Information cannot be shown until verified."
        )
    if isinstance(data.get("matches"), list):
        for item in data["matches"]:
            if not isinstance(item, dict):
                continue
            item["name"] = _devanagari_to_english_text(item.get("name"))
            item["spoken_name"] = item["name"]
            item["department_name"] = en_dept(
                item.get("department_code"), item.get("department_name")
            )
            item["division"] = _hello_en_division(item.get("division"))
    if isinstance(data.get("student"), dict):
        student = data["student"]
        student["name"] = _devanagari_to_english_text(student.get("name"))
        student["spoken_name"] = student["name"]
        student["department_name"] = en_dept(
            student.get("department_code"), student.get("department_name")
        )
        student["division"] = _hello_en_division(student.get("division"))
        student["head_teacher"] = _devanagari_to_english_text(student.get("head_teacher"))
        student["hostel_residence"] = _devanagari_to_english_text(
            student.get("hostel_residence")
        )
        student["skill_names"] = [
            _devanagari_to_english_text(skill)
            for skill in (student.get("skill_names") or [])
        ]
        for field in (student.get("fields") or []):
            if isinstance(field, dict) and field.get("value"):
                field["value"] = _devanagari_to_english_text(field["value"])
        for exam in (student.get("academic_progress") or []):
            if not isinstance(exam, dict):
                continue
            exam["title"] = _hello_en_exam_title(exam.get("title"))
            exam["result"] = _HELLO_EN_RESULTS.get(
                exam.get("result"), _devanagari_to_english_text(exam.get("result"))
            )
            for sub in (exam.get("subjects") or []):
                if isinstance(sub, dict):
                    sub["subject"] = _hello_en_subject(sub.get("subject"))
        for assignment in (student.get("teacher_assignments") or []):
            if isinstance(assignment, dict):
                assignment["teacher_name"] = _devanagari_to_english_text(
                    assignment.get("teacher_name")
                )
                assignment["subject"] = _hello_en_subject(assignment.get("subject"))
    if isinstance(data.get("assignments"), list):
        for row in data["assignments"]:
            if not isinstance(row, dict):
                continue
            row["teacher_name"] = _devanagari_to_english_text(row.get("teacher_name"))
            row["department_name"] = en_dept(
                row.get("department_code"), row.get("department_name")
            )
            row["subject"] = _hello_en_subject(row.get("subject"))
            row["division"] = _hello_en_division(row.get("division"))
            for sched in (row.get("weekly_schedule") or []):
                if isinstance(sched, dict):
                    sched["day"] = _HELLO_EN_DAYS.get(
                        sched.get("day"), _devanagari_to_english_text(sched.get("day"))
                    )
    if isinstance(data.get("schedule_status"), dict):
        st = data["schedule_status"]
        for key in ("current", "next"):
            if isinstance(st.get(key), dict):
                st[key]["subject"] = _hello_en_subject(st[key].get("subject"))
                st[key]["division"] = _hello_en_division(st[key].get("division"))
                if st[key].get("substituted_for"):
                    st[key]["substituted_for"] = _devanagari_to_english_text(
                        st[key]["substituted_for"]
                    )
        for key in ("today", "tomorrow"):
            for item in (st.get(key) or []):
                if isinstance(item, dict):
                    item["subject"] = _hello_en_subject(item.get("subject"))
                    item["division"] = _hello_en_division(item.get("division"))
                    if item.get("substituted_for"):
                        item["substituted_for"] = _devanagari_to_english_text(
                            item["substituted_for"]
                        )
        for key in ("leave_today", "leave_tomorrow"):
            leave = st.get(key)
            if isinstance(leave, dict) and isinstance(leave.get("substitutes"), list):
                leave["substitutes"] = [
                    _devanagari_to_english_text(name) for name in leave["substitutes"]
                ]
    if isinstance(data.get("teachers"), list):
        for item in data["teachers"]:
            if isinstance(item, dict):
                item["teacher_name"] = _devanagari_to_english_text(
                    item.get("teacher_name")
                )
                item["department_name"] = en_dept(
                    item.get("department_code"), item.get("department_name")
                )
    return data


def _expand_voice_tokens(text):
    """Extract normalized tokens plus Marathi postposition-stripped variants."""
    raw_tokens = _normalize(text).split()
    expanded = set()
    for token in raw_tokens:
        expanded.add(token)
        if any("\u0900" <= ch <= "\u097f" for ch in token):
            for suffix in _MARATHI_NAME_SUFFIXES:
                if token.endswith(suffix) and len(token) - len(suffix) >= 3:
                    expanded.add(token[:-len(suffix)])
                    break
    return expanded


_TIMING_RE = re.compile(
    r"P\s*(\d+)\s*-\s*(\d{1,2})[.:](\d{2})\s*(AM|PM)\s*To\s*"
    r"(\d{1,2})[.:](\d{2})\s*(AM|PM)",
    re.IGNORECASE,
)
_WEEKDAY_KEYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday")

_HELLO_DEPARTMENT_ALIASES = {
    "SCSHS": (
        "scshs", "shri chhatrapati shivaji high school",
        "chhatrapati shivaji high school", "ssm high school",
        "श्री छत्रपती शिवाजी हायस्कूल", "छत्रपती शिवाजी हायस्कूल",
    ),
    "SCSSV": (
        "scssv", "sainiki", "sainik school", "sainiki school",
        "sainik vidyalaya", "sainiki vidyalaya", "soldier school",
        "rajarshi shri chhatrapati shahu sainiki vidyalay",
        "rajarshi shri chhatrapati shahu sainiki vidyalaya",
        "rajarshi shree chhatrapati shahu sainiki vidyalay",
        "shri chhatrapati shahu sainiki vidyalay",
        "chhatrapati shahu sainiki vidyalay",
        "राजर्षी श्री छत्रपती शाहू सैनिकी विद्यालय",
        "शाहू सैनिकी विद्यालय", "शाहू सैनिक विद्यालय",
        "सैनिक शाळा", "सैनिक शाळेची", "सैनिक शाळेच्या", "सैनिक शाळेतील",
        "सैनिकी शाळा", "सैनिकी शाळेची", "सैनिकी शाळेच्या",
        "सैनिक विद्यालय", "सैनिक विद्यालयाची",
        "सैनिकी विद्यालय", "सैनिकी विद्यालयाची",
    ),
    "JBS": (
        "jbs", "junior basic school", "junior school",
        "shri chhatrapati shivaji junior basic school",
        "shree chhatrapati shivaji junior basic school",
        "chhatrapati shivaji junior basic school",
        "junior basic school sagroli",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूल",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक स्कूल",
        "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूल",
        "श्री छत्रपती शिवाजी जुनियर बेसिक स्कूल",
        "छत्रपती शिवाजी जुनिअर बेसिक स्कूल",
        "छत्रपती शिवाजी ज्युनिअर बेसिक स्कूल",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक शाळा",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूलचे",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूलची",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूलच्या",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूलमधील",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक स्कूलचे",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक स्कूलची",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक स्कूलच्या",
        "श्री छत्रपती शिवाजी ज्युनिअर बेसिक स्कूलमधील",
        "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूलचे",
        "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूलची",
        "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूलच्या",
        "श्री छत्रपती शिवाजी ज्युनियर बेसिक स्कूलमधील",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक शाळेचे",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक शाळेची",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक शाळेच्या",
        "श्री छत्रपती शिवाजी जुनिअर बेसिक शाळेतील",
        "ज्युनिअर बेसिक स्कूल", "ज्युनियर बेसिक स्कूल",
        "जुनिअर बेसिक स्कूल", "जुनियर बेसिक स्कूल",
        "श्री छत्रपती शिवाजी जुनिअर बीसी स्कूल",
        "श्री छत्रपती शिवाजी ज्युनिअर बीसी स्कूल",
        "श्री छत्रपती शिवाजी ज्युनियर बीसी स्कूल",
        "श्री छत्रपती शिवाजी जुनियर बीसी स्कूल",
        "छत्रपती शिवाजी जुनिअर बीसी स्कूल",
        "छत्रपती शिवाजी ज्युनिअर बीसी स्कूल",
        "जुनिअर बीसी स्कूल", "ज्युनिअर बीसी स्कूल",
        "ज्युनियर बीसी स्कूल", "जुनियर बीसी स्कूल",
        "जुनिअर बेसीक स्कूल", "ज्युनिअर बेसीक स्कूल",
        "जे बी एस", "जे बी एस स्कूल", "जेबीएस", "जेबीएस स्कूल",
    ),
    "MES": (
        "mes", "millennium", "millenium", "millennium school",
        "millennium english school", "millenium english school",
        "millennium english", "millenium english",
        "मिलेनियम स्कूल", "मिलिनियम स्कूल",
        "मिलेनियम इंग्लिश स्कूल", "मिलिनियम इंग्लिश स्कूल",
        "मिलेनियम इंग्रजी शाळा", "मिलिनियम इंग्रजी शाळा",
        "मिलेनियम इंग्लिश शाळा", "मिलिनियम इंग्लिश शाळा",
        "मिलेनियम इंग्लिश स्कूलची", "मिलेनियम इंग्लिश शाळेची",
        "मिलेनियम इंग्लिश शाळेच्या",
    ),
}


def _hello_department_hint(question, active_models=None):
    """Return (department code, name-matching question) for a named school."""
    normalized = f" {_normalize(question)} "
    aliases_by_code = {
        code: {_normalize(alias) for alias in aliases if _normalize(alias)}
        for code, aliases in _HELLO_DEPARTMENT_ALIASES.items()
    }
    department_model = (active_models or {}).get("Department")
    if department_model is not None:
        try:
            for department in department_model.query.filter_by(is_active=True).all():
                code = str(department.code or "").upper()
                if not code:
                    continue
                aliases_by_code.setdefault(code, set()).update(
                    _normalize(value) for value in (
                        department.code, department.name, department.marathi_name
                    ) if _normalize(value)
                )
        except Exception:
            # Static school aliases remain available if an optional label lookup
            # fails; HELLO must not fail the whole student lookup.
            pass

    matched_codes = {
        code for code, aliases in aliases_by_code.items()
        if any(f" {alias} " in normalized for alias in aliases)
    }
    if not matched_codes:
        # Handle Marathi postpositions attached to the final word of an alias
        # (e.g. "जे बी एस चे", "जुनिअर बीसी स्कूलचे", "मिलेनियम स्कूलमधील").
        suffix_re = r"(?:चे|ची|च्या|चा|मधील|तील|मध्ये|ला|वर)?"
        for code, aliases in aliases_by_code.items():
            if any(
                re.search(rf"(?<!\S){re.escape(alias)}{suffix_re}(?!\S)", normalized)
                for alias in aliases
            ):
                matched_codes.add(code)
    if len(matched_codes) != 1:
        return None, question

    code = next(iter(matched_codes))
    cleaned = normalized
    suffix_re = r"(?:चे|ची|च्या|चा|मधील|तील|मध्ये|ला|वर)?"
    for alias in sorted(aliases_by_code[code], key=len, reverse=True):
        cleaned = re.sub(
            rf"(?<!\S){re.escape(alias)}{suffix_re}(?!\S)", " ", cleaned
        )
    return code, " ".join(cleaned.split())


_HELLO_CLASS_ALIASES = (
    ("1st", ("1st", "पहिली", "पहली", "प्रथम इयत्ता")),
    ("2nd", ("2nd", "दुसरी", "दूसरी")),
    ("3rd", ("3rd", "तिसरी", "तीसरी")),
    ("4th", ("4th", "चौथी")),
    ("5th", ("5th", "पाचवी", "पांचवी", "पाँचवी")),
    ("6th", ("6th", "सहावी", "छठी")),
    ("7th", ("7th", "सातवी", "सातवीं")),
    ("8th", ("8th", "आठवी", "आठवीं")),
    ("9th", ("9th", "नववी", "नौवीं")),
    ("10th", ("10th", "दहावी", "दसवीं")),
    ("11th", ("11th", "अकरावी", "ग्यारहवीं")),
    ("12th", ("12th", "बारावी", "बारहवीं")),
    ("Nursery", ("nursery", "नर्सरी")),
    ("LKG", ("lkg", "एलकेजी")),
    ("UKG", ("ukg", "युकेजी", "यूकेजी")),
)


_HELLO_DIVISION_TOKENS = {
    "a": "A", "b": "B", "c": "C", "d": "D", "e": "E", "f": "F",
    "अ": "A", "ब": "B", "क": "C", "ड": "D", "इ": "E", "ई": "E", "फ": "F",
}


def _hello_class_and_division_hint(question):
    """Return (canonical standard, canonical division, cleaned question)."""
    normalized = f" {_normalize(question)} "
    suffix_re = r"(?:चा|ची|चे|च्या|त|मध्ये|मधील|ला)?"
    div_re = r"(?:\s+(?:तुकडी|division|div))?\s+(a|b|c|d|e|f|अ|ब|क|ड|इ|ई|फ)(?!\S)"
    matched = []
    div_hits = set()
    for std, aliases in _HELLO_CLASS_ALIASES:
        for alias in aliases:
            norm_alias = _normalize(alias)
            if not norm_alias:
                continue
            pat = rf"(?<!\S){re.escape(norm_alias)}{suffix_re}(?!\S)"
            if re.search(pat, normalized):
                matched.append((std, norm_alias))
                for m_div in re.finditer(
                    rf"(?<!\S){re.escape(norm_alias)}{suffix_re}{div_re}", normalized
                ):
                    mapped = _HELLO_DIVISION_TOKENS.get(m_div.group(1))
                    if mapped:
                        div_hits.add(mapped)
                break
    if not matched:
        m = re.search(
            rf"(?:class|std|standard|वर्ग|इयत्ता|कक्षा)\s*(1[0-2]|[1-9])(?:{div_re})?\b",
            normalized,
        )
        if m:
            num = int(m.group(1))
            std = {1: "1st", 2: "2nd", 3: "3rd"}.get(num, f"{num}th")
            div = _HELLO_DIVISION_TOKENS.get(m.group(2)) if m.group(2) else None
            cleaned = re.sub(
                rf"(?:class|std|standard|वर्ग|इयत्ता|कक्षा)\s*{num}(?:{div_re})?",
                " ",
                normalized,
            )
            return std, div, " ".join(cleaned.split())
        m_div_only = re.search(
            r"(?<!\S)(?:तुकडी|division|div)\s+(a|b|c|d|e|f|अ|ब|क|ड|इ|ई|फ)(?!\S)",
            normalized,
        )
        if m_div_only:
            div = _HELLO_DIVISION_TOKENS.get(m_div_only.group(1))
            cleaned = re.sub(
                r"(?<!\S)(?:तुकडी|division|div)\s+(?:a|b|c|d|e|f|अ|ब|क|ड|इ|ई|फ)(?!\S)",
                " ",
                normalized,
            )
            return None, div, " ".join(cleaned.split())
        return None, None, question
    unique_stds = {std for std, _ in matched}
    if len(unique_stds) != 1:
        return None, None, question
    std = next(iter(unique_stds))
    div = next(iter(div_hits)) if len(div_hits) == 1 else None
    cleaned = normalized
    for _, alias in matched:
        if div:
            cleaned = re.sub(
                rf"(?<!\S){re.escape(alias)}{suffix_re}{div_re}", " ", cleaned
            )
        cleaned = re.sub(
            rf"(?<!\S){re.escape(alias)}{suffix_re}(?!\S)", " ", cleaned
        )
    return std, div, " ".join(cleaned.split())


def _hello_class_hint(question):
    """Return (canonical standard like '4th', cleaned question) if a class is named."""
    std, _div, cleaned = _hello_class_and_division_hint(question)
    return std, cleaned


def _clock_minutes(hour, minute, meridiem):
    hour = int(hour) % 12
    if str(meridiem).upper() == "PM":
        hour += 12
    return hour * 60 + int(minute)


def _parse_class_timing(text):
    """Return ({period: (start, end)} for Mon-Fri, same for Saturday)."""
    weekday, saturday = {}, {}
    for part in str(text or "").split("|"):
        target = saturday if part.strip().lower().startswith("sat") else weekday
        for match in _TIMING_RE.finditer(part):
            target[int(match.group(1))] = (
                _clock_minutes(match.group(2), match.group(3), match.group(4)),
                _clock_minutes(match.group(5), match.group(6), match.group(7)),
            )
    return weekday, saturday


def _teacher_day_sessions(row, weekday_index):
    """Timetable sessions of one upload row for a weekday (0=Monday)."""
    if not 0 <= weekday_index < len(_WEEKDAY_KEYS):
        return []
    weekday_times, saturday_times = _parse_class_timing(row.get("class_timing"))
    times = saturday_times if weekday_index == 5 else weekday_times
    sessions = []
    for period in re.findall(r"\d+", str(row.get(_WEEKDAY_KEYS[weekday_index]) or "")):
        slot = times.get(int(period))
        if not slot:
            continue
        # HELLO must not present a late-night entry as a school lesson. The
        # current official schedules end by early evening; ignore rows at or
        # after 7 PM rather than claiming a teacher is teaching at night.
        if slot[0] >= 19 * 60 or slot[1] > 19 * 60:
            continue
        sessions.append({
            "period": int(period),
            "start": "%d:%02d" % divmod(slot[0], 60),
            "end": "%d:%02d" % divmod(slot[1], 60),
            "start_minutes": slot[0],
            "end_minutes": slot[1],
            "class_name": str(row.get("class_name") or ""),
            "division": str(row.get("division") or ""),
            "subject": str(row.get("subject") or ""),
        })
    return sessions


_HELLO_MALE = {"male", "m", "boy", "मुलगा", "पुरुष", "पु", "मुलगे", "लडका", "पुल्लिंग"}
_HELLO_FEMALE = {"female", "f", "girl", "मुलगी", "स्त्री", "स्री", "मुली", "लडकी", "स्त्रीलिंग"}


def _hello_gender(student):
    """Normalized 'male' / 'female' / '' from the uploaded gender column."""
    value = ""
    if isinstance(student, dict):
        for key in ("gender", "sex", "लिंग"):
            if student.get(key):
                value = str(student.get(key)).strip().strip(".").lower()
                break
    if value in _HELLO_MALE:
        return "male"
    if value in _HELLO_FEMALE:
        return "female"
    return ""


def _hello_spoken_name(student, fallback=""):
    """Devanagari name for Indian-accent speech; English name only if none."""
    if isinstance(student, dict):
        for key in ("_marathi_display_name", "marathi_name"):
            value = " ".join(str(student.get(key) or "").split())
            if any("\u0900" <= ch <= "\u097f" for ch in value):
                return value
    return str(fallback or "")


_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def _hello_requested_year(question, current_year):
    """Academic year explicitly asked for in a spoken question, else None.

    "2025-26", "2025-2026", "२०२५" or "2025" (→ 2025-26), and "last year"
    phrases (→ the year before the current report year).
    """
    text = str(question or "").translate(_DEVANAGARI_DIGITS)
    match = re.search(r"(?<!\d)(20\d{2})\s*[-–/]\s*(\d{2}|20\d{2})(?!\d)", text)
    if match:
        start = int(match.group(1))
        return f"{start}-{(start + 1) % 100:02d}"
    match = re.search(r"(?<!\d)(20\d{2})(?!\d)", text)
    if match:
        start = int(match.group(1))
        return f"{start}-{(start + 1) % 100:02d}"
    lowered = text.lower()
    if any(term in lowered for term in (
            "मागील वर्ष", "मागच्या वर्ष", "गेल्या वर्ष", "मागील वर्षी",
            "पिछले साल", "पिछले वर्ष", "last year", "previous year")):
        try:
            start = int(str(current_year)[:4]) - 1
        except ValueError:
            return None
        return f"{start}-{(start + 1) % 100:02d}"
    return None


def hello_now():
    """School-local time (IST) used for teacher availability answers."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("Asia/Kolkata"))


def _teacher_schedule_status(
    rows, now, teacher_name=None, substitutions=None, all_department_rows=None
):
    """Current/next/today/tomorrow sessions for one teacher at local time now."""
    from datetime import timedelta

    def day_sessions_for(target_rows, day_index):
        items = [s for row in target_rows for s in _teacher_day_sessions(row, day_index)]
        return sorted(items, key=lambda item: item["start_minutes"])

    teacher_key = _normalize(teacher_name) if teacher_name else ""
    today_date = now.date()
    tomorrow_date = today_date + timedelta(days=1)

    def apply_substitutions(base_sessions, target_date):
        if not teacher_key or not substitutions:
            return base_sessions, None
        weekday_idx = target_date.weekday()
        active_for_day = [
            sub for sub in substitutions
            if getattr(sub, "is_active", True)
            and sub.start_date <= target_date <= sub.end_date
        ]
        if not active_for_day:
            return base_sessions, None

        # 1. Check if this teacher is ON LEAVE on target_date
        leave_subs = [
            sub for sub in active_for_day
            if _normalize(sub.leave_teacher_name) == teacher_key
        ]
        leave_info = None
        sessions = list(base_sessions)
        if leave_subs:
            all_day_leave = any(sub.period_number is None for sub in leave_subs)
            covered_periods = {
                int(sub.period_number) for sub in leave_subs
                if sub.period_number is not None
            }
            substitutes = []
            for sub in leave_subs:
                name = str(sub.substitute_teacher_name or "").strip()
                if name and name not in substitutes:
                    substitutes.append(name)
            if all_day_leave:
                sessions = []
            else:
                sessions = [
                    item for item in sessions
                    if int(item.get("period") or 0) not in covered_periods
                ]
                if not sessions:
                    all_day_leave = True
            leave_info = {
                "on_leave": True,
                "all_day": all_day_leave,
                "periods": sorted(covered_periods),
                "substitutes": substitutes,
            }

        # 2. Check if this teacher is SUBSTITUTING for another teacher on target_date
        if all_department_rows:
            taking_subs = [
                sub for sub in active_for_day
                if _normalize(sub.substitute_teacher_name) == teacher_key
            ]
            if taking_subs:
                existing_keys = {
                    (item.get("period"), item.get("start_minutes"), item.get("class_name"), item.get("division"))
                    for item in sessions
                }
                for sub in taking_subs:
                    leave_key = _normalize(sub.leave_teacher_name)
                    leave_rows = [
                        row for row in all_department_rows
                        if _normalize(row.get("teacher_name")) == leave_key
                    ]
                    for item in day_sessions_for(leave_rows, weekday_idx):
                        if sub.period_number is not None and int(item.get("period") or 0) != int(sub.period_number):
                            continue
                        key = (item.get("period"), item.get("start_minutes"), item.get("class_name"), item.get("division"))
                        if key in existing_keys:
                            continue
                        existing_keys.add(key)
                        added = dict(item)
                        added["substituted_for"] = str(sub.leave_teacher_name or "").strip()
                        sessions.append(added)
                sessions.sort(key=lambda item: item["start_minutes"])

        return sessions, leave_info

    today_index = now.weekday()
    minutes = now.hour * 60 + now.minute
    today, leave_today = apply_substitutions(
        day_sessions_for(rows, today_index), today_date
    )
    tomorrow_index = (today_index + 1) % 7
    tomorrow, leave_tomorrow = apply_substitutions(
        day_sessions_for(rows, tomorrow_index), tomorrow_date
    )
    current = next((
        item for item in today
        if item["start_minutes"] <= minutes < item["end_minutes"]
    ), None)
    upcoming = next((item for item in today if item["start_minutes"] > minutes), None)
    return {
        "today_name": _WEEKDAY_KEYS[today_index] if today_index < 6 else "sunday",
        "now": "%d:%02d" % (now.hour, now.minute),
        "current": current,
        "next": upcoming,
        "today": today,
        "tomorrow_name": (
            _WEEKDAY_KEYS[tomorrow_index] if tomorrow_index < 6 else "sunday"
        ),
        "tomorrow": tomorrow,
        "after_school": bool(today) and minutes >= today[-1]["end_minutes"],
        "leave_today": leave_today,
        "leave_tomorrow": leave_tomorrow,
    }


def _hello_name_match_detail(student, question):
    """Return (match_type, score) for a name embedded in a spoken/typed question."""
    filler_words = {
        "hello", "hi", "hey", "ssm", "student", "students", "information",
        "details", "detail", "about", "please", "tell", "show", "give",
        "find", "what", "who", "which", "where", "how", "is", "are", "was",
        "the", "of", "for", "in", "on", "to", "my", "his", "her", "their",
        "marks", "mark", "score", "scores", "progress", "result", "results",
        "academic", "report", "exam", "unit", "test", "class", "division",
        "standard", "school", "teacher", "teachers", "subject", "subjects",
        "timetable", "schedule", "period", "mobile", "phone", "number",
        "contact", "full", "name", "current", "tellme", "check", "get",
        "sanga", "saanga", "mahiti", "gun", "varg", "vargat", "vargatil",
        "shikshak", "kiti", "kon", "konta", "konti", "kontya", "kashi",
        "kasa", "cha", "chi", "che", "chya", "aahe", "aahet", "ahe", "ahet",
        "mala", "tyachi", "tyache", "tichi", "tiche", "yanchi", "baddal",
        "हॅलो", "हेलो", "नमस्कार", "कृपया", "मला", "तुम्ही",
        "विद्यार्थी", "विद्यार्थिनी", "विद्यार्थ्याची", "विद्यार्थ्याच्या",
        "विद्यार्थ्याचे", "विद्यार्थिनीची", "विद्यार्थिनीचे", "विद्यार्थिनीच्या",
        "माहिती", "सांगा", "सांग", "सांगशील", "सांगाल", "द्या", "दाखवा",
        "गुण", "अंक", "मार्क्स", "प्रगती", "निकाल", "रिझल्ट", "परीक्षा",
        "चाचणी", "घटक", "सत्र", "शैक्षणिक", "अहवाल", "वर्ग", "वर्गात",
        "वर्गातील", "वर्गावर", "इयत्ता", "तुकडी", "शाळा", "शाळेचे", "शाळेत",
        "कक्षा", "शिक्षक", "शिक्षिका", "अध्यापक", "सर", "मॅडम", "सरांचा",
        "सरांचे", "विषय", "वेळापत्रक", "तासिका", "तास", "नंबर", "मोबाइल",
        "मोबाईल", "फोन", "संपर्क", "कोण", "कोणता", "कोणती", "कोणते",
        "कोणत्या", "किती", "काय", "कशी", "कसा", "कसे", "कुठे", "आहे",
        "आहेत", "होते", "होती", "शिकतो", "शिकते", "शिकवतात", "चा", "ची",
        "चे", "च्या", "ला", "मध्ये", "साठी", "बद्दल", "यांची", "यांचा",
        "यांचे", "तिची", "तिचे", "तिच्या", "त्याची", "त्याचे", "त्याच्या",
        "ही", "हा", "हे", "का", "पूर्ण", "संपूर्ण", "विषयी", "नाव", "मार्क", "कुठल्या", "कुठल्यात",
        "शिकतो", "शिकत", "प्रथम", "द्वितीय", "पहिल्या", "दुसऱ्या", "सत्राचे",
        "सत्राचा", "सत्राची", "उपस्थिती", "हजेरी", "त्याचे", "तिचा", "त्याचा",
        "आहेत", "कुठे", "सध्या",
        "बताओ", "बताइए", "जानकारी", "अंक", "प्रगति", "कक्षा", "स्कूल",
        "शिक्षक", "में", "का", "की", "के", "क्या", "कौन", "कितने", "है",
        "हैं", "से", "दिखाएं", "दीजिए", "मुझे", "उसका", "उसकी",
    }
    generic_titles = {"mr", "mrs", "ms", "shri", "smt", "ku", "श्री", "श्रीमती", "कु", "कुमार", "कुमारी"}
    question_tokens = {
        token for token in _expand_voice_tokens(question)
        if token not in filler_words
        and token not in generic_titles
        and not re.fullmatch(r"(?:20\d{2}-\d{2}|\d+(?:st|nd|rd|th)?)", token)
    }
    if not question_tokens:
        return None, 0
    candidate_query = " ".join(sorted(question_tokens))
    searchable_values = [student.get(field) for field in SEARCH_FIELDS]
    custom = student.get("custom_fields")
    if isinstance(custom, dict):
        searchable_values.extend(custom.values())
    search_text = " ".join(
        _normalize(value) for value in searchable_values if value is not None
    )
    if all(token in search_text for token in question_tokens):
        return "exact", len(question_tokens)
    query_match = student_query_match(student, candidate_query, search_text)
    if query_match:
        return query_match, len(question_tokens)

    name_fields = (
        "_english_display_name", "_marathi_display_name", "_report_name",
        "english_name", "marathi_name", "name", "student_name",
        "display_name", "first_name", "first_name_english",
        "first_name_marathi", "middle_name", "middle_name_english",
        "middle_name_marathi", "surname", "surname_english",
        "surname_marathi", "last_name",
    )
    names = []
    for field in name_fields:
        normalized = _normalize(student.get(field))
        if normalized and normalized not in names:
            names.append(normalized)
    phonetic_question = _phonetic_token(_normalize(question))
    for name in names:
        if len(name) >= 3 and (
            name in _normalize(question)
            or _phonetic_token(name) in phonetic_question
        ):
            return "exact", max(len(name.split()), 2)

    name_tokens = {
        token for name in names for token in name.split()
        if token not in filler_words and token not in generic_titles
    }
    phonetic_name_map = {}
    cross_script_name_map = {}
    for token in name_tokens:
        phonetic_name_map.setdefault(_phonetic_token(token), set()).add(token)
        if not any(ch.isdigit() for ch in token):
            ckey = _cross_script_key(token)
            if len(ckey) >= 2:
                cross_script_name_map.setdefault(ckey, set()).add(token)

    exact_matched_name_tokens = set()
    unmatched_question_tokens = set()
    for q_token in question_tokens:
        pq = _phonetic_token(q_token)
        if pq in phonetic_name_map:
            exact_matched_name_tokens.update(phonetic_name_map[pq])
            continue
        q_is_dev = _has_devanagari(q_token)
        cq = _cross_script_key(q_token) if not any(ch.isdigit() for ch in q_token) else ""
        cross_hits = {
            n_token for n_token in cross_script_name_map.get(cq, ())
            if _has_devanagari(n_token) != q_is_dev
        } if len(cq) >= 2 else set()
        if cross_hits:
            exact_matched_name_tokens.update(cross_hits)
        else:
            unmatched_question_tokens.add(q_token)

    if len(exact_matched_name_tokens) >= 2:
        return "exact", len(exact_matched_name_tokens)

    fuzzy_matched_name_tokens = set()
    if exact_matched_name_tokens:
        for q_token in unmatched_question_tokens:
            pq = _phonetic_token(q_token)
            if len(pq) < 3 or any(ch.isdigit() for ch in pq):
                continue
            q_is_dev = _has_devanagari(q_token)
            cq = _cross_script_key(q_token)
            for n_token in name_tokens:
                if n_token in exact_matched_name_tokens:
                    continue
                pn = _phonetic_token(n_token)
                if any(ch.isdigit() for ch in pn):
                    continue
                if len(pn) >= 3 and _one_edit_apart(pq, pn):
                    fuzzy_matched_name_tokens.add(n_token)
                    break
                if _has_devanagari(n_token) != q_is_dev and len(cq) >= 4:
                    cn = _cross_script_key(n_token)
                    if len(cn) >= 4 and _one_edit_apart(cq, cn):
                        fuzzy_matched_name_tokens.add(n_token)
                        break

    if exact_matched_name_tokens and (
        len(exact_matched_name_tokens) + len(fuzzy_matched_name_tokens) >= 2
    ):
        return "similar_name", len(exact_matched_name_tokens) + len(fuzzy_matched_name_tokens)

    if len(exact_matched_name_tokens) == 1 and len(question_tokens) == 1:
        return "partial_name", 1
    return None, 0


def _hello_name_match(student, question):
    """Match a full/near-full name embedded in a spoken or typed question."""
    return _hello_name_match_detail(student, question)[0]


def _hello_is_student_mobile_field(label):
    normalized = _normalize(label)
    if any(term in normalized for term in (
            "parent", "guardian", "father", "mother", "पालक", "वडील", "आई")):
        return False
    return normalized in {
        "mobile", "mobile number", "mobile no", "mobile phone", "phone",
        "contact", "contact number", "student mobile", "student phone",
        "student mobile number",
        "मोबाइल", "मोबाईल", "मोबाइल नंबर", "मोबाईल नंबर", "फोन",
        "मोबाइल क्रमांक", "मोबाईल क्रमांक", "संपर्क", "संपर्क क्रमांक",
        "विद्यार्थी मोबाइल", "विद्यार्थ्याचा मोबाइल",
        "विद्यार्थ्यांचा मोबाइल", "विद्यार्थी फोन",
    } or "student mobile" in normalized or "विद्यार्थी मोबाइल" in normalized


def _hello_is_private_field(label):
    """Exclude sensitive personal/financial PII from password-free HELLO."""
    if _hello_is_student_mobile_field(label):
        return True
    normalized = _normalize(label)
    private_keywords = (
        "mobile", "phone", "contact", "मोबाइल", "मोबाईल", "फोन", "संपर्क",
        "aadhar", "aadhaar", "आधार",
        "bank", "account", "ifsc", "बँक", "खाते", "आयएफएससी",
        "address", "पत्ता",
        "email", "ईमेल",
    )
    return any(keyword in normalized for keyword in private_keywords)


def register_education_student_information_routes(app, models, helpers):
    """Register password-gated reads, with an explicit academic-year filter."""
    bp = Blueprint("education_student_information", __name__)
    StudentData = models["StudentData"]
    TeacherLogin = models["TeacherLogin"]
    Department = models.get("Department")
    GhatakMarks = models.get("GhatakMarks")
    FirstTermMarks = models.get("FirstTermMarks")
    SecondTermMarks = models.get("SecondTermMarks")
    AkarikSankalitMarks = models.get("AkarikSankalitMarks")
    Subject = models.get("Subject")
    TeacherScheduleUpload = models.get("TeacherScheduleUpload")
    HostelStudent = models.get("HostelStudent")
    SkillStudent = models.get("SkillStudent")
    cur_report_year = helpers["cur_report_year"]
    canonical_roster = helpers["_canonical_report_roster"]
    choose_roster = helpers["choose_roster"]
    report_years = tuple(helpers.get("report_years", (
        "2025-26", "2026-27", "2027-28", "2028-29", "2029-30",
    )))

    def clear_access():
        for key in (
            "education_student_info_department",
            "education_student_info_year",
            "education_student_info_login_at",
        ):
            session.pop(key, None)

    def authorized():
        year = str(cur_report_year())
        login_at = session.get("education_student_info_login_at")
        try:
            valid_age = login_at is not None and 0 <= time.time() - float(login_at) <= AUTH_TTL_SECONDS
        except (TypeError, ValueError):
            valid_age = False
        valid = bool(
            valid_age and session.get("education_student_info_year") == year
        )
        if not valid:
            clear_access()
        return year, valid

    def no_store(response):
        if isinstance(response, tuple):
            response = (no_store(response[0]), *response[1:])
            return response
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
        return response

    def limited(ip_address):
        now = time.time()
        with _login_lock:
            recent = [stamp for stamp in _login_failures[ip_address]
                      if now - stamp < LOGIN_WINDOW_SECONDS]
            _login_failures[ip_address] = recent
            return len(recent) >= LOGIN_LIMIT

    def failed_attempt(ip_address):
        now = time.time()
        with _login_lock:
            recent = [stamp for stamp in _login_failures[ip_address]
                      if now - stamp < LOGIN_WINDOW_SECONDS]
            recent.append(now)
            _login_failures[ip_address] = recent

    def hello_chat_limited(ip_address):
        now = time.time()
        with _hello_chat_lock:
            recent = [
                stamp for stamp in _hello_chat_requests[ip_address]
                if now - stamp < HELLO_CHAT_WINDOW_SECONDS
            ]
            if len(recent) >= HELLO_CHAT_LIMIT:
                _hello_chat_requests[ip_address] = recent
                return True
            recent.append(now)
            _hello_chat_requests[ip_address] = recent
            return False

    def department_names(active_models=None):
        dept_model = (active_models or models).get("Department")
        if dept_model is None:
            return {}
        names = {
            str(item.code or "").upper(): str(item.marathi_name or item.name or item.code)
            for item in dept_model.query.filter_by(is_active=True).all()
            if item.code
        }
        # HELLO uses a stable Marathi school name even if the legacy
        # departments row contains the Hindi spelling "छत्रपति".
        if "SCSHS" in names:
            names["SCSHS"] = "श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज"
        return names

    def department_names_en(active_models=None):
        dept_model = (active_models or models).get("Department")
        names = dict(_HELLO_EN_DEPARTMENTS)
        if dept_model is not None:
            for item in dept_model.query.filter_by(is_active=True).all():
                code = str(item.code or "").upper()
                if code and code not in names:
                    names[code] = str(item.name or item.code)
        return names

    def authorized_rosters(year, active_models=None):
        scoped_models = active_models or models
        student_model = scoped_models["StudentData"]
        teacher_model = scoped_models["TeacherLogin"]
        filters = {"is_active": True}
        if year:
            filters["academic_year"] = year
        # The application normally injects its dashboard year into every ORM
        # read. This gated directory has its own explicit year selector.
        rows = student_model.query.execution_options(
            include_all_years=True
        ).filter_by(**filters).all()
        teachers = teacher_model.query.filter_by(is_active=True).all()
        assignments_by_department = defaultdict(set)
        teacher_names_by_department = defaultdict(dict)
        for teacher in teachers:
            dept_code = str(teacher.department or "").upper()
            assignments_by_department[dept_code].add(
                (teacher.username, teacher.class_assigned)
            )
            teacher_names_by_department[dept_code][teacher.username] = teacher.name

        names_by_department = department_names(scoped_models)
        grouped = defaultdict(list)
        for row in rows:
            dept_code = str(row.department or "").upper()
            grouped[(dept_code, row.academic_year, row.standard, row.division)].append(row)
        rosters = []
        warnings = set()
        for (dept_code, roster_year, standard, division), candidates in grouped.items():
            class_label = f"{standard or ''} {division or ''} ({roster_year})".strip()
            dept_label = names_by_department.get(dept_code) or dept_code or "विभाग उपलब्ध नाही"
            try:
                selected = choose_roster(
                    candidates, assignments_by_department[dept_code]
                )
                try:
                    students = json.loads(selected.student_json_data or "[]")
                    if not isinstance(students, list):
                        raise ValueError("invalid_roster")
                    roster = canonical_roster(students, dept_code)
                    rosters.append((
                        selected, roster,
                        teacher_names_by_department[dept_code].get(
                            selected.teacher_username, ""),
                        False, dept_label,
                    ))
                    continue
                except (TypeError, ValueError, json.JSONDecodeError):
                    warnings.add(f"{dept_label} — {class_label}: roster वाचता आली नाही")
            except (TypeError, ValueError, json.JSONDecodeError):
                warnings.add(f"{dept_label} — {class_label}: एकापेक्षा जास्त roster याद्या")

            # An unresolved duplicate must not hide a student. Search each
            # readable copy separately, marking the source as conflicting.
            for candidate in candidates:
                try:
                    students = json.loads(candidate.student_json_data or "[]")
                    if not isinstance(students, list):
                        raise ValueError("invalid_roster")
                    roster = canonical_roster(students, dept_code)
                    rosters.append((
                        candidate, roster,
                        teacher_names_by_department[dept_code].get(
                            candidate.teacher_username, ""),
                        True, dept_label,
                    ))
                except (TypeError, ValueError, json.JSONDecodeError):
                    warnings.add(f"{dept_label} — {class_label}: roster वाचता आली नाही")
        return rosters, sorted(warnings)

    def student_search_text(student):
        values = [student.get(field) for field in SEARCH_FIELDS]
        custom = student.get("custom_fields")
        if isinstance(custom, dict):
            values.extend(custom.values())
        return " ".join(_normalize(value) for value in values if value is not None)

    def first_value(student, candidates):
        for key in candidates:
            value = student.get(key)
            if value is not None and str(value).strip():
                if isinstance(value, (dict, list)):
                    return json.dumps(value, ensure_ascii=False)
                return str(value).strip()
        normalized_values = {}
        for key, value in student.items():
            normalized_key = _normalize_field_key(key)
            if normalized_key and value is not None and str(value).strip():
                normalized_values.setdefault(normalized_key, value)
        for key in candidates:
            value = normalized_values.get(_normalize_field_key(key))
            if value is not None and str(value).strip():
                if isinstance(value, (dict, list)):
                    return json.dumps(value, ensure_ascii=False)
                return str(value).strip()
        return ""

    def _student_name_keys(student):
        keys = set()
        for key in (
            "_report_name", "_english_display_name", "_marathi_display_name",
            "english_name", "marathi_name", "name", "student_name",
            "display_name",
        ):
            normalized = _normalize(student.get(key))
            if normalized:
                keys.add(normalized)
        return keys

    def _student_assessment_report(record, students, student, active_models=None):
        """Read saved exam marks for this one roster identity, year, and class."""
        scoped_models = active_models or models
        ghatak_model = scoped_models.get("GhatakMarks")
        first_term_model = scoped_models.get("FirstTermMarks")
        second_term_model = scoped_models.get("SecondTermMarks")
        akarik_model = scoped_models.get("AkarikSankalitMarks")
        subject_model = scoped_models.get("Subject")
        if not all((ghatak_model, first_term_model, second_term_model)):
            return []

        grade_match = re.search(r"\d+", str(record.standard or ""))
        grade = int(grade_match.group()) if grade_match else 0
        is_college = grade in (11, 12) or "COLLEGE" in (
            f"{record.standard or ''} {record.division or ''}".upper()
        )
        target_roll = str(student.get("roll_no") or student.get("roll_number") or "")
        target_names = _student_name_keys(student)
        if not target_roll and not target_names:
            return []
        name_counts = defaultdict(int)
        for roster_student in students:
            for name_key in _student_name_keys(roster_student):
                name_counts[name_key] += 1
        unique_target_names = {
            name_key for name_key in target_names if name_counts[name_key] == 1
        }

        same_roll_count = sum(
            1 for roster_student in students
            if str(roster_student.get("roll_no") or roster_student.get("roll_number") or "")
            == target_roll
        ) if target_roll else 0

        def name_token_sets(roster_student):
            return [
                frozenset(_phonetic_token(tok) for tok in key.split())
                for key in _student_name_keys(roster_student)
                if len(key.split()) >= 2
            ]

        target_token_sets = name_token_sets(student)
        roster_token_sets = [
            (roster_student is student, name_token_sets(roster_student))
            for roster_student in students if isinstance(roster_student, dict)
        ]

        def same_roll_number(left, right):
            try:
                return int(str(left).strip()) == int(str(right).strip())
            except (TypeError, ValueError):
                return str(left).strip() == str(right).strip()

        def word_order_match(mark_name, mark_roll):
            """Marks typed with another word order or an extra name (e.g.
            "खासभागे स्वराली शीतल कैलास" for roster "कैलास खासभागे स्वराली").
            Every roster name word must appear, only this one roster student
            may fit, and a roll number on both sides must agree."""
            mark_tokens = {_phonetic_token(tok) for tok in mark_name.split()}
            if not any(tokens <= mark_tokens for tokens in target_token_sets):
                return False
            fitting = sum(
                1 for _is_target, token_sets in roster_token_sets
                if any(tokens <= mark_tokens for tokens in token_sets)
            )
            if fitting != 1:
                return False
            if target_roll and mark_roll:
                return same_roll_number(target_roll, mark_roll)
            return True

        def matches_student(mark):
            mark_roll = str(getattr(mark, "roll_no", "") or "")
            mark_name = _normalize(getattr(mark, "name", ""))
            if mark_name:
                # A matching full name is safe even if a historical roll number
                # was reused. A different non-empty name must never be attached
                # by roll number alone.
                return mark_name in unique_target_names or word_order_match(
                    mark_name, mark_roll)
            return bool(target_roll and same_roll_count == 1 and mark_roll == target_roll)

        def scoped_rows(model):
            if model is None:
                return []
            query = model.query.execution_options(include_all_years=True)
            rows = query.filter_by(
                department=record.department,
                academic_year=record.academic_year,
                standard=record.standard,
                division=record.division,
            ).all()
            return [row for row in rows if matches_student(row)]

        def mark_value(raw):
            if raw is None:
                return None
            try:
                number = float(raw)
            except (TypeError, ValueError):
                return str(raw).strip() or None
            return int(number) if number.is_integer() else number

        exams = {}

        def add_exam(key, title, exam_type, rows, value_getter):
            if not rows:
                return
            by_subject = {}

            def saved_at_rank(value):
                if value is None:
                    return 0.0
                if hasattr(value, "timestamp"):
                    try:
                        return value.timestamp()
                    except (OverflowError, OSError, ValueError):
                        return 0.0
                try:
                    return float(value)
                except (TypeError, ValueError):
                    return 0.0

            for mark in rows:
                subject = str(getattr(mark, "subject", "") or "").strip()
                if not subject:
                    continue
                value = mark_value(value_getter(mark))
                if value is None:
                    continue
                # The mark tables are unique by year/class/subject. If old
                # duplicates exist, retain the most recently saved entry.
                existing = by_subject.get(subject)
                if existing is None or (
                    saved_at_rank(getattr(mark, "saved_at", None))
                    >= saved_at_rank(existing[0])
                ):
                    by_subject[subject] = (
                        getattr(mark, "saved_at", None),
                        value,
                    )
            if not by_subject:
                return
            max_by_subject = {}
            if subject_model is not None:
                subject_filters = {
                    "department": record.department,
                    "standard": record.standard,
                    "division": record.division,
                    "is_active": True,
                }
                if hasattr(subject_model, "academic_year") and record.academic_year:
                    subject_filters["academic_year"] = record.academic_year
                subject_rows = subject_model.query.execution_options(
                    include_all_years=True
                ).filter_by(**subject_filters).all()
                expected_exam = (
                    "घटक चाचणी" if exam_type == "ghatak"
                    else "प्रथम सत्र" if key == "first_term"
                    else "द्वितीय सत्र"
                )
                for subject_row in subject_rows:
                    if _normalize(subject_row.exam_type) != _normalize(expected_exam):
                        continue
                    try:
                        maximum = float(subject_row.max_marks or 0)
                    except (TypeError, ValueError):
                        continue
                    if maximum > 0:
                        max_by_subject[_normalize(subject_row.name)] = maximum
            subjects = []
            values = []
            total_marks = 0
            maximum_total = 0
            all_maxima_known = True
            for subject in sorted(by_subject, key=lambda value: value.casefold()):
                value = by_subject[subject][1]
                values.append(value)
                if isinstance(value, (int, float)) and value > 0:
                    total_marks += value
                maximum = max_by_subject.get(_normalize(subject))
                if maximum is None:
                    all_maxima_known = False
                else:
                    maximum_total += maximum
                if isinstance(value, (int, float)) and value > 0:
                    status = "गुण नोंदले"
                elif (isinstance(value, (int, float)) and value < 0) or (
                    isinstance(value, str) and value.upper() == "A"
                ):
                    status = "अनुपस्थित"
                else:
                    status = "गुण नोंद नाही"
                subjects.append({
                    "subject": subject,
                    "marks": value,
                    "status": status,
                })
            try:
                from report_summary_utils import teacher_report_attempt
                result_state = teacher_report_attempt(
                    values, exam_type, is_college=is_college
                )
            except Exception:
                result_state = "unentered"
            result_labels = {
                "passed": "उत्तीर्ण",
                "failed": "अनुत्तीर्ण",
                "absent": "अनुपस्थित",
                "unentered": "गुण नोंद नाही",
            }
            exams[key] = {
                "key": key,
                "title": title,
                "subjects": subjects,
                "total_marks": total_marks,
                "maximum_marks": (
                    maximum_total
                    if all_maxima_known and maximum_total > 0 else None
                ),
                "percentage": (
                    round(total_marks * 100 / maximum_total, 2)
                    if all_maxima_known and maximum_total > 0 else None
                ),
                "result": result_labels.get(result_state, "गुण नोंद नाही"),
            }

        ghatak_rows = scoped_rows(ghatak_model)
        test_numbers = sorted(
            {str(row.test_no or "").strip() for row in ghatak_rows if row.test_no},
            key=lambda value: (
                int(re.search(r"\d+", value).group())
                if re.search(r"\d+", value) else 999,
                value.casefold(),
            ),
        )
        for index, test_no in enumerate(test_numbers, 1):
            test_rows = [
                row for row in ghatak_rows
                if str(row.test_no or "").strip() == test_no
            ]
            test_match = re.search(r"\d+", test_no)
            test_number = int(test_match.group()) if test_match else index
            add_exam(
                f"ghatak_{test_number}",
                f"घटक चाचणी {test_number}",
                "ghatak",
                test_rows,
                lambda row: row.marks,
            )

        if grade <= 8 and akarik_model is not None:
            akarik_rows = scoped_rows(akarik_model)
            for term, title in (("first", "प्रथम सत्र"), ("second", "द्वितीय सत्र")):
                add_exam(
                    f"{term}_term",
                    title,
                    "term",
                    [row for row in akarik_rows if str(row.term or "").lower() == term],
                    lambda row: (
                        row.sankalit_total2
                        if row.sankalit_total2 is not None else row.akarik_total
                    ),
                )
        else:
            add_exam(
                "first_term",
                "प्रथम सत्र",
                "term",
                scoped_rows(first_term_model),
                lambda row: row.marks,
            )
            add_exam(
                "second_term",
                "द्वितीय सत्र",
                "term",
                scoped_rows(second_term_model),
                lambda row: row.marks,
            )

        ordered = []
        for index in range(1, 5):
            exam = exams.get(f"ghatak_{index}")
            if exam:
                ordered.append(exam)
        for key in ("first_term", "second_term"):
            if key in exams:
                ordered.append(exams[key])
        ordered.extend(
            exam for key, exam in sorted(exams.items())
            if key not in {
                "first_term", "second_term",
                "ghatak_1", "ghatak_2", "ghatak_3", "ghatak_4",
            }
        )
        return ordered

    def _hello_hostel_match(record, student, active_models=None):
        """Read only a matched hostel name, not the sensitive hostel row."""
        scoped_models = active_models or models
        hostel_model = scoped_models.get("HostelStudent")
        if hostel_model is None:
            return None
        target_token_sets = {
            frozenset(_phonetic_token(token) for token in name.split())
            for name in _student_name_keys(student) if len(name.split()) >= 2
        }
        if not target_token_sets:
            return None
        rows = hostel_model.query.execution_options(
            include_all_years=True
        ).filter_by(
            department=record.department,
            academic_year=record.academic_year,
            student_class=record.standard,
            division=record.division,
        ).all()
        matches = set()
        for row in rows:
            row_tokens = frozenset(
                _phonetic_token(token) for token in _normalize(row.name).split()
            )
            if row_tokens in target_token_sets:
                hostel_name = str(row.hostel_name or "").strip()
                if hostel_name:
                    matches.add(hostel_name)
        return next(iter(matches)) if len(matches) == 1 else None

    def _hello_skill_names(record, roster_students, student, active_models=None):
        """Return verified current-year SCSHS skill labels only."""
        skill_model = (active_models or models).get("SkillStudent")
        if skill_model is None:
            return []
        if (str(record.department or "").upper() != "SCSHS"
                or str(record.academic_year or "") != str(cur_report_year())):
            return []

        def name_token_sets(source):
            return {
                frozenset(_phonetic_token(token) for token in name.split())
                for name in _student_name_keys(source) if len(name.split()) >= 2
            }

        target_tokens = name_token_sets(student)
        if not target_tokens:
            return []
        roster_matches = [
            index for index, roster_student in enumerate(roster_students or [])
            if isinstance(roster_student, dict)
            and (name_token_sets(roster_student) & target_tokens)
        ]
        if len(roster_matches) != 1:
            return []
        target_storage_index = student.get("_storage_index") if isinstance(student, dict) else None
        target_index = roster_matches[0]
        target_row = roster_students[target_index]
        if not (
            target_row is student
            or (target_storage_index is not None
                and target_row.get("_storage_index") == target_storage_index)
        ):
            return []

        rows = skill_model.query.execution_options(
            include_all_years=True
        ).filter_by(
            department="SCSHS",
            student_class=record.standard,
            division=record.division,
        ).all()
        skills = set()
        for row in rows:
            row_tokens = frozenset(
                _phonetic_token(token) for token in _normalize(row.name or "").split()
            )
            if not row_tokens:
                continue
            matching_roster_indices = [
                index for index, roster_student in enumerate(roster_students or [])
                if isinstance(roster_student, dict)
                and row_tokens in name_token_sets(roster_student)
            ]
            if matching_roster_indices == [target_index]:
                skill = " ".join(str(row.skill or "").split())
                if skill:
                    skills.add(skill)
        return sorted(skills, key=str.casefold)

    def _student_teacher_assignments(record, active_models=None):
        schedule_model = (active_models or models).get("TeacherScheduleUpload")
        if schedule_model is None:
            return []
        upload = latest_schedule_upload(
            schedule_model,
            str(record.department or "").upper(),
            str(record.academic_year or ""),
        )
        if upload is None:
            return []
        try:
            rows = json.loads(upload.rows_json or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            return []
        if not isinstance(rows, list):
            return []
        return teacher_assignments_for_class(
            rows, record.standard, record.division
        )

    @bp.get("/api/education-student-info/auth")
    def student_info_auth_status():
        _year, is_authorized = authorized()
        return no_store(jsonify({"authenticated": is_authorized}))

    @bp.post("/api/education-student-info/auth")
    def student_info_authenticate():
        expected = os.environ.get("EDUCATION_STUDENT_INFO_PASSWORD", "")
        if not expected:
            return no_store((jsonify({
                "error": "Student Information पासवर्ड सुरक्षितरीत्या सेट केलेला नाही."
            }), 503))
        ip_address = request.remote_addr or "unknown"
        if limited(ip_address):
            return no_store((jsonify({
                "error": "अनेक अयशस्वी प्रयत्न झाले. 15 मिनिटांनी पुन्हा प्रयत्न करा."
            }), 429))
        supplied = str((request.get_json(silent=True) or {}).get("password") or "")
        if not supplied or not hmac.compare_digest(
                supplied.encode("utf-8"), expected.encode("utf-8")):
            failed_attempt(ip_address)
            return no_store((jsonify({"error": "पासवर्ड योग्य नाही."}), 401))
        with _login_lock:
            _login_failures.pop(ip_address, None)
        session.pop("education_student_info_department", None)
        session["education_student_info_year"] = str(cur_report_year())
        session["education_student_info_login_at"] = time.time()
        return no_store(jsonify({"authenticated": True}))

    @bp.post("/api/education-student-info/logout")
    def student_info_logout():
        clear_access()
        return no_store(jsonify({"success": True}))

    @bp.post("/api/education-student-info/search")
    def student_info_search():
        _year, is_authorized = authorized()
        if not is_authorized:
            return no_store((jsonify({"error": "पुन्हा Student Information पासवर्ड टाका."}), 401))
        payload = request.get_json(silent=True) or {}
        query = str(payload.get("query") or "").strip()
        selected_year = str(payload.get("academic_year") or "ALL")
        if selected_year != "ALL" and selected_year not in report_years:
            return no_store((jsonify({"error": "योग्य शैक्षणिक वर्ष निवडा."}), 400))
        needle = _normalize(query)
        if len(needle) < 2 or len(query) > 120:
            return no_store((jsonify({"error": "किमान 2 अक्षरे टाका."}), 400))
        try:
            rosters, warnings = authorized_rosters(
                None if selected_year == "ALL" else selected_year
            )
            matches = []
            for record, students, teacher_name, roster_conflict, dept_label in rosters:
                for student in students:
                    if not isinstance(student, dict):
                        continue
                    match_type = student_query_match(
                        student, query, student_search_text(student)
                    )
                    if not match_type:
                        continue
                    display_name = (
                        student.get("_english_display_name")
                        or student.get("_marathi_display_name")
                        or student.get("_report_name")
                        or first_value(student, ("english_name", "marathi_name", "name", "student_name"))
                        or "नाव उपलब्ध नाही"
                    )
                    matches.append({
                        "record_id": record.id,
                        "storage_index": student.get("_storage_index"),
                        "name": str(display_name),
                        "marathi_name": str(student.get("_marathi_display_name") or ""),
                        "standard": str(record.standard or ""),
                        "division": str(record.division or ""),
                        "department_code": str(record.department or ""),
                        "department_name": dept_label,
                        "academic_year": str(record.academic_year or ""),
                        "match_type": match_type,
                        "student_id": first_value(student, (
                            "student_id", "gr_no", "admission_number", "roll_no", "roll_number"
                        )),
                        "head_teacher": teacher_name,
                        "roster_conflict": roster_conflict,
                    })
            matches.sort(key=lambda item: (
                item["match_type"] != "exact", _normalize(item["name"]),
                -int(item["academic_year"][:4]) if item["academic_year"][:4].isdigit() else 0,
                item["department_code"], item["standard"], item["division"],
            ))
            return no_store(jsonify({
                "students": matches[:50],
                "limited": len(matches) > 50,
                "ambiguous_classes": warnings,
                "academic_year": selected_year,
                "department": "ALL",
            }))
        except Exception:
            return no_store((jsonify({"error": "विद्यार्थी शोधताना त्रुटी आली."}), 500))

    @bp.post("/api/education-student-info/detail")
    def student_info_detail():
        _year, is_authorized = authorized()
        if not is_authorized:
            return no_store((jsonify({"error": "पुन्हा Student Information पासवर्ड टाका."}), 401))
        data = request.get_json(silent=True) or {}
        try:
            record_id = int(data.get("record_id"))
            storage_index = int(data.get("storage_index"))
        except (TypeError, ValueError):
            return no_store((jsonify({"error": "विद्यार्थी निवड अवैध आहे."}), 400))
        try:
            rosters, _warnings = authorized_rosters(None)
            selected = next(
                (item for item in rosters if item[0].id == record_id),
                None,
            )
            if not selected:
                return no_store((jsonify({"error": "विद्यार्थी सापडला नाही."}), 404))
            record, students, teacher_name, roster_conflict, dept_label = selected
            student = next(
                (item for item in students
                 if isinstance(item, dict)
                 and item.get("_storage_index") == storage_index),
                None,
            )
            if student is None:
                return no_store((jsonify({"error": "विद्यार्थी सापडला नाही."}), 404))
            custom = student.get("custom_fields")
            custom_values = custom if isinstance(custom, dict) else {}
            fields = {
                label: first_value(student, keys) or first_value(custom_values, (label, *keys))
                for label, keys in PROFILE_FIELDS
            }
            fields["वर्ग"] = f"{record.standard or ''} {record.division or ''}".strip()
            fields["विभाग"] = dept_label
            fields["शैक्षणिक वर्ष"] = str(record.academic_year or "")
            custom_fields = []
            if isinstance(custom, dict):
                custom_fields = [
                    {"label": str(key), "value": (
                        json.dumps(value, ensure_ascii=False)
                        if isinstance(value, (dict, list)) else str(value)
                    )}
                    for key, value in custom.items()
                    if str(key).strip() and value is not None
                ]
            profile = {
                "name": fields.get("विद्यार्थ्याचे नाव (इंग्रजी)")
                        or fields.get("विद्यार्थ्याचे नाव (मराठी)") or "",
                "student_id": fields.get("विद्यार्थी ID / रोल नंबर", ""),
                "head_teacher": teacher_name,
                "academic_year": str(record.academic_year or ""),
                "department_code": str(record.department or ""),
                "department_name": dept_label,
                "standard": str(record.standard or ""),
                "division": str(record.division or ""),
                "roster_conflict": roster_conflict,
                "fields": [
                    {"label": label, "value": value}
                    for label, value in fields.items()
                ],
                "custom_fields": custom_fields,
                "academic_progress": _student_assessment_report(
                    record, students, student
                ),
                "teacher_assignments": _student_teacher_assignments(record),
            }
            return no_store(jsonify({"student": profile}))
        except Exception:
            return no_store((jsonify({"error": "विद्यार्थ्याची माहिती वाचता आली नाही."}), 500))

    def _hello_name_tokens(student):
        names = " ".join(str(student.get(key) or "") for key in (
            "_english_display_name", "english_name",
            "_marathi_display_name", "marathi_name",
        ))
        return {_phonetic_token(t) for t in _normalize(names).split() if len(t) >= 3}

    def _hello_ids(student):
        return {
            str(student.get(key)).strip() for key in ("gr_no", "student_id")
            if str(student.get(key) or "").strip() not in ("", "0", "None")
        }

    def _hello_resolve_duplicate_copies(items, hello_models):
        """One student found in duplicate uploads of the SAME class/year.

        Marks are linked by the student's full name, so when every copy names
        the same student and yields the identical exam report, any copy gives
        the same verified answer. Returns the resolved item, else None.
        """
        if not items:
            return None
        class_keys = {
            (str(i["record"].department or "").upper(), str(i["record"].academic_year or ""),
             str(i["record"].standard or ""), str(i["record"].division or ""))
            for i in items
        }
        if len(class_keys) != 1:
            return None
        shared_names = set.intersection(*(_student_name_keys(i["student"]) for i in items))
        if not shared_names:
            return None
        reports = []
        for item in items:
            try:
                report = _student_assessment_report(
                    item["record"], item["students"], item["student"],
                    active_models=hello_models,
                )
            except Exception:
                return None
            reports.append(json.dumps(report, sort_keys=True, ensure_ascii=False, default=str))
        if len(set(reports)) != 1:
            return None
        chosen = max(items, key=lambda i: i["record"].id or 0)
        # Profile values that differ between copies (e.g. roll number) are
        # not verified, so they are left out of the answer.
        public_student = {
            key: value for key, value in chosen["student"].items()
            if key.startswith("_") or all(
                i["student"].get(key) == value for i in items)
        }
        return dict(
            chosen, student=public_student, report_student=chosen["student"],
            roster_conflict=False, duplicate_resolved=True,
            copy_ids={(i["record"].id, i["student"].get("_storage_index")) for i in items},
        )

    def _hello_collapse_conflicts(matches, hello_models):
        """Collapse verified duplicate-copy matches; keep the rest unchanged."""
        groups = defaultdict(list)
        others = []
        for item in matches:
            if item.get("roster_conflict"):
                record = item["record"]
                groups[(str(record.department or "").upper(), str(record.academic_year or ""),
                        str(record.standard or ""), str(record.division or ""))].append(item)
            else:
                others.append(item)
        result = list(others)
        for items in groups.values():
            resolved = _hello_resolve_duplicate_copies(items, hello_models)
            if resolved is not None:
                resolved["match_type"] = (
                    "exact" if any(i.get("match_type") == "exact" for i in items)
                    else items[0].get("match_type"))
                resolved["match_score"] = max(
                    (i.get("match_score", 0) for i in items), default=0)
                result.append(resolved)
            else:
                result.extend(items)
        return result

    def _hello_same_student(original_record, original, candidate_rosters):
        """Rows of the same student (same department, id + name or full name)."""
        original_ids = _hello_ids(original)
        original_names = _hello_name_tokens(original)
        found = []
        for record, students, *_rest in candidate_rosters:
            if str(record.department or "") != str(original_record.department or ""):
                continue
            for student in students:
                if not isinstance(student, dict) or student is original:
                    continue
                shared_names = len(original_names & _hello_name_tokens(student))
                same_id = bool(original_ids & _hello_ids(student))
                if (same_id and shared_names >= 1) or (
                        shared_names >= 2 and shared_names >= len(original_names) - 1):
                    found.append((record, student))
        return found

    def _hello_same_student_in_year(record_id, storage_index, year_rosters, hello_models):
        """(record_id, storage_index) of this student in another year's rosters."""
        for record, students, *_rest in authorized_rosters(None, active_models=hello_models)[0]:
            if record.id != record_id:
                continue
            original = next((
                s for s in students
                if isinstance(s, dict) and s.get("_storage_index") == storage_index
            ), None)
            if original is None:
                return None
            found = {
                (row.id, student.get("_storage_index"))
                for row, student in _hello_same_student(record, original, year_rosters)
            }
            return found.pop() if len(found) == 1 else None
        return None

    def _hello_student_gender(record, student, hello_models):
        """Gender from this row, else from the same student's other-year rows."""
        gender = _hello_gender(student)
        if gender:
            return gender
        try:
            others = _hello_same_student(
                record, student, authorized_rosters(None, active_models=hello_models)[0]
            )
        except Exception:
            return ""
        genders = {_hello_gender(other) for _row, other in others} - {""}
        return genders.pop() if len(genders) == 1 else ""

    @bp.post("/api/hello/understand")
    def hello_understand():
        """AI interpretation of one spoken utterance (no student data is sent)."""
        from hello_ai import understand_utterance
        ip_address = request.remote_addr or "unknown"
        if hello_chat_limited(f"ai:{ip_address}"):
            return no_store((jsonify({"error": "rate_limited"}), 429))
        payload = request.get_json(silent=True) or {}
        utterance = str(payload.get("utterance") or "").strip()
        if len(utterance) < 1 or len(utterance) > 400:
            return no_store((jsonify({"error": "invalid"}), 400))
        context = payload.get("context") if isinstance(payload.get("context"), dict) else {}
        context = dict(context, current_year=str(cur_report_year()))
        result = understand_utterance(utterance, context)
        if result is None:
            return no_store(jsonify({"available": False}))
        return no_store(jsonify(dict(result, available=True)))

    @bp.post("/api/hello/chat")
    def hello_chat():
        ip_address = request.remote_addr or "unknown"
        if hello_chat_limited(ip_address):
            return no_store((jsonify({
                "error": "खूप प्रश्न आले. थोड्या वेळाने पुन्हा प्रयत्न करा."
            }), 429))

        payload = request.get_json(silent=True) or {}
        response_language = str(payload.get("language") or "mr").strip().lower()
        if response_language not in ("mr", "hi", "en"):
            response_language = "mr"
        question = str(payload.get("question") or "").strip()
        if len(question) < 2 or len(question) > 400:
            return no_store((jsonify({
                "error": (
                    "Please enter a question between 2 and 400 characters."
                    if response_language == "en"
                    else "कृपया 2 ते 400 अक्षरांतील प्रश्न विचारा."
                )
            }), 400))

        requested_year = _hello_requested_year(question, cur_report_year())
        selected_year = requested_year or "ALL"
        if requested_year and requested_year not in report_years:
            return no_store(jsonify({
                "status": "no_data_year",
                "academic_year": requested_year,
            }))

        normalized_question = _normalize(question)
        asked_for_phone = any(term in normalized_question for term in (
            "मोबाइल", "मोबाईल", "फोन", "phone", "mobile", "number",
            "नंबर", "contact", "संपर्क",
        ))
        if any(term in normalized_question for term in (
                "गुण", "marks", "mark", "score", "प्रगती", "निकाल", "रिझल्ट",
                "परीक्षा", "अंक", "अंकतालिका", "परिणाम", "प्रगति", "मार्क्स", "मार्क",
                "academic", "progress", "result", "gun")):
            intent = "marks"
        elif asked_for_phone and any(term in normalized_question for term in (
                "शिक्षक", "शिक्षिका", "अध्यापक", "teacher",
                "सर", "मॅडम", "सरांचा", "सरांचे", "sir", "madam",
        )):
            intent = "teacher_contact"
        elif any(term in normalized_question for term in (
                "वेळापत्रक", "तासिका", "तास", "period", "पीरियड",
                "timetable", "schedule", "समय सारणी", "कालखंड",
                "subject teacher", "विषय शिक्षक", "वर्गातील शिक्षक")):
            intent = "timetable"
        elif any(term in normalized_question for term in (
                "शिक्षक", "शिक्षिका", "अध्यापक", "teacher",
                "सर", "मॅडम", "सरांचा", "सरांचे", "sir", "madam",
        )) and any(term in normalized_question for term in (
                "वर्ग", "वर्गावर", "वर्गात", "कक्षा", "class", "शिकव", "असाइन", "assigned",
        )):
            intent = "teacher_schedule"
        else:
            intent = "profile"

        def run_query(hello_models):
            department_hint, name_question = _hello_department_hint(
                question, hello_models
            )
            source_question = str(payload.get("source_question") or "")[:400]
            source_department_hint, source_name_question = _hello_department_hint(
                source_question, hello_models
            )
            department_hint = source_department_hint or department_hint
            class_hint, division_hint, name_question = _hello_class_and_division_hint(
                name_question
            )
            source_class_hint, source_division_hint, _ = _hello_class_and_division_hint(
                source_name_question
            )
            class_hint = source_class_hint or class_hint
            division_hint = source_division_hint or division_hint
            rosters_cache = {}

            def get_rosters():
                if "rows" not in rosters_cache:
                    rosters_cache["rows"], _warnings = authorized_rosters(
                        None if selected_year == "ALL" else selected_year,
                        active_models=hello_models,
                    )
                return rosters_cache["rows"]

            def teacher_lookup(relaxed=False):
                schedule_year = (
                    selected_year if selected_year != "ALL"
                    else str(cur_report_year())
                )
                hello_schedule_model = hello_models.get("TeacherScheduleUpload")
                schedule_query = (
                    hello_schedule_model.query.execution_options(
                        include_all_years=True
                    ).filter_by(academic_year=schedule_year)
                    if hello_schedule_model is not None else None
                )
                if schedule_query is not None and department_hint:
                    schedule_query = schedule_query.filter_by(
                        department=department_hint
                    )
                uploads = schedule_query.all() if schedule_query is not None else []
                if uploads:
                    latest_by_department = {}
                    for upload in uploads:
                        department_code = str(upload.department or "").upper()
                        current = latest_by_department.get(department_code)
                        if current is None or (
                            int(upload.version or 0), int(upload.id or 0)
                        ) > (int(current.version or 0), int(current.id or 0)):
                            latest_by_department[department_code] = upload
                    department_labels = department_names(hello_models)
                    teacher_rows = []
                    raw_rows_by_teacher = {}
                    dept_code_by_teacher = {}
                    all_rows_by_dept = {}
                    expanded_q_tokens = _expand_voice_tokens(name_question)
                    phonetic_q_tokens = {_phonetic_token(tok) for tok in expanded_q_tokens}
                    generic_teacher_terms = {
                        "teacher", "शिक्षक", "शिक्षिका", "सर", "मॅडम",
                        "श्री", "श्रीमती", "mr", "mrs", "ms", "sir", "madam",
                    }
                    include_teacher_mobile = (
                        intent == "teacher_contact" or asked_for_phone
                    )
                    for department_code, upload in latest_by_department.items():
                        try:
                            rows = json.loads(upload.rows_json or "[]")
                        except (TypeError, ValueError, json.JSONDecodeError):
                            continue
                        if not isinstance(rows, list):
                            continue
                        all_rows_by_dept[department_code] = [
                            r for r in rows if isinstance(r, dict)
                        ]
                        for row in rows:
                            if not isinstance(row, dict):
                                continue
                            teacher_name = str(row.get("teacher_name") or "").strip()
                            name_tokens = (
                                set(_normalize(teacher_name).split())
                                - generic_teacher_terms
                            )
                            if not teacher_name or not name_tokens:
                                continue
                            matched_count = 0
                            for n_tok in name_tokens:
                                pn = _phonetic_token(n_tok)
                                n_is_dev = _has_devanagari(n_tok)
                                cn = _cross_script_key(n_tok) if not any(ch.isdigit() for ch in n_tok) else ""
                                if pn in phonetic_q_tokens or any(
                                    len(pn) >= 3 and len(pq) >= 3 and _one_edit_apart(pn, pq)
                                    for pq in phonetic_q_tokens
                                ) or (
                                    len(cn) >= 2 and any(
                                        _has_devanagari(qt) != n_is_dev
                                        and not any(ch.isdigit() for ch in qt)
                                        and (
                                            _cross_script_key(qt) == cn
                                            or (
                                                len(cn) >= 4
                                                and len(_cross_script_key(qt)) >= 4
                                                and _one_edit_apart(cn, _cross_script_key(qt))
                                            )
                                        )
                                        for qt in expanded_q_tokens
                                    )
                                ):
                                    matched_count += 1
                            required_matches = min(2, len(name_tokens))
                            if (relaxed and matched_count == 1
                                    and any(len(tok) >= 4 for tok in name_tokens)):
                                required_matches = 1
                            if matched_count < required_matches:
                                continue
                            teacher_row = {
                                "teacher_name": teacher_name,
                                "department_code": department_code,
                                "department_name": department_labels.get(
                                    department_code, department_code
                                ),
                                "class_name": str(row.get("class_name") or ""),
                                "division": str(row.get("division") or ""),
                                "subject": str(row.get("subject") or ""),
                                "class_timing": str(row.get("class_timing") or ""),
                                "weekly_schedule": [
                                    {"day": day, "periods": str(row.get(key) or "")}
                                    for key, day in (
                                        ("monday", "सोमवार"), ("tuesday", "मंगळवार"),
                                        ("wednesday", "बुधवार"), ("thursday", "गुरुवार"),
                                        ("friday", "शुक्रवार"), ("saturday", "शनिवार"),
                                    )
                                    if str(row.get(key) or "").strip()
                                ],
                            }
                            if include_teacher_mobile:
                                teacher_row["mobile_number"] = str(
                                    row.get("mobile_number") or ""
                                )
                            teacher_row["_score"] = matched_count
                            teacher_rows.append(teacher_row)
                            teacher_key_pair = (
                                _normalize(teacher_name),
                                _normalize(teacher_row["department_name"]),
                            )
                            raw_rows_by_teacher.setdefault(
                                teacher_key_pair,
                                [],
                            ).append(row)
                            dept_code_by_teacher[teacher_key_pair] = department_code
                    if teacher_rows:
                        best_score = max(row["_score"] for row in teacher_rows)
                        teacher_rows = [
                            row for row in teacher_rows if row["_score"] == best_score
                        ]
                        for row in teacher_rows:
                            row.pop("_score", None)
                    teachers = {
                        (
                            _normalize(row["teacher_name"]),
                            _normalize(row["department_name"]),
                        )
                        for row in teacher_rows
                    }
                    if len(teachers) == 1:
                        only_teacher = next(iter(teachers))
                        dept_code = dept_code_by_teacher.get(only_teacher, "")
                        now_ist = hello_now()
                        active_subs = []
                        sub_model = hello_models.get("TeacherSubstitution")
                        if sub_model is not None and dept_code:
                            try:
                                from datetime import timedelta
                                today_dt = now_ist.date()
                                tomorrow_dt = today_dt + timedelta(days=1)
                                active_subs = [
                                    sub for sub in sub_model.query.execution_options(
                                        include_all_years=True
                                    ).filter_by(
                                        department=dept_code,
                                        academic_year=schedule_year,
                                        is_active=True,
                                    ).all()
                                    if sub.start_date <= tomorrow_dt and sub.end_date >= today_dt
                                ]
                            except Exception:
                                active_subs = []
                        return no_store(jsonify({
                            "status": "teacher",
                            "academic_year": schedule_year,
                            "assignments": teacher_rows[:30],
                            "schedule_status": _teacher_schedule_status(
                                raw_rows_by_teacher.get(only_teacher, []),
                                now_ist,
                                teacher_name=teacher_rows[0]["teacher_name"],
                                substitutions=active_subs,
                                all_department_rows=all_rows_by_dept.get(dept_code, []),
                            ),
                        }))
                    if len(teachers) > 1:
                        return no_store(jsonify({
                            "status": "teacher_ambiguous",
                            "teachers": [
                                {
                                    "teacher_name": name,
                                    "department_name": department,
                                }
                                for name, department in sorted(teachers)
                            ],
                        }))

                # Fallback for schools without an uploaded timetable (e.g. JBS,
                # MES, SCSSV, IZEST): look up active class teachers from TeacherLogin.
                hello_teacher_model = hello_models.get("TeacherLogin")
                if hello_teacher_model is not None:
                    try:
                        login_teachers = hello_teacher_model.query.filter_by(
                            is_active=True
                        ).all()
                    except Exception:
                        login_teachers = []
                    if department_hint:
                        login_teachers = [
                            t for t in login_teachers
                            if str(getattr(t, "department", "") or "").upper() == department_hint
                        ]
                    if login_teachers:
                        department_labels = department_names(hello_models)
                        expanded_q_tokens = _expand_voice_tokens(name_question)
                        phonetic_q_tokens = {
                            _phonetic_token(tok) for tok in expanded_q_tokens
                        }
                        generic_teacher_terms = {
                            "teacher", "शिक्षक", "शिक्षिका", "सर", "मॅडम",
                            "श्री", "श्रीमती", "सौ", "mr", "mrs", "ms", "sir", "madam",
                        }
                        matched_login_rows = []
                        for teacher in login_teachers:
                            teacher_name = str(getattr(teacher, "name", "") or "").strip()
                            if not teacher_name:
                                continue
                            name_tokens = (
                                set(_normalize(teacher_name).split())
                                - generic_teacher_terms
                            )
                            if not name_tokens:
                                continue
                            matched_count = 0
                            for n_tok in name_tokens:
                                pn = _phonetic_token(n_tok)
                                n_is_dev = _has_devanagari(n_tok)
                                cn = _cross_script_key(n_tok) if not any(ch.isdigit() for ch in n_tok) else ""
                                if pn in phonetic_q_tokens or any(
                                    len(pn) >= 3 and len(pq) >= 3 and _one_edit_apart(pn, pq)
                                    for pq in phonetic_q_tokens
                                ) or (
                                    len(cn) >= 2 and any(
                                        _has_devanagari(qt) != n_is_dev
                                        and not any(ch.isdigit() for ch in qt)
                                        and (
                                            _cross_script_key(qt) == cn
                                            or (
                                                len(cn) >= 4
                                                and len(_cross_script_key(qt)) >= 4
                                                and _one_edit_apart(cn, _cross_script_key(qt))
                                            )
                                        )
                                        for qt in expanded_q_tokens
                                    )
                                ):
                                    matched_count += 1
                            required_matches = min(2, len(name_tokens))
                            if (relaxed and matched_count == 1
                                    and any(len(tok) >= 4 for tok in name_tokens)):
                                required_matches = 1
                            if matched_count < required_matches:
                                continue
                            dept_code = str(getattr(teacher, "department", "") or "").upper()
                            assigned = str(getattr(teacher, "class_assigned", "") or "").strip()
                            parts = assigned.split()
                            std_part = parts[0] if parts else assigned
                            div_part = " ".join(parts[1:]) if len(parts) > 1 else ""
                            matched_login_rows.append({
                                "teacher_name": teacher_name,
                                "department_code": dept_code,
                                "department_name": department_labels.get(
                                    dept_code, dept_code
                                ),
                                "class_name": std_part,
                                "division": div_part,
                                "subject": "वर्गशिक्षक",
                                "class_timing": "",
                                "weekly_schedule": [],
                                "_score": matched_count,
                            })
                        if matched_login_rows:
                            best_score = max(row["_score"] for row in matched_login_rows)
                            matched_login_rows = [
                                row for row in matched_login_rows
                                if row["_score"] == best_score
                            ]
                            for row in matched_login_rows:
                                row.pop("_score", None)
                            unique_login_teachers = {
                                (
                                    _normalize(row["teacher_name"]),
                                    _normalize(row["department_name"]),
                                )
                                for row in matched_login_rows
                            }
                            if len(unique_login_teachers) == 1:
                                return no_store(jsonify({
                                    "status": "teacher",
                                    "academic_year": schedule_year,
                                    "assignments": matched_login_rows[:30],
                                    "schedule_status": None,
                                    "source": "class_teacher",
                                }))
                            if len(unique_login_teachers) > 1:
                                return no_store(jsonify({
                                    "status": "teacher_ambiguous",
                                    "teachers": [
                                        {
                                            "teacher_name": name,
                                            "department_name": department,
                                        }
                                        for name, department in sorted(unique_login_teachers)
                                    ],
                                }))
                return None

            question_words = set(normalized_question.split())
            honorific_tokens = {
                "सर", "सरांचा", "सरांचे", "सरांची", "सरांना", "सरांच्या",
                "मॅडम", "मॅडमचा", "मॅडमचे", "मॅडमची", "मॅडमना", "मॅडमच्या",
                "sir", "madam",
            }
            teacher_role_tokens = {
                "शिक्षक", "शिक्षिका", "शिक्षकांचा", "शिक्षकांचे", "शिक्षकांची",
                "शिक्षकांना", "शिक्षकांच्या", "अध्यापक", "teacher",
            }
            asks_student_teacher = any(phrase in normalized_question for phrase in (
                "विषय शिक्षक", "वर्गशिक्षक", "वर्ग शिक्षक",
                "subject teacher", "class teacher", "कक्षा शिक्षक",
            ))
            asks_meeting = any(term in normalized_question for term in (
                "भेट", "मिल", "meet",
            ))
            if payload.get("record_id") is None:
                if honorific_tokens & question_words:
                    early_teacher = teacher_lookup(relaxed=True)
                    if early_teacher is not None:
                        return early_teacher
                elif not asks_student_teacher and (
                    (teacher_role_tokens & question_words) or asks_meeting
                ):
                    early_teacher = teacher_lookup(
                        relaxed=bool(teacher_role_tokens & question_words)
                    )
                    if early_teacher is not None:
                        return early_teacher

            matches = []
            try:
                requested_record_id = int(payload.get("record_id"))
                requested_storage_index = int(payload.get("storage_index"))
            except (TypeError, ValueError):
                requested_record_id = requested_storage_index = None
            try:
                context_record_id = int(payload.get("context_record_id"))
                context_storage_index = int(payload.get("context_storage_index"))
            except (TypeError, ValueError):
                context_record_id = context_storage_index = None
            follow_up = bool(payload.get("follow_up")) and (
                requested_record_id is not None
                and requested_storage_index is not None
            )
            rosters = get_rosters()
            for record, students, teacher_name, roster_conflict, dept_label in (
                    [] if follow_up else rosters):
                if (department_hint
                        and str(record.department or "").upper() != department_hint):
                    continue
                for student in students:
                    if not isinstance(student, dict):
                        continue
                    match_type, match_score = _hello_name_match_detail(
                        student, name_question
                    )
                    if not match_type:
                        continue
                    display_name = (
                        student.get("_english_display_name")
                        or student.get("_marathi_display_name")
                        or student.get("_report_name")
                        or first_value(student, (
                            "english_name", "marathi_name", "name", "student_name"
                        ))
                        or "नाव उपलब्ध नाही"
                    )
                    matches.append({
                        "record": record,
                        "students": students,
                        "student": student,
                        "teacher_name": teacher_name,
                        "roster_conflict": roster_conflict,
                        "department_name": dept_label,
                        "name": str(display_name),
                        "match_type": match_type,
                        "match_score": match_score,
                    })

            anchor_record_id = requested_record_id or context_record_id
            anchor_storage_index = (
                requested_storage_index
                if requested_record_id is not None else context_storage_index
            )
            if (not matches and requested_year
                    and anchor_record_id is not None
                    and anchor_storage_index is not None) and not any(
                    record.id == anchor_record_id for record, *_rest in rosters):
                # The conversation's student was asked about another academic
                # year: find the same student in that year's rosters and never
                # reuse this year's data.
                same_student = _hello_same_student_in_year(
                    anchor_record_id, anchor_storage_index,
                    rosters, hello_models,
                )
                if same_student is None:
                    return no_store(jsonify({
                        "status": "no_data_year",
                        "academic_year": requested_year,
                    }))
                requested_record_id, requested_storage_index = same_student
                payload["record_id"] = requested_record_id
                payload["storage_index"] = requested_storage_index
            matches = _hello_collapse_conflicts(matches, hello_models)
            explicitly_selected = []
            if requested_record_id is not None and requested_storage_index is not None:
                explicitly_selected = [
                    item for item in matches
                    if (item["record"].id == requested_record_id
                        and item["student"].get("_storage_index") == requested_storage_index)
                    or (requested_record_id, requested_storage_index) in item.get("copy_ids", ())
                ]
                if explicitly_selected:
                    matches = explicitly_selected

            if not explicitly_selected and class_hint and matches:
                class_norm = _normalize(class_hint)
                class_matches = [
                    item for item in matches
                    if _normalize(item["record"].standard) == class_norm
                ]
                if class_matches:
                    matches = class_matches

            if not explicitly_selected and division_hint and matches:
                div_matches = [
                    item for item in matches
                    if _hello_en_division(item["record"].division).upper() == division_hint
                ]
                if div_matches:
                    matches = div_matches

            if not explicitly_selected and len(matches) > 1:
                best_score = max(
                    (item.get("match_score", 0) for item in matches), default=0
                )
                if best_score >= 2:
                    matches = [
                        item for item in matches
                        if item.get("match_score", 0) == best_score
                    ]

            if selected_year == "ALL" and not explicitly_selected and matches:
                current_year = str(cur_report_year())
                current_year_matches = [
                    item for item in matches
                    if str(item["record"].academic_year or "") == current_year
                ]
                if current_year_matches:
                    matches = current_year_matches

            if not explicitly_selected and len(matches) > 1:
                exact_matches = [
                    item for item in matches if item.get("match_type") == "exact"
                ]
                if exact_matches:
                    matches = exact_matches

            selected = None
            if matches:
                if any(item["roster_conflict"] for item in matches):
                    return no_store(jsonify({
                        "status": "conflict",
                        "message": "या वर्गाच्या नोंदींमध्ये विसंगती आहे. खात्री होईपर्यंत माहिती दाखवत नाही.",
                    }))
                if len(matches) > 1:
                    candidates = []
                    for item in matches[:8]:
                        record = item["record"]
                        candidates.append({
                            "record_id": record.id,
                            "storage_index": item["student"].get("_storage_index"),
                            "name": item["name"],
                            "spoken_name": _hello_spoken_name(item["student"], item["name"]),
                            "gender": _hello_student_gender(item["record"], item["student"], hello_models),
                            "department_code": str(record.department or "").upper(),
                            "department_name": item["department_name"],
                            "standard": str(record.standard or ""),
                            "division": str(record.division or ""),
                            "academic_year": str(record.academic_year or ""),
                        })
                    return no_store(jsonify({
                        "status": "ambiguous",
                        "matches": candidates,
                    }))
                if (not explicitly_selected and any(
                        item["match_type"] == "similar_name" for item in matches)):
                    item = matches[0]
                    record = item["record"]
                    return no_store(jsonify({
                        "status": "similar_name",
                        "matches": [{
                            "record_id": record.id,
                            "storage_index": item["student"].get("_storage_index"),
                            "name": item["name"],
                            "spoken_name": _hello_spoken_name(item["student"], item["name"]),
                            "gender": _hello_student_gender(item["record"], item["student"], hello_models),
                            "department_code": str(record.department or "").upper(),
                            "department_name": item["department_name"],
                            "standard": str(record.standard or ""),
                            "division": str(record.division or ""),
                            "academic_year": str(record.academic_year or ""),
                        }],
                    }))
                selected = matches[0]
            else:
                try:
                    record_id = int(payload.get("record_id"))
                    storage_index = int(payload.get("storage_index"))
                except (TypeError, ValueError):
                    record_id = storage_index = None
                if record_id is None:
                    record_id = context_record_id
                    storage_index = context_storage_index
                if record_id is not None and storage_index is not None:
                    selected = next((
                        {
                            "record": record,
                            "students": students,
                            "student": student,
                            "teacher_name": teacher_name,
                            "roster_conflict": roster_conflict,
                            "department_name": dept_label,
                            "name": (
                                student.get("_english_display_name")
                                or student.get("_marathi_display_name")
                                or student.get("_report_name")
                                or first_value(student, (
                                    "english_name", "marathi_name", "name",
                                    "student_name",
                                ))
                                or "नाव उपलब्ध नाही"
                            ),
                        }
                        for record, students, teacher_name, roster_conflict, dept_label
                        in rosters
                        if record.id == record_id
                        for student in students
                        if isinstance(student, dict)
                        and student.get("_storage_index") == storage_index
                    ), None)
                    if selected and selected["roster_conflict"]:
                        # Same student in the class's other duplicate copies.
                        selected_names = _student_name_keys(selected["student"])
                        copies = [
                            {
                                "record": record, "students": students, "student": student,
                                "teacher_name": teacher_name, "roster_conflict": True,
                                "department_name": dept_label, "name": selected["name"],
                            }
                            for record, students, teacher_name, roster_conflict, dept_label in rosters
                            if roster_conflict
                            and (str(record.department or "").upper(), record.academic_year,
                                 record.standard, record.division)
                            == (str(selected["record"].department or "").upper(),
                                selected["record"].academic_year,
                                selected["record"].standard, selected["record"].division)
                            for student in students
                            if isinstance(student, dict)
                            and selected_names & _student_name_keys(student)
                        ]
                        resolved = _hello_resolve_duplicate_copies(copies, hello_models)
                        if resolved is not None:
                            selected = resolved
                    if selected and selected["roster_conflict"]:
                        return no_store(jsonify({
                            "status": "conflict",
                            "message": "या वर्गाच्या नोंदींमध्ये विसंगती आहे. खात्री होईपर्यंत माहिती दाखवत नाही.",
                        }))

            if selected:
                record = selected["record"]
                student = selected["student"]
                custom = student.get("custom_fields")
                custom_values = custom if isinstance(custom, dict) else {}
                fields = []
                for label, keys in PROFILE_FIELDS:
                    if _hello_is_private_field(label):
                        continue
                    value = first_value(student, keys) or first_value(
                        custom_values, (label, *keys)
                    )
                    if value:
                        fields.append({"label": label, "value": value})
                hostel_residence = _hello_hostel_match(
                    record, student, active_models=hello_models
                ) or first_value(student, (
                    "hostel", "hostel_name", "वसतिगृह", "वसतीगृह",
                ))
                if hostel_residence and not any(
                        _normalize(field["label"]) == _normalize("वसतिगृह")
                        for field in fields):
                    fields.append({
                        "label": "वसतिगृह",
                        "value": str(hostel_residence),
                    })
                skill_names = _hello_skill_names(
                    record, selected["students"], student,
                    active_models=hello_models,
                )
                if skill_names:
                    fields.append({
                        "label": "नोंदणीकृत कौशल्य",
                        "value": ", ".join(skill_names),
                    })
                custom_fields = []
                if isinstance(custom, dict):
                    custom_fields = [
                        {
                            "label": str(key),
                            "value": (
                                json.dumps(value, ensure_ascii=False)
                                if isinstance(value, (dict, list)) else str(value)
                            ),
                        }
                        for key, value in custom.items()
                        if str(key).strip() and value is not None
                        and not _hello_is_private_field(key)
                    ]
                assignments = _student_teacher_assignments(
                    record, active_models=hello_models
                )
                public_assignments = []
                for assignment in assignments:
                    public_assignment = {
                        key: value for key, value in assignment.items()
                        if key != "mobile_number"
                    }
                    if intent == "teacher_contact":
                        public_assignment["teacher_mobile"] = assignment.get(
                            "mobile_number", ""
                        )
                    public_assignments.append(public_assignment)
                return no_store(jsonify({
                    "status": "student",
                    "intent": intent,
                    "student": {
                        "record_id": record.id,
                        "storage_index": student.get("_storage_index"),
                        "name": str(selected["name"]),
                        "spoken_name": _hello_spoken_name(student, selected["name"]),
                        "gender": _hello_student_gender(record, student, hello_models),
                        "student_id": first_value(student, (
                            "student_id", "gr_no", "admission_number",
                            "roll_no", "roll_number",
                        )),
                        "department_code": str(record.department or ""),
                        "department_name": selected["department_name"],
                        "academic_year": str(record.academic_year or ""),
                        "standard": str(record.standard or ""),
                        "division": str(record.division or ""),
                        "hostel_residence": str(hostel_residence or ""),
                        "skill_names": skill_names,
                        "head_teacher": selected["teacher_name"],
                        "fields": fields if intent == "profile" else [],
                        "custom_fields": custom_fields if intent == "profile" else [],
                        "academic_progress": _student_assessment_report(
                            record, selected["students"],
                            selected.get("report_student", student),
                            active_models=hello_models,
                        ),
                        "teacher_assignments": public_assignments,
                    },
                }))

            teacher_response = teacher_lookup()
            if teacher_response is None and (
                asks_meeting or (teacher_role_tokens & question_words)
            ):
                teacher_response = teacher_lookup(relaxed=True)
            if teacher_response is not None:
                return teacher_response

            if requested_year and not follow_up:
                # Say "that year's data is not available" only when the name
                # exists in some other year; otherwise the name was not found.
                known_elsewhere = any(
                    _hello_name_match(student, name_question)
                    for _record, students, *_rest in authorized_rosters(
                        None, active_models=hello_models)[0]
                    for student in students if isinstance(student, dict)
                    if not department_hint or str(
                        _record.department or ""
                    ).upper() == department_hint
                )
                if not known_elsewhere:
                    return no_store(jsonify({
                        "status": "not_found",
                        "academic_year": selected_year,
                    }))
            return no_store(jsonify({
                "status": "no_data_year" if requested_year else "not_found",
                "academic_year": selected_year,
            }))

        def finalize_hello_response(body, hello_models):
            if response_language == "en":
                _localize_hello_payload_en(body, department_names_en(hello_models))
            return no_store(jsonify(body))

        try:
            with _hello_read_models(models) as hello_models:
                response = run_query(hello_models)
                if response_language == "en" and hasattr(response, "get_json"):
                    body = response.get_json(silent=True)
                    if isinstance(body, dict):
                        _localize_hello_payload_en(body, department_names_en(hello_models))
                        return no_store(jsonify(body))
                return response
        except Exception:
            return no_store((jsonify({
                "error": (
                    "An error occurred while checking records. Please try again."
                    if response_language == "en"
                    else "माहिती तपासताना त्रुटी आली. कृपया पुन्हा प्रयत्न करा."
                )
            }), 500))

    app.register_blueprint(bp)
