"""Validation helpers for school descriptive-note settings and selections."""

import hashlib
import re
import unicodedata

_FEMALE_GENDER_VALUES = frozenset({
    'female', 'f', 'girl', 'girls', 'स्त्री', 'स्त्रीलिंग',
    'स्त्रीलिंगी', 'मुलगी', 'मुली', 'महिला',
})
_MALE_GENDER_VALUES = frozenset({
    'male', 'm', 'boy', 'boys', 'पुरुष', 'पु', 'मुलगा', 'मुलगे',
    'लडका', 'पुल्लिंग',
})

_ENGLISH_GENDER_SUBS = (
    (re.compile(r'\bHe\b'), 'She'),
    (re.compile(r'\bhe\b'), 'she'),
    (re.compile(r'\bHis\b'), 'Her'),
    (re.compile(r'\bhis\b'), 'her'),
    (re.compile(r'\bHim\b'), 'Her'),
    (re.compile(r'\bhim\b'), 'her'),
    (re.compile(r'\bHimself\b'), 'Herself'),
    (re.compile(r'\bhimself\b'), 'herself'),
)

_HINDI_COMPOUND_TA_RE = re.compile(
    r'([\u0900-\u097f])ता(\s*(?:और|व|तथा|[-–,])\s*[\u0900-\u097f]+ता\s+है(?=$|[\s.,!?;:।॥]))'
)
_HINDI_TA_HAI_RE = re.compile(r'ता(?=\s+है(?=$|[\s.,!?;:।॥]))')
_HINDI_TA_THA_RE = re.compile(r'ता\s+था(?=$|[\s.,!?;:।॥])')
_HINDI_RAHA_HAI_RE = re.compile(r'रहा(?=\s+है(?=$|[\s.,!?;:।॥]))')
_HINDI_RAHA_THA_RE = re.compile(r'रहा\s+था(?=$|[\s.,!?;:।॥])')
_HINDI_GAYA_HAI_RE = re.compile(r'गया(?=\s+है(?=$|[\s.,!?;:।॥]))')
_HINDI_GAYA_THA_RE = re.compile(r'गया\s+था(?=$|[\s.,!?;:।॥])')
_MARATHI_TO_RE = re.compile(
    r'(?<=[\u0900-\u097f])तो(?=$|[\s.,!?;:।॥])'
)
_MARATHI_MASCULINE_VERB_ENDING_RE = re.compile(
    r'(?<=[\u0900-\u097f])ते(?=$|[\s.,!?;:।॥])'
)
_MARATHI_MALE_PRONOUN_RE = re.compile(
    r'(^|[\s([{])तो(?=$|[\s.,!?;:।॥])'
)
_MARATHI_FEMALE_PRONOUN_RE = re.compile(
    r'(^|[\s([{])ती(?=$|[\s.,!?;:।॥])'
)


def is_female_gender(gender):
    """Return True if the stored student gender value denotes a female student."""
    normalized = unicodedata.normalize('NFKC', str(gender or '')).strip().casefold()
    return normalized in _FEMALE_GENDER_VALUES or normalized.startswith('female ')


def is_male_gender(gender):
    """Return True only when the stored student gender explicitly denotes male."""
    normalized = unicodedata.normalize('NFKC', str(gender or '')).strip().casefold()
    return normalized in _MALE_GENDER_VALUES or normalized.startswith('male ')


def adapt_descriptive_sentence_for_gender(sentence, gender):
    """Adapt Marathi, Hindi, and English descriptive sentences to recorded gender."""
    text = str(sentence or '')
    if not text:
        return text
    if is_female_gender(gender):
        # Marathi verbs (करतो -> करते) and a standalone subject pronoun (तो -> ती).
        text = _MARATHI_MALE_PRONOUN_RE.sub(r'\1ती', text)
        text = _MARATHI_TO_RE.sub('ते', text)
        # Hindi masculine verb endings, restricted to Hindi auxiliary constructions.
        text = _HINDI_COMPOUND_TA_RE.sub(r'\1ती\2', text)
        text = _HINDI_TA_HAI_RE.sub('ती', text)
        text = _HINDI_TA_THA_RE.sub('ती थी', text)
        text = _HINDI_RAHA_HAI_RE.sub('रही', text)
        text = _HINDI_RAHA_THA_RE.sub('रही थी', text)
        text = _HINDI_GAYA_HAI_RE.sub('गई', text)
        text = _HINDI_GAYA_THA_RE.sub('गई थी', text)
        # English pronouns (He/he, His/his, Him/him, Himself/himself).
        for pattern, replacement in _ENGLISH_GENDER_SUBS:
            text = pattern.sub(replacement, text)
    elif is_male_gender(gender):
        # Female Marathi verb endings (करते -> करतो); do not rewrite standalone "ते".
        text = _MARATHI_MASCULINE_VERB_ENDING_RE.sub('तो', text)
        text = _MARATHI_FEMALE_PRONOUN_RE.sub(r'\1तो', text)
        # Hindi and English forms are reversed only for an explicitly male roster value.
        text = re.sub(r'ती(?=\s+है(?=$|[\s.,!?;:।॥]))', 'ता', text)
        text = re.sub(r'ती\s+थी(?=$|[\s.,!?;:।॥])', 'ता था', text)
        text = re.sub(r'रही(?=\s+है(?=$|[\s.,!?;:।॥]))', 'रहा', text)
        text = re.sub(r'रही\s+थी(?=$|[\s.,!?;:।॥])', 'रहा था', text)
        text = re.sub(r'गई(?=\s+है(?=$|[\s.,!?;:।॥]))', 'गया', text)
        text = re.sub(r'गई\s+थी(?=$|[\s.,!?;:।॥])', 'गया था', text)
        for pattern, replacement in (
            (re.compile(r'\bShe\b'), 'He'),
            (re.compile(r'\bshe\b'), 'he'),
            (re.compile(r'\bHerself\b'), 'Himself'),
            (re.compile(r'\bherself\b'), 'himself'),
            (re.compile(r'\bHer\b'), 'His'),
            (re.compile(r'\bher\b'), 'his'),
        ):
            text = pattern.sub(replacement, text)
    return text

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

_DESCRIPTIVE_NOTE_SUBJECT_BANK_ALIASES = {
    'english': ('इंग्लिश', 'इंग्रजी'),
    'इंग्रजी': ('इंग्लिश',),
    'इंग्लिश': ('इंग्रजी',),
    'marathi': ('मराठी',),
    'hindi': ('हिंदी',),
    'mathematics': ('गणित',),
    'maths': ('गणित',),
    'math': ('गणित',),
    'science': ('विज्ञान',),
    'history': ('इतिहास',),
    'geography': ('भूगोल',),
    'sanskrit': ('संस्कृत',),
    'art': ('कला',),
    'work experience': ('कार्यानुभव',),
    'physical education': ('शारीरिक शिक्षण',),
    'phy. education': ('शारीरिक शिक्षण',),
    'pe': ('शारीरिक शिक्षण',),
}


def descriptive_note_subject_bank_candidates(subject):
    """Return exact-first shared-bank aliases for common English/Marathi labels."""
    exact = unicodedata.normalize('NFKC', str(subject or '')).strip()
    normalized = re.sub(r'\s+', ' ', exact).casefold()
    candidates = [exact] if exact else []
    for alias in _DESCRIPTIVE_NOTE_SUBJECT_BANK_ALIASES.get(normalized, ()):
        if alias not in candidates:
            candidates.append(alias)
    return candidates


def normalize_descriptive_note_sentences(values):
    """Validate and deduplicate reusable sentences without truncation."""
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
    return sentences


def build_descriptive_note_template(subject):
    """Build a blank one-sentence-per-row Excel template."""
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = 'वाक्ये'
    worksheet.append(['वर्णनात्मक वाक्य'])
    worksheet.freeze_panes = 'A2'
    worksheet.column_dimensions['A'].width = 80
    worksheet['A1'].font = Font(bold=True, color='FFFFFF')
    worksheet['A1'].fill = PatternFill('solid', fgColor='7B1FA2')

    instructions = workbook.create_sheet('सूचना')
    instructions.append(['सूचना', 'माहिती'])
    instructions.append(['विषय', str(subject or '').strip()])
    instructions.append(['वाक्ये', 'वाक्ये sheet मध्ये प्रत्येक ओळीत एक वाक्य लिहा.'])
    instructions.append(['वाक्य मर्यादा', 'वाक्य संख्येची ठराविक मर्यादा नाही.'])
    instructions.append(['Upload पद्धत', 'नवीन वाक्ये आधीच्या यादीत जोडली जातील; duplicate वाक्ये वगळली जातील.'])
    instructions.column_dimensions['A'].width = 22
    instructions.column_dimensions['B'].width = 80
    for cell in instructions[1]:
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='7B1FA2')

    output = BytesIO()
    workbook.save(output)
    workbook.close()
    output.seek(0)
    return output


def parse_descriptive_note_workbook(file_bytes):
    """Read the expected Excel template and return unique sentence strings."""
    from io import BytesIO
    from openpyxl import load_workbook

    if not file_bytes:
        raise ValueError('Excel फाइल रिकामी आहे.')
    try:
        workbook = load_workbook(
            BytesIO(file_bytes), read_only=True, data_only=False
        )
    except Exception as exc:
        raise ValueError('योग्य .xlsx Excel फाइल निवडा.') from exc

    try:
        if 'वाक्ये' not in workbook.sheetnames:
            raise ValueError('Template मधील “वाक्ये” sheet सापडली नाही.')
        worksheet = workbook['वाक्ये']
        header = next(
            worksheet.iter_rows(min_row=1, max_row=1, values_only=True),
            (),
        )
        sentence_column = next(
            (
                index for index, value in enumerate(header)
                if isinstance(value, str)
                and value.strip() == 'वर्णनात्मक वाक्य'
            ),
            None,
        )
        if sentence_column is None:
            raise ValueError('“वर्णनात्मक वाक्य” हा column header बदलू नका.')

        values = []
        for row_number, row in enumerate(
            worksheet.iter_rows(min_row=2, values_only=False), start=2
        ):
            if sentence_column >= len(row):
                continue
            cell = row[sentence_column]
            value = cell.value
            if value is None or (isinstance(value, str) and not value.strip()):
                continue
            if cell.data_type == 'f':
                raise ValueError(f'ओळ {row_number} मध्ये formula ऐवजी साधे वाक्य लिहा.')
            values.append(value)
        sentences = normalize_descriptive_note_sentences(values)
        if not sentences:
            raise ValueError('Excel मध्ये किमान एक वाक्य लिहा.')
        return sentences
    finally:
        workbook.close()


def normalize_descriptive_note_items(items, allowed_subjects=None):
    """Validate 1–6 sentence selections for each student and subject."""
    if not isinstance(items, list) or len(items) > 5000:
        raise ValueError('विद्यार्थ्यांच्या नोंदी योग्य नाहीत.')

    subjects = set(allowed_subjects or DESCRIPTIVE_NOTE_SUBJECTS)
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
        group_code = str(item.get('group') or 'अ').strip()
        raw_sentences = item.get('sentences')
        if raw_sentences is None and item.get('sentence'):
            raw_sentences = [item.get('sentence')]
        if not isinstance(raw_sentences, list):
            raise ValueError('विद्यार्थ्यासाठी 1 ते 6 वाक्ये निवडा.')
        sentences = []
        for value in raw_sentences:
            if not isinstance(value, str):
                raise ValueError('प्रत्येक वाक्य मजकूर स्वरूपात असावे.')
            sentence = value.strip()
            if not sentence:
                continue
            if len(sentence) > 500:
                raise ValueError('एका वाक्याची कमाल मर्यादा 500 अक्षरे आहे.')
            if sentence not in sentences:
                sentences.append(sentence)
        if (
            not roll_no or len(roll_no) > 30
            or len(student_name) > 200
            or subject not in subjects
            or group_code not in DESCRIPTIVE_NOTE_GROUPS
            or not 1 <= len(sentences) <= 6
        ):
            raise ValueError('प्रत्येक विद्यार्थ्यासाठी विषय निवडून 1 ते 6 वाक्ये निवडा.')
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
            'sentences': sentences,
        })
    return normalized


def ensure_descriptive_student_note_schema(engine):
    """Safely add newer note fields to an older notes table.

    Existing rows receive a unique legacy key and are preserved. PostgreSQL
    databases also replace the old roll-based unique constraint with the
    current student-identity constraint so duplicate rolls remain supported.
    """
    from sqlalchemy import inspect, text

    table = 'descriptive_student_notes'
    inspector = inspect(engine)
    if not inspector.has_table(table):
        return

    columns = {column['name'] for column in inspector.get_columns(table)}
    with engine.begin() as connection:
        if 'student_key' not in columns:
            if engine.dialect.name == 'postgresql':
                connection.execute(text(
                    f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS '
                    'student_key VARCHAR(64)'
                ))
            else:
                connection.execute(text(
                    f'ALTER TABLE {table} ADD COLUMN student_key VARCHAR(64)'
                ))
        if 'sentences_json' not in columns:
            if engine.dialect.name == 'postgresql':
                connection.execute(text(
                    f'ALTER TABLE {table} ADD COLUMN IF NOT EXISTS '
                    'sentences_json TEXT'
                ))
            else:
                connection.execute(text(
                    f'ALTER TABLE {table} ADD COLUMN sentences_json TEXT'
                ))
        connection.execute(text(
            f"UPDATE {table} SET student_key = 'legacy:' || CAST(id AS VARCHAR) "
            "WHERE student_key IS NULL OR student_key = ''"
        ))

    if engine.dialect.name != 'postgresql':
        return

    expected = {
        'department', 'academic_year', 'class_name', 'student_key', 'subject'
    }
    constraints = inspect(engine).get_unique_constraints(table)
    indexes = inspect(engine).get_indexes(table)
    preparer = engine.dialect.identifier_preparer
    with engine.begin() as connection:
        for constraint in constraints:
            columns = set(constraint.get('column_names') or [])
            old_roll_scope = 'roll_no' in columns and 'subject' in columns and 'student_key' not in columns
            wrong_named_scope = (
                constraint.get('name') == 'uq_descriptive_student_note_scope'
                and columns != expected
            )
            if old_roll_scope or wrong_named_scope:
                name = constraint.get('name')
                if name:
                    connection.execute(text(
                        f'ALTER TABLE {table} DROP CONSTRAINT IF EXISTS '
                        f'{preparer.quote(name)}'
                    ))
        for index in indexes:
            columns = set(index.get('column_names') or [])
            old_roll_scope = (
                index.get('unique') and 'roll_no' in columns
                and 'subject' in columns and 'student_key' not in columns
            )
            constraint_backed = bool(index.get('duplicates_constraint'))
            if old_roll_scope and not constraint_backed and index.get('name'):
                connection.execute(text(
                    f'DROP INDEX IF EXISTS {preparer.quote(index["name"])}'
                ))

    inspector = inspect(engine)
    constraints = inspector.get_unique_constraints(table)
    indexes = inspector.get_indexes(table)
    has_expected_index = (
        any(set(item.get('column_names') or []) == expected for item in constraints)
        or any(item.get('name') == 'uq_descriptive_student_note_scope'
               and item.get('unique') for item in indexes)
    )
    if not has_expected_index:
        with engine.begin() as connection:
            connection.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS '
                'uq_descriptive_student_note_scope ON '
                f'{table} (department, academic_year, class_name, student_key, subject)'
            ))


def descriptive_note_identity_key(roll_no, student_name):
    """Keep duplicate roll numbers belonging to different students separate."""
    identity = unicodedata.normalize(
        'NFKC', str(student_name or '')
    ).strip().casefold()
    value = f'{str(roll_no or "").strip()}\x1f{identity}'
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def build_descriptive_note_students(roster):
    """Build the display-safe rows while keeping stored roll/name identity."""
    students = []
    for row in roster or []:
        if not isinstance(row, dict):
            continue
        roll_no = str(
            row.get('roll_no') or row.get('roll') or row.get('roll_number') or ''
        ).strip()
        identity_name = str(
            row.get('name') or row.get('marathi_name')
            or row.get('english_name') or row.get('student_name') or ''
        ).strip()
        if not roll_no or not identity_name:
            continue
        students.append({
            'roll_no': roll_no,
            'name': str(row.get('_report_name') or identity_name).strip(),
            'identity_name': identity_name,
            'gender': str(
                row.get('gender') or row.get('sex') or row.get('लिंग')
                or row.get('Gender / लिंग') or ''
            ).strip(),
            'student_key': descriptive_note_identity_key(roll_no, identity_name),
        })
    return students
