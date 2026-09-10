---
name: HR vacancy workflow
description: Central HR approval flow for department new-employee requirements and interview scheduling.
---

नवीन कर्मचारी गरज ही स्वतंत्र HR requirement म्हणून विभागाच्या codeसह जतन करायची. सुरुवातीची स्थिती `pending` असते; Central HR (`SANTHA`) `pre_approved` किंवा `rejected` करते. `pre_approved` झाल्यावरच मूळ विभाग interview date/time/location/notes आणि उमेदवाराचे नाव, पद, interviewer, marks, interview type, selection status, इतर माहिती व remarks submit करू शकतो. पूर्ण नोंद `interview_submitted` स्थितीत जाते आणि Central HRच्या विभागनिहाय Processing viewमध्ये दिसते.

**Why:** विभागांनी कर्मचारी गरज कळवावी, पण Central HRच्या पूर्वमंजुरीशिवाय भरतीची पुढची प्रक्रिया सुरू होऊ नये.

**How to apply:** नवीन HR vacancy fields व endpointsना `_hr_caller_context()` isolation वापरायचे; list/filter Central HRला सर्व विभागांसाठी आणि non-adminला फक्त स्वतःच्या विभागासाठी द्यायचे. Existing production tablesसाठी additive startup `ADD COLUMN IF NOT EXISTS` migration आवश्यक आहे.