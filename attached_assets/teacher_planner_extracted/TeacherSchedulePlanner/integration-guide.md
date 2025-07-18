# शिक्षक नियोजन सिस्टम Integration Guide
# Teacher Planning System Integration Guide

## तुमच्या वर्तमान साईटमध्ये Integration करण्यासाठी

### 1. डेटा एक्सपोर्ट फाइल्स:
- `teacher-data-export.txt` - सर्व teachers ची संपूर्ण माहिती
- JSON, SQL, PHP formats मध्ये उपलब्ध

### 2. तुमच्या साईटच्या प्रकारानुसार:

#### A) WordPress साईट असल्यास:
1. नवीन पेज तयार करा: "शिक्षक नियोजन"
2. Custom Post Type बनवा teachers साठी
3. डेटाबेसमध्ये teachers table जोडा
4. PHP code वापरून functionality implement करा

#### B) HTML/CSS/JavaScript साईट असल्यास:
1. नवीन HTML पेज तयार करा
2. localStorage किंवा database वापरा डेटासाठी
3. JavaScript functions जोडा

#### C) Database असलेली साईट असल्यास:
1. SQL statements वापरा (export file मध्ये उपलब्ध)
2. Tables तयार करा: teachers, schedule_assignments, assessments

### 3. मुख्य Functions:
- शिक्षकांची यादी दाखवणे
- रजेवर असलेले शिक्षक निवडणे
- तासांचे वाटप जनरेट करणे
- मुल्यांकन नियुक्त करणे

### 4. आवश्यक Files:
- शिक्षक डेटा फाइल
- CSS styling
- JavaScript functionality
- Database tables

### 5. Integration Steps:
1. तुमच्या साईटमध्ये नवीन मेनू item जोडा
2. डेटा import करा
3. Interface जोडा
4. Functions implement करा

## तुमची साईट कोणत्या तंत्रज्ञानावर आहे ते सांगा म्हणजे specific instructions देऊ शकेन.