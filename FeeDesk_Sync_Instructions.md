# Sigma-Fee-Desk → SSM Portal : "Synchronize" बटण जोडण्याच्या सूचना

> ही फाइल Sigma-Fee-Desk प्रोजेक्टच्या Agent ला द्या. खालील सूचना पाळून एक **"Synchronize"** बटण जोडा,
> version वाढवा (v1.3 → v1.4) आणि नवीन zip बनवून द्या. **कोणताही जुना डेटा डिलीट / रिप्लेस करू नका —
> फक्त नवीन कोड जोडायचा आहे.**

---

## 1. काय करायचं (Goal)
Accountant जेव्हा "Synchronize" बटण दाबेल, तेव्हा FeeDesk मधल्या सर्व फी-नोंदणी झालेल्या विद्यार्थ्यांची
**एक कॉपी** SSM Portal ला पाठवायची. हे फक्त डेटा वाचून पाठवतं — FeeDesk मधलं काहीही बदलत/डिलीट करत नाही.

- **नियमित फी** चे विद्यार्थी → पोर्टलच्या **विद्यार्थी** tab मध्ये जातात.
- **पॅकेज फी** चे विद्यार्थी → पोर्टलच्या **कौशल्य** tab मध्ये जातात.

---

## 2. पोर्टलचा endpoint (हे आधीच तयार आहे, बदलायचं नाही)

- **URL:** `https://ssmportal.net/api/feedesk-sync`
- **Method:** `POST`
- **Content-Type:** `application/json`
- **Body (JSON):**
  ```json
  {
    "secret": "<पोर्टलवरचा FEEDESK_SYNC_SECRET — हुबेहूब तोच>",
    "department": "<शाळेचा कोड, उदा. SCSHS>",
    "students": [ { ...प्रत्येक विद्यार्थी... } ]
  }
  ```

### प्रत्येक विद्यार्थ्याचे fields (फक्त `name` आवश्यक; बाकी असतील तेवढे पाठवा)
| key | अर्थ |
|-----|------|
| `name` | विद्यार्थ्याचे नाव (आवश्यक) |
| `standard` | इयत्ता — "5" किंवा "5th" |
| `division` | तुकडी — "अ" किंवा "A" |
| `admission_number` | प्रवेश/GR क्रमांक (हाच unique key; डबल टाळण्यासाठी महत्त्वाचा) |
| `roll_number` | हजेरी क्रमांक |
| `mobile` | मोबाइल नंबर |
| `fee_category` | **`नियमित फी`** किंवा **`पॅकेज फी`** (यावरून tab ठरतो) |
| `fee_type_name` | पॅकेजसाठी कौशल्याचे नाव (उदा. "संगणक कौशल्य") |
| `fee_paid` | भरलेली फी |
| `fee_remaining` | बाकी फी |
| (ऐच्छिक) | `father_name`, `mother_name`, `address`, `caste`, `english_name`, `student_id` |

### पोर्टलचे उत्तर (Response)
- **200 OK** + JSON: `{ success, message, department, academic_year, received, students_added, students_updated, skill_added, skill_updated, package_students, unassigned_classes }`
  → `message` मराठीत असतो (किती जोडले/अपडेट झाले). तो accountant ला दाखवा.
- **401** = secret चुकीचा. **400** = department चुकीचा किंवा students रिकामे.

> पोर्टल **upsert** करतं: तोच `admission_number` परत आला तर **अपडेट** होतो, **डबल होत नाही, डिलीट होत नाही.**
> त्यामुळे कितीही वेळा Synchronize दाबलं तरी सुरक्षित.

---

## 3. जोडायचा कोड (FeeDesk — Flask)

> **महत्त्वाचे:** हा FeeDesk accountant च्या PC वर **offline** चालतो, म्हणून Replit चा secret तिथे
> उपलब्ध नसतो. त्यामुळे `os.environ` वापरू नका — secret थेट कोडमध्ये लिहा (खाली `FEEDESK_SYNC_SECRET`).
> खालील `Student` / `Receipt` या नावांच्या जागी या प्रोजेक्टमधल्या प्रत्यक्ष model चे नाव व field वापरा.

```python
import requests
from flask import flash, redirect, url_for

# ---- CONFIG (हे तीनच नीट भरा) ----
PORTAL_URL = "https://ssmportal.net/api/feedesk-sync"
FEEDESK_SYNC_SECRET = "इथे पोर्टलवरचा तोच secret टाका"   # हुबेहूब तीच किंमत
DEPARTMENT = "SCSHS"   # या शाळेचा कोड
# ----------------------------------

@app.route('/sync-to-portal', methods=['POST'])
def sync_to_portal():
    payload_students = []
    for s in Student.query.all():            # <-- तुमचा विद्यार्थी model
        # शेवटची पावती बघून नियमित/पॅकेज ठरवा
        rec = (Receipt.query.filter_by(student_id=s.id)
               .order_by(Receipt.id.desc()).first())
        fee_category  = rec.fee_category  if rec else 'नियमित फी'
        fee_type_name = rec.fee_type_name if rec else ''
        payload_students.append({
            'name': s.name,
            'standard': s.standard,
            'division': s.division,
            'admission_number': s.admission_number,
            'roll_number': s.roll_number,
            'mobile': s.mobile_number,
            'fee_category': fee_category,        # 'नियमित फी' / 'पॅकेज फी'
            'fee_type_name': fee_type_name,
            'fee_paid': str(s.fee_paid or ''),
            'fee_remaining': str(s.fee_remaining or ''),
        })

    try:
        r = requests.post(PORTAL_URL, json={
            'secret': FEEDESK_SYNC_SECRET,
            'department': DEPARTMENT,
            'students': payload_students,
        }, timeout=60)
        data = r.json()
        if r.status_code == 200 and data.get('success'):
            flash(data.get('message', 'Synchronize यशस्वी!'), 'success')
        else:
            flash(data.get('message', 'त्रुटी आली'), 'danger')
    except Exception as e:
        flash(f'इंटरनेट/कनेक्शन त्रुटी: {e}', 'danger')

    return redirect(url_for('fee_dashboard'))   # <-- तुमचा dashboard route
```

### बटण (dashboard च्या template मध्ये)
```html
<form method="POST" action="/sync-to-portal" style="display:inline;">
  <button type="submit" class="btn btn-success">
    <i class="fas fa-sync"></i> Synchronize (पोर्टलला पाठवा)
  </button>
</form>
```

### dependency
`requests` package इन्स्टॉल/उपलब्ध असल्याची खात्री करा (requirements मध्ये `requests`).

---

## 4. महत्त्वाच्या अटी (या पाळल्याच पाहिजेत)
1. **डेटा सुरक्षित ठेवा:** कोणताही विद्यार्थी/फी डेटा डिलीट किंवा रिप्लेस करू नका. फक्त वरचा नवीन कोड जोडा.
2. **`fee_category`** बरोबर पाठवा — `नियमित फी` किंवा `पॅकेज फी`. यावरून पोर्टल विद्यार्थी vs कौशल्य tab ठरवतं.
3. **secret + department** बरोबर भरा (वरील CONFIG मध्ये).
4. version `v1.3` वरून **`v1.4`** करा आणि नवीन zip बनवून द्या.

---

## 5. तपासणी (झाल्यावर)
- बटण दाबल्यावर वर success/त्रुटी message दिसतो का ते बघा.
- इंटरनेट चालू असताना दाबा (offline असेल तर "इंटरनेट/कनेक्शन त्रुटी" दिसेल — ते बरोबर आहे).
- पोर्टलच्या उत्तरातला message (किती जोडले/अपडेट) दिसला की काम झालं.
