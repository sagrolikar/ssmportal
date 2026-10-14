---
name: Department Ghoshwara report scope
description: Preserve the original printable report and append requested pages, not new dashboard screens.
---

Keep the original department Administration घोषवारा report intact. Add requested
A4 portrait report pages directly below its existing pages. Do not replace it
with a dashboard/error screen or add dashboard/navigation buttons; retain the
existing Back and Print toolbar only.

**Why:** The user explicitly corrected this: “yachya khali asech page
vadhvyanche hote ... dashbord vagire button ... koni sangitle hote.”

**How to apply:** Preserve department Administration access as well as the
Central Education report links. Rendering reports must not modify/delete
student rosters, marks, or historical data.

Within each department dashboard, the घोषवारा selector belongs only in
Administration, not the teacher-facing Education tab. Every printed page,
including continuation pages, needs मुख्याध्यापक and उपमुख्याध्यापक
signature spaces.

When verifying घोषवारा availability across departments, a successful response
does not establish that every class was included. Check class coverage and
unresolved roster warnings separately for each academic year and exam.

**Why:** A cross-department audit found reports that opened successfully while
conflicting active teacher rosters prevented some classes from being included.
Zero or missing report data must not be mistaken for deleted student records.

**How to apply:** Audit source data read-only, distinguish missing exam entries
from missing rosters and ambiguous ownership, and report these limitations.
Never choose an arbitrary teacher's list or rewrite data merely to clear a
report warning.

Keep the space above the signature lines within the user's two-inch maximum;
do not pin them to the bottom with a large automatic gap. Use the freed space
for more subject rows without shrinking the font or losing detail.

**Why:** The user says this report is for administration, not teachers, and
explicitly requested both signatures on every page with no more than two
inches of blank space above them. They confirmed that
preserving the original report with appended pages was the right layout.

Subject tables follow: मराठी, इंग्रजी, गणित, विज्ञान, इतिहास, भूगोल, हिंदी,
संस्कृत, V1, V3. Keep other recorded subjects after that sequence rather than
dropping them. Matching-number MSFC(Vn) and Vn labels mean the same subject.

**Why:** The user identified these MSFC/V labels as duplicate names, not
separate subjects; reporting them separately distorts comparisons.

**How to apply:** Merge only matching-number aliases in report calculations,
without renaming/deleting source subjects or student marks.

## Workspace print-verification caveat

Check print capacity with the actual Marathi school heading, snapshot/year
labels and longest subject names, not only short sample labels. Include the
footer's margins when checking its bottom against the page bounds.

**Why:** A layout that fitted short test headings overflowed with the real
Marathi report text; bigger figures must not push signatures off the page.

**How to apply:** Verify both short and long subject lists and many tied rank
students. Continue tied students on signed pages rather than truncate entries
or shrink every name to fit a single sheet.

Marathi PDF text extraction can be incorrect in workspace WeasyPrint when
Marathi system fonts are unavailable, even though layout boxes contain the
correct strings. Do not treat extracted PDF text as proof of Marathi glyphs.

**Why:** A signature check failed on extracted text while the signature boxes
were present, within page bounds, and browser print-CSS captures showed both
labels correctly. The workspace font listing had no Marathi font.

**How to apply:** Check page counts and layout bounds separately; use a browser
print-CSS render to verify Marathi appearance, or provide suitable PDF fonts
when producing a PDF deliverable.

Temporary standalone browser captures can leave persistent port mappings even
when the capture server was loopback-only and has been stopped.

**Why:** The workspace's automatic port discovery retained a mapping after
the temporary anonymous report-rendering server exited.

**How to apply:** Stop temporary capture servers and check the project's
validated port configuration before publishing; do not ship their mappings.
