(function () {
    'use strict';

    const LANGUAGE_KEY = 'mes-dashboard-language';
    const TRANSLATION_CACHE_KEY = 'mes-dashboard-translations-v1';
    const path = window.location.pathname || '';
    const isMesDashboard = path === '/mes-dashboard';
    const isReportPage = path === '/school-reports' || path.startsWith('/school-reports/');
    const isTeacherLogin = path === '/teacher-login' || path === '/teacher-logout';
    if (!isMesDashboard && !isReportPage && !isTeacherLogin) return;

    const MANUAL_TRANSLATIONS = {
        'मिलेनियम इंग्लिश स्कूल': 'Millenium English School',
        'मिलिनियम इंग्लिश स्कूल': 'Millenium English School',
        'मिलेनियम स्कूल': 'Millennium School',
        'मिलिनियम स्कूल': 'Millennium School',
        'मिलेनियम स्कूल - Dashboard': 'Millennium School - Dashboard',
        'मिलिनियम स्कूल - Dashboard': 'Millennium School - Dashboard',
        'मराठी नाव:': 'Marathi Name:',
        'इंग्रजी नाव:': 'English Name:',
        'विभाग माहिती': 'Department Information',
        'मुख्याधिकारी:': 'Principal:',
        'संपर्क:': 'Contact:',
        'ईमेल:': 'Email:',
        'मुख्य Logout': 'Logout',
        'इंग्रजी परीक्षा नावे': 'English exam names',
        'इंग्रजी परीक्षा प्रकार नावे संपादित करा': 'Edit English exam type names',
        'मराठी परीक्षा प्रकार तसेच राहतील. ही इंग्रजी नावे MES च्या report पानांवर दिसतील.': 'Marathi exam types stay unchanged. English names appear on MES report pages.',
        'मराठी परीक्षा प्रकार': 'Marathi exam type',
        'इंग्रजी प्रदर्शित नाव': 'English display name',
        'इंग्रजी नावे जतन करा': 'Save English names',
        'प्रत्येक परीक्षा प्रकारासाठी इंग्रजी नाव भरा.': 'Enter an English name for every exam type.',
        'इंग्रजी परीक्षा प्रकारांची नावे जतन झाली.': 'English exam type names saved.',
        'इंग्रजी परीक्षा प्रकारांची नावे जतन करता आली नाहीत.': 'Could not save English exam type names.',
        'शिक्षण विभाग व्यवस्थापन': 'Education Department Management',
        'शिक्षण विभाग': 'Education Department',
        'लेखा विभाग': 'Accounts Department',
        'सोशल मीडिया': 'Social Media',
        'प्रशासन': 'Administration',
        'स्टॉक रेकॉर्ड': 'Stock Records',
        'पर्यावरण': 'Environment',
        'मानव संसाधन': 'Human Resources',
        'शिक्षक व्यवस्थापन': 'Teacher Management',
        'विद्यार्थी व्यवस्थापन': 'Student Management',
        'शैक्षणिक': 'Academics',
        'उपस्थिती': 'Attendance',
        'शैक्षणिक अहवाल': 'Academic Reports',
        'विद्यार्थी उपस्थिती': 'Student Attendance',
        'शिक्षक उपस्थिती': 'Teacher Attendance',
        'दैनिक उपस्थिती': 'Daily Attendance',
        'उपस्थिती अहवाल': 'Attendance Report',
        'शैक्षणिक वर्ष': 'Academic Year',
        'संपूर्ण शैक्षणिक गतिविधी आणि साहित्य व्यवस्थापन': 'Academic Activities and Materials Management',
        'मुख्य पोर्टल': 'Main Portal',
        'मुख्य पृष्ठावर परत': 'Back to Main Page',
        'शिक्षण विभाग - विद्यार्थी कामगिरी व्यवस्थापन': 'Education Department - Student Performance Management',
        'स्वागत आहे, School Report System': 'Welcome to the School Report System',
        'फी भरलेले विद्यार्थी': 'Students with Fees Paid',
        'विद्यार्थी कामगिरी': 'Student Performance',
        'School Report System': 'School Report System'
    };
    const PRESERVED_NAMES = new Set([
        'राहुल पाटील', 'राहुल शर्मा', 'अमित शर्मा', 'अमित कुमार', 'अमित जोशी',
        'अमित देसाई', 'विजय शर्मा', 'संजय कुमार', 'संजय पाटील', 'प्रिया पाटील',
        'प्रिया शर्मा', 'रमेश पाटील', 'राज कुमार शर्मा', 'राजेश कुमार',
        'राम शर्मा', 'विकास कुमार', 'प्रणव जोशी', 'प्रदीप कुमार', 'प्रदीप शर्मा',
        'मीना देसाई', 'कविता शिंदे', 'आदित्य शिंदे', 'आशा पाटील',
        'अनिकेत शर्मा', 'अनिता खान', 'अनिता राजपूत', 'संदीप जोशी',
        'सुनिता पाटील', 'सुनीता शर्मा', 'साई पाटील'
    ]);

    const textRecords = new WeakMap();
    const attributeRecords = new WeakMap();
    let translations = {};
    let selectedLanguage = readLanguage();
    let observer = null;
    let switchSelect = null;
    let switchLabel = null;

    function readLanguage() {
        try {
            return localStorage.getItem(LANGUAGE_KEY) === 'en' ? 'en' : 'mr';
        } catch (_error) {
            return 'mr';
        }
    }

    function normalize(value) {
        return String(value || '').replace(/\u00a0/g, ' ').replace(/\s+/g, ' ').trim();
    }

    function lookup(source, parentElement) {
        const key = normalize(source);
        if (
            PRESERVED_NAMES.has(key) ||
            /^S\d{3}\s*[-–]/i.test(key) ||
            /(?:^|[ :])(?:श्री|श्रीमती|डॉ\.|प्रो\.)\s/u.test(key)
        ) return '';
        if (selectedLanguage === 'en' && window.MES_EXAM_TYPE_LABELS) {
            const examOption = parentElement && parentElement.closest('option[data-mes-exam-type-key]');
            const examTypeKey = examOption && examOption.dataset.mesExamTypeKey;
            const customExamName = window.MES_EXAM_TYPE_LABELS[examTypeKey || key];
            if (customExamName) return customExamName;
        }
        return MANUAL_TRANSLATIONS[key] || translations[key] || '';
    }

    async function loadTranslations() {
        try {
            const cached = localStorage.getItem(TRANSLATION_CACHE_KEY);
            if (cached) {
                const parsed = JSON.parse(cached);
                if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) return parsed;
            }
        } catch (_error) {
            // Fetch a fresh copy if browser storage is unavailable or invalid.
        }

        const response = await fetch('/static/js/mes-language-translations.json', {
            cache: 'no-store',
            credentials: 'same-origin'
        });
        if (!response.ok) throw new Error('Language file could not be loaded.');
        const parsed = await response.json();
        try {
            localStorage.setItem(TRANSLATION_CACHE_KEY, JSON.stringify(parsed));
        } catch (_error) {
            // The selector still works without a persistent translation cache.
        }
        return parsed;
    }

    async function loadCustomExamTypeLabels() {
        window.MES_EXAM_TYPE_LABELS = {};
        if (!isReportPage) return;
        try {
            const response = await fetch('/api/mes-exam-type-labels', {
                credentials: 'same-origin',
                headers: {'Accept': 'application/json'}
            });
            if (!response.ok) return;
            const data = await response.json();
            if (!data.success || !Array.isArray(data.labels)) return;
            window.MES_EXAM_TYPE_LABELS = Object.fromEntries(
                data.labels.map(label => [label.marathi_name, label.english_name])
            );
        } catch (_error) {
            // Use the built-in English labels if MES settings are unavailable.
        }
    }

    function isSkippedElement(element) {
        return !element ||
            element.matches('script, style, noscript, textarea, code, pre, input, [contenteditable="true"], [data-mes-language-switch]') ||
            Boolean(element.closest('[data-mes-language-switch]'));
    }

    function applyTextNode(node) {
        const parent = node.parentElement;
        if (!parent || isSkippedElement(parent)) return;

        const current = node.nodeValue || '';
        let record = textRecords.get(node);
        if (!record || current !== record.lastApplied) {
            record = { source: current, lastApplied: current };
            textRecords.set(node, record);
        }

        let next = record.source;
        if (selectedLanguage === 'en') {
            const translated = lookup(record.source, parent);
            if (translated) {
                const leading = (record.source.match(/^\s*/) || [''])[0];
                const trailing = (record.source.match(/\s*$/) || [''])[0];
                next = leading + translated + trailing;
            }
        }

        if (current !== next) node.nodeValue = next;
        record.lastApplied = next;
    }

    function applyAttributes(element) {
        if (isSkippedElement(element)) return;
        const names = ['placeholder', 'title', 'aria-label', 'alt'];
        let records = attributeRecords.get(element);
        if (!records) {
            records = new Map();
            attributeRecords.set(element, records);
        }

        names.forEach(function (name) {
            const current = element.getAttribute(name);
            if (current === null) return;
            let record = records.get(name);
            if (!record || current !== record.lastApplied) {
                record = { source: current, lastApplied: current };
                records.set(name, record);
            }
            const next = selectedLanguage === 'en'
                ? (lookup(record.source, element) || record.source)
                : record.source;
            if (current !== next) element.setAttribute(name, next);
            record.lastApplied = next;
        });
    }

    function translateTree(root) {
        if (!root) return;
        if (root.nodeType === Node.TEXT_NODE) {
            applyTextNode(root);
            return;
        }
        if (root.nodeType !== Node.ELEMENT_NODE || isSkippedElement(root)) return;

        applyAttributes(root);
        Array.from(root.childNodes).forEach(translateTree);
    }

    function setSwitchLabel() {
        if (switchLabel) {
            switchLabel.textContent = selectedLanguage === 'en' ? 'Language' : 'भाषा';
        }
    }

    function applyLanguage(language) {
        selectedLanguage = language === 'en' ? 'en' : 'mr';
        try {
            localStorage.setItem(LANGUAGE_KEY, selectedLanguage);
        } catch (_error) {
            // Keep the current selection for this page even if storage is unavailable.
        }
        document.documentElement.lang = selectedLanguage;
        if (document.body) document.body.dataset.mesLanguage = selectedLanguage;
        setSwitchLabel();
        translateTree(document.documentElement);
    }

    function addLanguageStyles() {
        const style = document.createElement('style');
        style.textContent = [
            'body[data-mes-language="en"] .tab-scroll-container { overflow-x: visible !important; }',
            'body[data-mes-language="en"] .tab-scroll-container > .nav-tabs.flex-nowrap { flex-wrap: wrap !important; min-width: 0 !important; }'
        ].join('\n');
        document.head.appendChild(style);
    }

    function addLanguageSelector() {
        const nav = document.querySelector(
            '.navbar-custom .container-fluid, .navbar-custom .container, nav.navbar .container-fluid, nav.navbar .container'
        );
        const target = nav && (
            nav.querySelector('.navbar-nav.ms-auto') ||
            nav.querySelector('.d-flex.align-items-center') ||
            nav
        );
        const host = target || document.body;
        const wrapper = document.createElement('div');
        wrapper.dataset.mesLanguageSwitch = 'true';
        wrapper.className = 'd-flex align-items-center gap-2 ms-2';
        wrapper.style.cssText = 'white-space:nowrap;position:relative;z-index:1051;';

        switchLabel = document.createElement('label');
        switchLabel.className = 'small fw-semibold text-white mb-0';
        switchLabel.htmlFor = 'mesLanguageSelect';
        switchLabel.textContent = selectedLanguage === 'en' ? 'Language' : 'भाषा';

        switchSelect = document.createElement('select');
        switchSelect.id = 'mesLanguageSelect';
        switchSelect.className = 'form-select form-select-sm';
        switchSelect.style.width = 'auto';
        switchSelect.setAttribute('aria-label', 'Language / भाषा');
        switchSelect.disabled = true;
        switchSelect.innerHTML = '<option value="en">English</option><option value="mr">मराठी</option>';
        switchSelect.value = selectedLanguage;
        switchSelect.addEventListener('change', function () {
            applyLanguage(switchSelect.value);
        });

        wrapper.appendChild(switchLabel);
        wrapper.appendChild(switchSelect);
        host.appendChild(wrapper);
    }

    function observeDynamicContent() {
        observer = new MutationObserver(function (records) {
            records.forEach(function (record) {
                if (record.type === 'childList') {
                    record.addedNodes.forEach(translateTree);
                } else if (record.type === 'characterData') {
                    applyTextNode(record.target);
                } else if (record.type === 'attributes') {
                    applyAttributes(record.target);
                }
            });
        });
        observer.observe(document.documentElement, {
            childList: true,
            characterData: true,
            attributes: true,
            attributeFilter: ['placeholder', 'title', 'aria-label', 'alt'],
            subtree: true
        });
    }

    async function initialize() {
        addLanguageStyles();
        addLanguageSelector();
        try {
            translations = await loadTranslations();
            await loadCustomExamTypeLabels();
            switchSelect.disabled = false;
            applyLanguage(selectedLanguage);
            observeDynamicContent();
        } catch (_error) {
            if (switchSelect) {
                switchSelect.disabled = true;
                switchSelect.title = 'Language support could not be loaded. Reload the page.';
            }
            if (switchLabel) switchLabel.textContent = 'भाषा उपलब्ध नाही';
            console.error('MES language support failed to load.');
        }
    }

    window.addEventListener('storage', function (event) {
        if (event.key === LANGUAGE_KEY && (event.newValue === 'en' || event.newValue === 'mr')) {
            selectedLanguage = event.newValue;
            document.documentElement.lang = selectedLanguage;
            if (document.body) document.body.dataset.mesLanguage = selectedLanguage;
            setSwitchLabel();
            translateTree(document.documentElement);
            if (switchSelect) switchSelect.value = selectedLanguage;
        }
    });

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initialize, { once: true });
    } else {
        initialize();
    }
})();
