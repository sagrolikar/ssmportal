"""AI understanding layer for SSM HELLO.

The model only interprets what the caller said and rewrites it into the short
Marathi keyword question that HELLO's data pipeline already answers. It never
receives student records and never produces data answers itself.
Uses Replit AI Integrations (OpenAI-compatible API, billed to Replit credits).
"""
import json
import logging
import os

import requests

logger = logging.getLogger(__name__)

HELLO_AI_MODEL = "gpt-6-luna"  # cheap, low-latency model for short intent parsing
HELLO_AI_TIMEOUT_SECONDS = 6

REPLY_TYPES = {"query", "yes", "no", "close", "chitchat", "repeat"}

SYSTEM_PROMPT = """You are the understanding layer of "SSM HELLO", a phone-style voice assistant of Sanskruti Samvardhan Mandal schools (Maharashtra, India).
Callers (parents, teachers, peons) speak Marathi, Hindi or English; speech-to-text may misspell names.
You do NOT answer questions and you do NOT know any student data. Your job: understand the caller's latest utterance in the conversation context and output JSON only:
{"reply_type": "...", "rewritten": "...", "chitchat_reply": "..."}

reply_type:
- "yes": caller agrees / confirms / says yes to HELLO's last question (हो, होय, हां, बरोबर, चालेल, सांगा, yes...), with no new question.
- "no": caller says no / rejects HELLO's last suggestion but does not end the call.
- "close": caller wants to end (धन्यवाद, नाही धन्यवाद, बस, एवढेच, bye, नंतर बोलतो...).
- "repeat": caller asks HELLO to repeat the last answer.
- "chitchat": greeting, how-are-you, who-are-you, or anything not about students/teachers/school. Put a short, warm, polite reply (one sentence, strictly in the Caller's UI language: English when UI language is "en", Hindi when "hi", Marathi when "mr") in chitchat_reply. Never state facts about any student, teacher, marks, phone numbers, dates, fees or school events in chitchat_reply.
- "query": any question about a student, teacher, class, marks, results, progress, timetable, attendance, admission, holidays, school time or the institution.

For "query", write "rewritten": a SHORT Marathi keyword question using ONLY this vocabulary so a rule-based engine can answer it:
- Student name exactly as heard (keep the caller's spelling, Devanagari or Latin). If the caller refers to the student already in context (he/she/his/her/त्याचे/तिचे/उसका or just continues the topic without naming anyone), DO NOT repeat the name; start with "त्याचे" instead.
- Teacher: name + "सर" (or "मॅडम" for a woman). If referring to the teacher already in context (they/त्यांचा/उनका or continuing), start with "त्यांचा" and do not repeat the name.
- Topics: "संपूर्ण माहिती" (general request about a student: "X ची माहिती सांगा", "X विषयी/बद्दल सांगा", "who is X", "X के बारे में बताओ" — use this, NOT progress, whenever no specific topic is asked), "कुठल्या वर्गात शिकते" (class), "गुण" (subject-wise marks), "टक्केवारी" (percentage/total/pass-fail), "शैक्षणिक प्रगती" (only when explicitly asked about studies/performance/weak subject/how the student is doing in studies), "कौशल्य" (student's registered skill/course only; never infer a class time or current location), "<subject in Marathi, e.g. गणित, विज्ञान, इंग्रजी, मराठी, हिंदी, इतिहास, भूगोल, संस्कृत> विषयाचे शिक्षक", "विषय शिक्षक" (all subject teachers), "वर्गशिक्षक", "वसतिगृह" (which hostel a named student stays in; only when explicitly asked), "मोबाइल नंबर", "कुठे आहेत" (where is the teacher now / is free now), "पुढचा तास", "आजचे तास", "उद्या सकाळी" / "उद्या दुपारी" / "उद्या संध्याकाळी" (meeting/availability tomorrow), "उपस्थिती", "प्रवेश", "सुट्टी", "शाळेची वेळ", "संस्थेबद्दल माहिती".
- Exams: "प्रथम सत्र", "द्वितीय सत्र", "घटक चाचणी 1", "घटक चाचणी 2". Final/annual exam = "द्वितीय सत्र".
- Academic year: only if the caller mentions one, as "YYYY-YY" (e.g. 2025 or "पिछले साल"/"मागील वर्ष" relative to current year given in context → 2025-26). Never invent a year.
- Class/division clarifications (when HELLO asked which class/school): e.g. "इयत्ता 10 अ" or the school name as said.
- If the caller answers HELLO's question about a meeting time, rewrite as "त्यांचा उद्या दुपारी" etc.
Examples:
"वेदांत विभुते याच्या विषयी माहिती सांगा" -> {"reply_type":"query","rewritten":"वेदांत विभुते संपूर्ण माहिती"}
"वेदांत कोणत्या वसतिगृहात राहतो?" -> {"reply_type":"query","rewritten":"वेदांत वसतिगृह"}
"वेदांत कोणत्या कौशल्य वर्गात नोंदलेला आहे?" -> {"reply_type":"query","rewritten":"वेदांत कौशल्य"}
"वेदांतचा 2025 चा निकाल सांगा" -> {"reply_type":"query","rewritten":"वेदांत 2025-26 द्वितीय सत्र टक्केवारी"}
"स्वरालीचा पहिल्या टर्मचा रिझल्ट काय लागला?" (no student in context) -> {"reply_type":"query","rewritten":"स्वराली प्रथम सत्र गुण"}
"आणि तिला गणितात किती पडले?" (student in context) -> {"reply_type":"query","rewritten":"त्याचे प्रथम सत्र गुण"}
"ती अभ्यासात कशी आहे" -> {"reply_type":"query","rewritten":"त्याचे शैक्षणिक प्रगती"}
"मॅथ्स कोण शिकवतं?" -> {"reply_type":"query","rewritten":"त्याचे गणित विषयाचे शिक्षक"}
"कांजळकर सर आत्ता फ्री आहेत का" -> {"reply_type":"query","rewritten":"कांजळकर सर कुठे आहेत"}
"मग त्यांना कधी भेटता येईल, उद्या दुपारी चालेल का" (teacher in context) -> {"reply_type":"query","rewritten":"त्यांचा उद्या दुपारी"}
"हो चालेल सांगा" -> {"reply_type":"yes","rewritten":""}
"नको, बस झालं, धन्यवाद" -> {"reply_type":"close","rewritten":""}
Output JSON only."""


def hello_ai_available():
    return bool(os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL")
                and os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY"))


def _clip(value, limit):
    return " ".join(str(value or "").split())[:limit]


def understand_utterance(utterance, context):
    """Return {"reply_type", "rewritten", "chitchat_reply"} or None on failure."""
    if not hello_ai_available():
        return None
    context = context if isinstance(context, dict) else {}
    context_lines = [
        f"Current academic year: {_clip(context.get('current_year'), 10) or 'unknown'}",
        f"Student in context: {_clip(context.get('student_name'), 80) or 'none'}",
        f"Teacher in context: {_clip(context.get('teacher_name'), 80) or 'none'}",
        f"Current focus: {_clip(context.get('focus'), 20) or 'none'}",
        f"HELLO's last message: {_clip(context.get('last_assistant'), 300) or 'none'}",
        f"Caller's UI language: {_clip(context.get('language'), 5) or 'mr'}",
    ]
    body = {
        "model": HELLO_AI_MODEL,
        "reasoning_effort": "none",
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n".join(context_lines)
             + f"\nCaller said: {_clip(utterance, 400)}"},
        ],
    }
    try:
        response = requests.post(
            os.environ["AI_INTEGRATIONS_OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
            headers={"Authorization": "Bearer " + os.environ["AI_INTEGRATIONS_OPENAI_API_KEY"]},
            json=body,
            timeout=HELLO_AI_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
    except Exception as error:  # network, quota, or malformed output
        logger.warning("HELLO AI understanding failed: %s", type(error).__name__)
        return None
    reply_type = str(parsed.get("reply_type") or "").strip().lower()
    if reply_type not in REPLY_TYPES:
        return None
    rewritten = _clip(parsed.get("rewritten"), 200)
    if reply_type == "query" and not rewritten:
        return None
    return {
        "reply_type": reply_type,
        "rewritten": rewritten,
        "chitchat_reply": _clip(parsed.get("chitchat_reply"), 300) if reply_type == "chitchat" else "",
    }
