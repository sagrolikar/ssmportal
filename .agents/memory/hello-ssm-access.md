---
name: Hello SSM access scope
description: User-confirmed access, privacy, and voice-first rules for the HELLO SSM assistant.
---

HELLO SSM (/hello and /api/hello/chat) is a password-free, voice-first chatbot. The Student Information page (text search) keeps its own password gate unchanged.

**Why:** The user reversed the earlier shared-password choice: "hello ssm fakta vice chat bot ahe he lakshat theva ani passd mukta ahe". Voice should be the main, soft, conversational way to talk.

**How to apply:** Never add a password/OTP to HELLO. Because it is open, always strip private fields from HELLO replies: student mobile, parent/guardian mobile, Aadhaar, bank details, address, email. Teacher mobile is shown only when a teacher's number is asked for, from the current timetable.

When data is missing, HELLO says exactly "डेटा उपलब्ध नाही." — never "माहिती नाही".

**Why:** The user asked for this wording.

Voice transcription varies (ी/ि, ळ/ल, joined postpositions like "खासबागेचे"), so name matching must be phonetic and suffix-tolerant. When the question says सर/मॅडम, look for the teacher before students — teachers' children carry the same names.

**Why:** The user complained that answers appeared sometimes and not other times for the same spoken name.

Data sources are read-only: Student Information; the hostel roster only for a verified student's hostel name; and SCSHS skill registration labels only for a verified current-year student. Preview reads the live database read-only; production uses its own database. Do not modify records or other department tabs.

HELLO must talk like a call-centre conversation, following the user's demo script: answer only what was asked, in one or two sentences, then ask one follow-up question. Remember the student or teacher for later questions ("त्याचे", "त्यांचा"). For a close name, ask by voice "आपल्याला X ... म्हणायचे आहे का?" and accept हो/नाही. Never show buttons to select a student. The mic stays open after each answer and closes on "धन्यवाद", "नाही", or silence.

**Why:** The user said reading out all the information was wrong, and asked HELLO to ask "is this the student?" instead of making them select one.

Wording follows the student's gender (शिकतो/शिकते, याचे/हिचे, विद्यार्थी/विद्यार्थिनी). If the current-year row has no gender, use the same student's other-year rows. Unknown gender keeps the respectful plural. Names are spoken from the Devanagari Marathi name with an Indian voice (mr → hi → en-IN), never a US voice.

When a question names an academic year, answer only from that year. If the year or that year's row is missing, say "… या शैक्षणिक वर्षाचा डेटा उपलब्ध नाही". Never fall back to the current year's data.

**Why:** The user asked for 2025 results and got parts of 2026 data. They also complained that male and female students were described the same way.

The mic listens continuously and finishes only after about 1.8 seconds of silence, because short pauses were cutting the caller off mid-sentence.

The user approved AI understanding on 2026-12-11. Replit AI Integrations (OpenAI) only rewrites the caller's utterance into HELLO's Marathi keyword question, or classifies it as yes/no/close/chitchat. Only the utterance and the context names are sent. Records, marks and phones are never sent, and every answer still comes from portal data. If the AI fails, HELLO falls back to the rule-based path.

**Why:** The user said HELLO was not smart and could not think.

General student-information questions must start with a concise profile (school, class, roll number, hostel if recorded, and class teacher) before inviting a specific question. Do not infer that a broad request asks for marks or academic progress.

**Why:** The user requested this after HELLO answered a broad Vedant Vibhute information request with marks.

**How to apply:** Treat phrases like “X ची माहिती सांगा” as a profile request; only answer marks/progress when explicitly asked. Keep sensitive fields excluded.

For HELLO hostel answers, the separate HostelStudent roster is a secondary read-only source. Use it only after a unique name-token, department, academic-year, class, and division match; expose only the hostel name. Never return hostel fees, mobile, address, admission number, or other roster fields.

**Why:** The user asked HELLO to use the institution hostel roster, which also stores private and financial fields.

**How to apply:** Keep HELLO password-free but minimize this source to the exact hostel fact requested; do not expose a roster endpoint or reuse the tab password.

For HELLO skill answers, the SCSHS SkillStudent roster is only a source for static skill-registration labels. It has no academic-year field, so require the selected Student Information row to be SCSHS and current-year, then require a unique exact name-token/class/division match. Never use skill attendance or answer a student's time-specific class/location.

**Why:** The user approved adding only skill-registration information to HELLO; the skill tab also contains private fields and the bot remains password-free.

**How to apply:** Return only skill labels for the matched student. If matching or year scope is uncertain, say data is unavailable; never use the tab password.

HELLO must never call a school period “night.” The official schedule is a school-day timetable; show times from 4 PM onward as evening, and ignore class periods that start at or after 7 PM or end later than 7 PM.

**Why:** The user explicitly said schools do not have night classes and reported HELLO describing teacher periods as night.

**How to apply:** Keep this wording and after-hours validation in every HELLO timetable answer; never infer a night class from malformed uploaded timing data.

For a teacher meeting, ask for the requested day and time instead of reading the full timetable. At that time, report only the class covering that time, then ask whether the user wants timetable gaps; share gaps only on request and label them as timetable gaps, not confirmed appointments. Speak Marathi/Hindi times in words (for example, “दुपारी दोन वाजता”) so a clock numeral is not misread as night.

**Why:** The user said HELLO's full-day list takes too long and asked for a chosen-time lookup followed by an optional free-time answer. They also reported “दुपारी रात्री” in speech.

**How to apply:** Preserve the selected day/time across follow-ups, filter free gaps to after the requested or class-end time, and never claim actual appointment availability unless the school confirms it.

When a caller asks HELLO to pass a message to a teacher, state that sending messages is not currently available and that the feature will be available soon. Do not resume the teacher timetable or contact-number answer for this request.

**Why:** The user explicitly requested this response after HELLO misread a message request as a timetable question.

**How to apply:** Recognize Marathi/Hindi/English message and “निरोप” requests before teacher schedule intent routing; HELLO does not send messages.

When a caller names a school, scope HELLO's student or timetable search to that department and remove the school label before matching the person's name. Include commonly spoken full school names and inflected Marathi forms (for example, “Millennium English School,” “सैनिक शाळेची,” and “श्री छत्रपती शिवाजी जुनिअर बेसिक स्कूलचे”). Marathi inflections may attach directly to the final school-name word, so cover those forms too. HELLO may search across SCSHS, SCSSV, JBS, and MES when no school is named.

**Why:** Current-year student rosters exist in multiple school departments; treating a school name as a student's name token caused valid cross-school questions to appear missing.

**How to apply:** Keep every query read-only and department/year scoped. Strip the full school alias, including its inflected form, before matching the student's name; never use a school qualifier as evidence that a student name matched.

When the caller names a different student during an ongoing conversation, treat the previous student only as fallback context. Do not pin the new name search to the previous record/year; keep the current-year match preferred. Use the prior record as an explicit selection only for a pronoun follow-up or a confirmed student choice.

**Why:** HELLO returned a 2025-26 roster for a student who is in 8th E in 2026-27 because the previous conversation record overrode the new name search.

**How to apply:** Send prior student identifiers separately from explicit selection and use them only if the new query has no matching student.

In HELLO, display the SCSHS school name in Marathi as “श्री छत्रपती शिवाजी हायस्कूल व ज्युनिअर कॉलेज”; do not show the legacy Hindi spelling “छत्रपति”.

**Why:** The user asked for “छत्रपती” to appear correctly in the HELLO screen.

**How to apply:** Keep the spelling override local to HELLO; do not rewrite the shared department record or affect other school screens.

HELLO name matching must compare Devanagari queries against English-only FeeDesk student names (cross-script phonetic key) and prefer full-name matches over partial sibling matches.

**Why:** 2026-27 FeeDesk-synced rosters store names only in English while 2025-26 Excel rosters also had Devanagari names, so Marathi voice queries missed 2026-27 rows and fell back to 2025-26 or collided with siblings sharing surname and father's name.

**How to apply:** Apply cross-script phonetic matching only when the student has no tokens in the query's script so same-script spelling confirmation (`similar_name`) stays strict. In HELLO ranking, filter by spoken class hint and highest match score, then prefer the current academic year before preferring `exact` over `similar_name` (so a current-year Marathi spelling variant like मयांक/मयंक is not eclipsed by older-year English rows). For schools without an uploaded timetable (such as JBS), fall back to active `TeacherLogin` class-teacher assignments in read-only teacher lookups.
