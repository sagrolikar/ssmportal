"""Validation helpers for school descriptive-note settings and selections."""

import hashlib
import unicodedata

DESCRIPTIVE_NOTE_GROUPS = ('अ', 'ब', 'क', 'ड')
DESCRIPTIVE_NOTE_SUBJECTS = (
    'मराठी',
    'हिंदी / संस्कृत',
    'इंग्रजी',
    'गणित',
    'इतिहास / भूगोल / सामाजिक शास्त्र',
    'कला',
    'कार्यानुभव',
    'शा.शिक्षण',
    'परिसर अभ्यास / विज्ञान',
)


def normalize_descriptive_note_sentences(values):
    """Validate a list of up to five reusable sentences without truncation."""
    if not isinstance(values, list):
        raise ValueError('वाक्यांची यादी योग्य नाही.')
    sentences = []
    for value in values:
        if not isinstance(value, str):
            raise ValueError('प्रत्येक वाक्य मजकूर स्वरूपात असावे.')
        sentence = value.strip()
        if not sentence:
            continue
        if len(sentence) > 300:
            raise ValueError('एका वाक्याची कमाल मर्यादा 300 अक्षरे आहे.')
        if sentence not in sentences:
            sentences.append(sentence)
    if len(sentences) > 5:
        raise ValueError('एका गटासाठी जास्तीत जास्त 5 वाक्ये जतन करता येतील.')
    return sentences


def normalize_descriptive_note_items(items):
    """Validate and normalize student/subject selections before database writes."""
    if not isinstance(items, list) or len(items) > 5000:
        raise ValueError('विद्यार्थ्यांच्या नोंदी योग्य नाहीत.')

    normalized = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('नोंदीचा प्रकार योग्य नाही.')
        roll_no = str(item.get('roll_no') or '').strip()
        student_name = unicodedata.normalize(
            'NFKC', str(item.get('student_name') or '')
        ).strip()
        subject = str(item.get('subject') or '').strip()
        group_code = str(item.get('group') or '').strip()
        sentence = str(item.get('sentence') or '').strip()
        if (
            not roll_no or len(roll_no) > 30
            or len(student_name) > 200
            or subject not in DESCRIPTIVE_NOTE_SUBJECTS
            or group_code not in DESCRIPTIVE_NOTE_GROUPS
            or not sentence or len(sentence) > 500
        ):
            raise ValueError('गट, विषय किंवा वाक्य तपासा.')
        student_key = descriptive_note_identity_key(roll_no, student_name)
        key = (student_key, subject)
        if key in seen:
            raise ValueError('एका विषयासाठी duplicate नोंद आढळली.')
        seen.add(key)
        normalized.append({
            'roll_no': roll_no,
            'student_key': student_key,
            'subject': subject,
            'group_code': group_code,
            'sentence': sentence,
        })
    return normalized


def descriptive_note_identity_key(roll_no, student_name):
    """Keep duplicate roll numbers belonging to different students separate."""
    identity = unicodedata.normalize(
        'NFKC', str(student_name or '')
    ).strip().casefold()
    value = f'{str(roll_no or "").strip()}\x1f{identity}'
    return hashlib.sha256(value.encode('utf-8')).hexdigest()
