// शिक्षक नियोजन डेटा एक्सपोर्ट स्क्रिप्ट
// Export script for teacher planning data

const teachersData = [
  // रजेवर असलेले शिक्षक (Teachers on leave)
  { name: "श्रीराम शिरगिरे", subject: "गणित", dailyHours: 6, currentHours: 6, isOnLeave: true, isPresent: false },
  { name: "श्री पोषट्टी यलमलवार", subject: "इंग्रजी", dailyHours: 5, currentHours: 5, isOnLeave: true, isPresent: false },
  { name: "श्रीनिवास आंबटवार", subject: "विज्ञान", dailyHours: 7, currentHours: 7, isOnLeave: true, isPresent: false },
  { name: "मेहकर", subject: "सामाजिक विज्ञान", dailyHours: 4, currentHours: 4, isOnLeave: true, isPresent: false },
  { name: "सो सारिका", subject: "मराठी", dailyHours: 5, currentHours: 5, isOnLeave: true, isPresent: false },
  
  // उपलब्ध शिक्षक (Available teachers - less than 4 hours)
  { name: "श्री संभाजी विभुते (उपमुख्याध्यापक)", subject: "प्रशासन", dailyHours: 8, currentHours: 3, isOnLeave: false, isPresent: true },
  { name: "श्री दीपक सोनकांबळे", subject: "भौतिकशास्त्र", dailyHours: 6, currentHours: 2, isOnLeave: false, isPresent: true },
  { name: "श्री अंजली जोशी", subject: "रसायनशास्त्र", dailyHours: 6, currentHours: 3, isOnLeave: false, isPresent: true },
  { name: "श्रीगोविंद रामगिरीवार", subject: "जीवशास्त्र", dailyHours: 5, currentHours: 2, isOnLeave: false, isPresent: true },
  { name: "श्री गंगाधर दुबकलोड", subject: "इतिहास", dailyHours: 6, currentHours: 3, isOnLeave: false, isPresent: true },
  { name: "श्री मनोहर भंडारे", subject: "भूगोल", dailyHours: 5, currentHours: 3, isOnLeave: false, isPresent: true },
  { name: "श्री लक्ष्मीकांत कांजाळकर", subject: "संस्कृत", dailyHours: 4, currentHours: 2, isOnLeave: false, isPresent: true },
  { name: "श्री नागोराव माचापुरे", subject: "हिंदी", dailyHours: 5, currentHours: 3, isOnLeave: false, isPresent: true },
  
  // इतर शिक्षक (Other teachers at full capacity)
  { name: "श्री प्रभाकर गुंडपवार", subject: "गणित", dailyHours: 7, currentHours: 7, isOnLeave: false, isPresent: true },
  { name: "श्री मालू वानोळे", subject: "इंग्रजी", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
  { name: "श्री अशोक फुलेवार", subject: "मराठी", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
  { name: "श्री साईनाथ जोरगेलवार", subject: "विज्ञान", dailyHours: 7, currentHours: 7, isOnLeave: false, isPresent: true },
  { name: "श्री दीपक ठाकूर", subject: "संगीत", dailyHours: 4, currentHours: 4, isOnLeave: false, isPresent: true },
  { name: "श्री महेंद्र विश्वब्रह्म", subject: "कला", dailyHours: 4, currentHours: 4, isOnLeave: false, isPresent: true },
  { name: "श्री रविंद्र फपागिरे", subject: "शारीरिक शिक्षण", dailyHours: 5, currentHours: 5, isOnLeave: false, isPresent: true },
  { name: "श्री धनंजय वकील", subject: "संगणक", dailyHours: 6, currentHours: 6, isOnLeave: false, isPresent: true },
];

const assessmentsData = [
  { title: "इयत्ता 8वी गणित मुल्यांकन", subject: "गणित", grade: "8वी" },
  { title: "इयत्ता 9वी इंग्रजी परीक्षा", subject: "इंग्रजी", grade: "9वी" },
  { title: "इयत्ता 10वी विज्ञान प्रयोग", subject: "विज्ञान", grade: "10वी" },
];

// JSON Export
console.log("=== शिक्षक डेटा (Teachers Data) ===");
console.log(JSON.stringify(teachersData, null, 2));

console.log("\n=== मुल्यांकन डेटा (Assessments Data) ===");
console.log(JSON.stringify(assessmentsData, null, 2));

// SQL Export for database integration
console.log("\n=== SQL INSERT Statements ===");
console.log("-- शिक्षक टेबल (Teachers Table)");
console.log("CREATE TABLE IF NOT EXISTS teachers (");
console.log("  id INT AUTO_INCREMENT PRIMARY KEY,");
console.log("  name VARCHAR(255) NOT NULL,");
console.log("  subject VARCHAR(255) NOT NULL,");
console.log("  daily_hours INT NOT NULL DEFAULT 0,");
console.log("  current_hours INT NOT NULL DEFAULT 0,");
console.log("  is_on_leave BOOLEAN NOT NULL DEFAULT FALSE,");
console.log("  is_present BOOLEAN NOT NULL DEFAULT TRUE");
console.log(");");

console.log("\n-- शिक्षक डेटा इन्सर्ट (Insert Teachers Data)");
teachersData.forEach((teacher, index) => {
  console.log(`INSERT INTO teachers (name, subject, daily_hours, current_hours, is_on_leave, is_present) VALUES ('${teacher.name}', '${teacher.subject}', ${teacher.dailyHours}, ${teacher.currentHours}, ${teacher.isOnLeave}, ${teacher.isPresent});`);
});

console.log("\n=== PHP Array Export ===");
console.log("<?php");
console.log("$teachers = [");
teachersData.forEach((teacher, index) => {
  console.log(`    [
        'name' => '${teacher.name}',
        'subject' => '${teacher.subject}',
        'daily_hours' => ${teacher.dailyHours},
        'current_hours' => ${teacher.currentHours},
        'is_on_leave' => ${teacher.isOnLeave ? 'true' : 'false'},
        'is_present' => ${teacher.isPresent ? 'true' : 'false'}
    ]${index < teachersData.length - 1 ? ',' : ''}`);
});
console.log("];");
console.log("?>");