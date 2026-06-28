# Sigma-Fee-Desk → SSM Portal : "Synchronize" बटण (सुधारित + debugging)

> ही फाइल Sigma-Fee-Desk प्रोजेक्टच्या Agent ला द्या.
> **पोर्टल बाजू तयार + LIVE आहे** — `https://ssmportal.net/api/feedesk-sync` बरोबर चालतो
> (बरोबर secret → 200, चुकीचा → 401). त्यामुळे आता अडचण फक्त **FeeDesk बाजूला** आहे:
> बटण दाबल्यावर काहीच दिसत नाही व डेटा जात नाही.
> **कोणताही जुना डेटा डिलीट/रिप्लेस करू नका — फक्त खालील कोड दुरुस्त करा.**

---

## सर्वात महत्त्वाची दुरुस्ती
आधीचा कोड `flash()` + `redirect()` वापरत होता. पण dashboard template कदाचित flash संदेश दाखवत
**नाही**, म्हणून बटण दाबल्यावर काहीच दिसत नाही. **उपाय:** route ने सरळ एक **निकाल पान (result page)**
परत द्यावं — म्हणजे बटण दाबल्यावर नेहमी काहीतरी दिसेल (यश किंवा नेमकी चूक). डिबग करायला हे सर्वोत्तम.

---

## जोडायचा/बदलायचा कोड (FeeDesk — Flask)

> खालील `Student` / `Receipt` या जागी या प्रोजेक्टमधले प्रत्यक्ष model व field वापरा.
> `fee_paid` / `fee_remaining` हे receipts वरून मोजले जात असतील तर तुमचंच मोजण्याचं logic वापरा.
> **secret थेट कोडमध्ये लिहिला आहे** (offline PC साठी आवश्यक).

```python
import requests
from flask import Response

# ---- CONFIG ----
PORTAL_URL = "https://ssmportal.net/api/feedesk-sync"
FEEDESK_SYNC_SECRET = "shrichhatrapatishivajihighschool431731"   # पोर्टलवरचा तोच secret
DEPARTMENT = "SCSHS"
# ----------------

@app.route('/sync-to-portal', methods=['GET', 'POST'])   # GET पण ठेवा म्हणजे direct उघडूनही चालेल
def sync_to_portal():
    try:
        payload_students = []
        for s in Student.query.all():                    # <-- तुमचा विद्यार्थी model
            rec = (Receipt.query.filter_by(student_id=s.id)
                   .order_by(Receipt.id.desc()).first())  # <-- शेवटची पावती
            fee_category  = rec.fee_category  if rec else 'नियमित फी'
            fee_type_name = getattr(rec, 'fee_type_name', '') if rec else ''
            payload_students.append({
                'name': s.name,
                'standard': s.standard,
                'division': s.division,
                'admission_number': s.admission_number,
                'roll_number': s.roll_number,
                'mobile': s.mobile_number,
                'fee_category': fee_category,             # 'नियमित फी' / 'पॅकेज फी'
                'fee_type_name': fee_type_name,
                'fee_paid': str(getattr(s, 'fee_paid', '') or ''),
                'fee_remaining': str(getattr(s, 'fee_remaining', '') or ''),
            })

        r = requests.post(PORTAL_URL, json={
            'secret': FEEDESK_SYNC_SECRET,
            'department': DEPARTMENT,
            'students': payload_students,
        }, timeout=120)

        # बटण दाबल्यावर नेहमी दिसणारं निकाल पान
        html = f"""
        <html><head><meta charset='utf-8'></head><body style='font-family:sans-serif;padding:30px'>
        <h2>Synchronize निकाल</h2>
        <p><b>पाठवलेले विद्यार्थी:</b> {len(payload_students)}</p>
        <p><b>पोर्टल status code:</b> {r.status_code}</p>
        <p><b>पोर्टलचं उत्तर:</b></p>
        <pre style='background:#f4f4f4;padding:12px;white-space:pre-wrap'>{r.text}</pre>
        <a href='/'>&laquo; डॅशबोर्डला परत</a>
        </body></html>
        """
        return Response(html, mimetype='text/html')

    except Exception as e:
        html = f"""
        <html><head><meta charset='utf-8'></head><body style='font-family:sans-serif;padding:30px'>
        <h2 style='color:red'>त्रुटी (Error)</h2>
        <pre style='background:#fff3f3;padding:12px;white-space:pre-wrap'>{e}</pre>
        <p>बहुधा PC ला इंटरनेट नाही, किंवा requests package नाही.</p>
        <a href='/'>&laquo; डॅशबोर्डला परत</a>
        </body></html>
        """
        return Response(html, mimetype='text/html')
```

### बटण (dashboard template मध्ये) — हे "दूत क्रिया" भागात आहेच, फक्त खात्री करा
```html
<form method="POST" action="/sync-to-portal" style="display:inline;">
  <button type="submit" class="btn btn-primary">
    <i class="fas fa-sync"></i> Synchronize (पोर्टलला पाठवा)
  </button>
</form>
```

> ⚠️ हे `<form>` दुसऱ्या कोणत्या `<form>` च्या **आत** नसावं (nested form चालत नाही — बटण दाबल्यावर काहीच होत नाही).
> जर अडचण राहिली तर तात्पुरतं बटणाऐवजी साधा link वापरून तपासा:
> `<a href="/sync-to-portal" class="btn btn-primary">Synchronize</a>` (GET route आहे म्हणून हे चालेल).

### dependency
PC च्या Python मध्ये **`requests`** इन्स्टॉल असायला हवं (requirements मध्ये `requests`).

---

## तपासणी (हे करून सांगा — नेमकं काय अडतंय कळेल)
बटण दाबल्यावर आता एक पान दिसेल. त्यावर:
- **status code 200** + "X नवीन / Y अपडेट" → ✅ झालं! पोर्टलला डेटा गेला.
- **status code 401** → secret चुकीचा आहे. CONFIG मधला `FEEDESK_SYNC_SECRET` बरोबर लिहा.
- **status code 404** → URL चुकीचा, किंवा PC ची FeeDesk आवृत्ती जुनी. `PORTAL_URL` बरोबर असल्याची खात्री करा.
- **status 400** → department चुकीचा, किंवा students रिकामे.
- **लाल "त्रुटी" पान (Connection error)** → PC ला इंटरनेट नाही किंवा `requests` नाही.
- **पाठवलेले विद्यार्थी: 0** → `Student.query.all()` डेटा देत नाही — model चं नाव तपासा.

जे पान दिसेल त्याचा screenshot घ्या — त्यावरून पुढची दुरुस्ती नक्की कळेल.
