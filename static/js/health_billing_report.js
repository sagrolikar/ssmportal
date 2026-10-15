(function () {
    'use strict';

    let currentPage = 1;
    let totalPages = 1;
    let searchTimer = null;

    function reportElements() {
        return {
            entry: document.getElementById('healthBillingEntryView'),
            report: document.getElementById('healthBillingReportView'),
            reportMain: document.getElementById('healthBillingReportMain'),
            details: document.getElementById('healthBillingStudentDetails'),
            search: document.getElementById('healthBillingReportSearch'),
            hostel: document.getElementById('healthBillingReportHostel'),
            status: document.getElementById('healthBillingReportStatus'),
            summary: document.getElementById('healthBillingReportSummary'),
            message: document.getElementById('healthBillingReportMessage'),
            rows: document.getElementById('healthBillingReportRows'),
            pages: document.getElementById('healthBillingReportPages'),
            selectPage: document.getElementById('healthBillingSelectPage'),
            paidButton: document.getElementById('healthBillingMarkPaidButton'),
            detailsName: document.getElementById('healthBillingDetailsName'),
            detailsSummary: document.getElementById('healthBillingDetailsSummary'),
            detailsMessage: document.getElementById('healthBillingDetailsMessage'),
            detailsRows: document.getElementById('healthBillingDetailsRows')
        };
    }

    function setReportMessage(message, kind) {
        const box = reportElements().message;
        if (!box) return;
        box.className = message
            ? `small mb-2 text-${kind === 'danger' ? 'danger' : kind === 'success' ? 'success' : 'muted'}`
            : 'small mb-2';
        box.textContent = message || '';
    }

    function reportUrl(page, perPage) {
        const el = reportElements();
        const params = new URLSearchParams({
            report: '1',
            year: String(healthBillingAcademicYear || window._hstYear || '2026-27'),
            page: String(page),
            per_page: String(perPage || 20),
            q: el.search ? el.search.value.trim() : '',
            hostel: el.hostel ? el.hostel.value : '',
            status: el.status ? el.status.value : 'all'
        });
        return '/api/santha/health/billing?' + params.toString();
    }

    async function fetchReportPage(page, perPage) {
        const response = await fetch(reportUrl(page, perPage), {cache: 'no-store'});
        const payload = await response.json();
        if (!response.ok || !payload.success) {
            throw new Error(payload.error || 'Billing report लोड झाला नाही');
        }
        return payload;
    }

    function updatePaidButton() {
        const el = reportElements();
        if (!el.paidButton) return;
        const count = document.querySelectorAll(
            '#healthBillingReportRows .health-billing-select:checked'
        ).length;
        el.paidButton.disabled = count === 0;
        el.paidButton.innerHTML = count
            ? `<i class="fas fa-check-circle me-1"></i> ${count} निवडलेले विद्यार्थी Paid करा`
            : '<i class="fas fa-check-circle me-1"></i> निवडलेल्या विद्यार्थ्यांची बाकी बिले Paid करा';
    }

    function appendStatusCell(row, status) {
        const cell = row.insertCell();
        const badge = document.createElement('span');
        badge.className = status === 'paid'
            ? 'badge bg-success'
            : status === 'mixed' ? 'badge bg-info text-dark' : 'badge bg-warning text-dark';
        badge.textContent = status === 'paid'
            ? 'Paid'
            : status === 'mixed' ? 'काही Paid / काही बाकी' : 'बाकी';
        cell.appendChild(badge);
    }

    function renderReportRows(payload) {
        const el = reportElements();
        if (!el.rows) return;
        el.rows.replaceChildren();
        const students = Array.isArray(payload.students) ? payload.students : [];

        if (!students.length) {
            const row = el.rows.insertRow();
            const cell = row.insertCell();
            cell.colSpan = 7;
            cell.className = 'text-center text-muted py-3';
            cell.textContent = 'या शोध/फिल्टरमध्ये बिले सापडली नाहीत.';
        } else {
            students.forEach((student, index) => {
                const row = el.rows.insertRow();
                const checkCell = row.insertCell();
                checkCell.className = 'text-center';
                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.className = 'health-billing-select';
                checkbox.value = String(student.student_key);
                checkbox.disabled = Number(student.unpaid_count || 0) === 0;
                checkbox.setAttribute('aria-label', `${student.student_name} विद्यार्थी Paid करा`);
                checkbox.addEventListener('change', updatePaidButton);
                checkCell.appendChild(checkbox);

                row.insertCell().textContent = String(((payload.page - 1) * payload.per_page) + index + 1);
                const nameCell = row.insertCell();
                const nameButton = document.createElement('button');
                nameButton.type = 'button';
                nameButton.className = 'btn btn-link btn-sm p-0 text-start fw-semibold';
                nameButton.textContent = student.student_name || '—';
                nameButton.dataset.studentKey = student.student_key;
                nameButton.addEventListener('click', () =>
                    window.healthBillingOpenStudentDetails(student.student_key));
                nameCell.appendChild(nameButton);
                row.insertCell().textContent = student.hostel_name || '—';
                const visits = row.insertCell();
                visits.className = 'text-center';
                visits.textContent = String(student.bill_count || 0);
                const amount = row.insertCell();
                amount.className = 'text-end';
                amount.textContent = Number(student.total_amount || 0).toLocaleString('en-IN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
                appendStatusCell(row, student.status || 'unpaid');
            });
        }

        const elPageCheck = el.selectPage;
        if (elPageCheck) {
            elPageCheck.checked = false;
            elPageCheck.disabled = !students.some(student => Number(student.unpaid_count || 0) > 0);
        }
        if (el.summary) {
            const amount = Number(payload.total_amount || 0).toLocaleString('en-IN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
            el.summary.textContent = `एकूण ${payload.total || 0} विद्यार्थी · ${payload.total_bills || 0} बिल नोंदी · ₹ ${amount} · पान ${payload.page} / ${payload.pages}`;
        }
        currentPage = payload.page || 1;
        totalPages = payload.pages || 1;
        renderPagination();
        updatePaidButton();
    }

    function renderPagination() {
        const list = reportElements().pages;
        if (!list) return;
        list.replaceChildren();

        function addButton(label, page, disabled, active, ariaLabel) {
            const item = document.createElement('li');
            item.className = `page-item${disabled ? ' disabled' : ''}${active ? ' active' : ''}`;
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'page-link';
            button.textContent = label;
            button.disabled = disabled;
            if (ariaLabel) button.setAttribute('aria-label', ariaLabel);
            if (!disabled && !active) {
                button.addEventListener('click', () => loadReport(page));
            }
            item.appendChild(button);
            list.appendChild(item);
        }

        addButton('‹', currentPage - 1, currentPage <= 1, false, 'मागील पान');
        const first = Math.max(1, currentPage - 2);
        const last = Math.min(totalPages, currentPage + 2);
        if (first > 1) {
            addButton('1', 1, false, false, 'पान 1');
            if (first > 2) {
                const dots = document.createElement('li');
                dots.className = 'page-item disabled';
                dots.innerHTML = '<span class="page-link">…</span>';
                list.appendChild(dots);
            }
        }
        for (let page = first; page <= last; page += 1) {
            addButton(String(page), page, false, page === currentPage, `पान ${page}`);
        }
        if (last < totalPages) {
            if (last < totalPages - 1) {
                const dots = document.createElement('li');
                dots.className = 'page-item disabled';
                dots.innerHTML = '<span class="page-link">…</span>';
                list.appendChild(dots);
            }
            addButton(String(totalPages), totalPages, false, false, `पान ${totalPages}`);
        }
        addButton('›', currentPage + 1, currentPage >= totalPages, false, 'पुढील पान');
    }

    async function loadReport(page) {
        const el = reportElements();
        if (!el.rows) return;
        setReportMessage('', '');
        if (el.summary) el.summary.textContent = 'नोंदी लोड होत आहेत…';
        if (el.rows) {
            const row = el.rows.insertRow();
            const cell = row.insertCell();
            cell.colSpan = 7;
            cell.className = 'text-center text-muted py-3';
            cell.textContent = 'नोंदी लोड होत आहेत…';
        }
        if (el.paidButton) el.paidButton.disabled = true;
        if (el.selectPage) el.selectPage.checked = false;
        try {
            const payload = await fetchReportPage(page || 1, 20);
            renderReportRows(payload);
        } catch (error) {
            el.rows.replaceChildren();
            const row = el.rows.insertRow();
            const cell = row.insertCell();
            cell.colSpan = 7;
            cell.className = 'text-center text-danger py-3';
            cell.textContent = error.message;
            if (el.summary) el.summary.textContent = '';
            if (el.pages) el.pages.replaceChildren();
        }
    }

    function populateHostelFilter() {
        const select = reportElements().hostel;
        if (!select) return;
        const selected = select.value;
        select.replaceChildren(new Option('सर्व वसतिगृहे', ''));
        (Array.isArray(healthBillingHostelNames) ? healthBillingHostelNames : [])
            .forEach(name => select.add(new Option(name, name)));
        if (Array.from(select.options).some(option => option.value === selected)) {
            select.value = selected;
        }
    }

    window.healthBillingOpenReport = async function () {
        const el = reportElements();
        if (!el.entry || !el.report) return;
        el.entry.style.display = 'none';
        el.report.style.display = 'block';
        if (el.reportMain) el.reportMain.style.display = 'block';
        if (el.details) el.details.style.display = 'none';
        healthBillingAcademicYear = String(healthBillingAcademicYear || window._hstYear || '2026-27');
        if (typeof healthBillingSyncYearControls === 'function') {
            healthBillingSyncYearControls();
        }
        try {
            if (!Array.isArray(healthBillingHostelNames) || healthBillingHostelNames.length === 0) {
                await healthBillingLoadData();
            }
            populateHostelFilter();
            await loadReport(1);
        } catch (error) {
            setReportMessage(error.message, 'danger');
        }
    };

    window.healthBillingCloseReport = function () {
        const el = reportElements();
        if (el.report) el.report.style.display = 'none';
        if (el.entry) el.entry.style.display = 'block';
    };

    window.healthBillingBackToReport = function () {
        const el = reportElements();
        if (el.details) el.details.style.display = 'none';
        if (el.reportMain) el.reportMain.style.display = 'block';
    };

    function formatRecordedAt(value) {
        if (!value) return '—';
        const utcValue = value.endsWith('Z') ? value : `${value}Z`;
        const date = new Date(utcValue);
        if (Number.isNaN(date.getTime())) return value;
        return new Intl.DateTimeFormat('mr-IN', {
            dateStyle: 'medium',
            timeStyle: 'short'
        }).format(date);
    }

    window.healthBillingOpenStudentDetails = async function (studentKey) {
        const el = reportElements();
        if (!el.details || !el.reportMain || !el.detailsRows) return;
        el.reportMain.style.display = 'none';
        el.details.style.display = 'block';
        el.detailsRows.replaceChildren();
        if (el.detailsName) el.detailsName.textContent = 'तपशील लोड होत आहेत…';
        if (el.detailsSummary) el.detailsSummary.textContent = '';
        if (el.detailsMessage) el.detailsMessage.textContent = '';
        try {
            const params = new URLSearchParams({
                details: '1',
                year: String(healthBillingAcademicYear || window._hstYear || '2026-27'),
                group_id: String(studentKey || '')
            });
            const response = await fetch(`/api/santha/health/billing?${params}`, {cache: 'no-store'});
            const result = await response.json();
            if (!response.ok || !result.success) {
                throw new Error(result.error || 'विद्यार्थ्याचा तपशील मिळाला नाही');
            }
            if (el.detailsName) el.detailsName.textContent = result.student_name || '—';
            if (el.detailsSummary) {
                const total = Number(result.total_amount || 0).toLocaleString('en-IN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
                const paid = Number(result.paid_amount || 0).toLocaleString('en-IN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
                const unpaid = Number(result.unpaid_amount || 0).toLocaleString('en-IN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
                el.detailsSummary.textContent =
                    `${result.hostel_name || 'वसतिगृह नाही'} · ${result.bill_count} वेळा/बिल नोंदी · एकूण ₹ ${total} · Paid ₹ ${paid} · बाकी ₹ ${unpaid}`;
            }
            const bills = Array.isArray(result.bills) ? result.bills : [];
            if (!bills.length) {
                const row = el.detailsRows.insertRow();
                const cell = row.insertCell();
                cell.colSpan = 5;
                cell.className = 'text-center text-muted py-3';
                cell.textContent = 'या विद्यार्थ्याच्या बिल नोंदी नाहीत.';
                return;
            }
            bills.forEach(bill => {
                const row = el.detailsRows.insertRow();
                row.insertCell().textContent = bill.bill_date || '—';
                row.insertCell().textContent = formatRecordedAt(bill.created_at);
                const note = row.insertCell();
                note.style.whiteSpace = 'pre-wrap';
                note.textContent = bill.note || 'टिपणी नाही';
                const amount = row.insertCell();
                amount.className = 'text-end';
                amount.textContent = Number(bill.amount || 0).toLocaleString('en-IN', {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2
                });
                appendStatusCell(row, bill.is_paid ? 'paid' : 'unpaid');
            });
        } catch (error) {
            if (el.detailsName) el.detailsName.textContent = 'तपशील उपलब्ध नाहीत';
            if (el.detailsMessage) {
                el.detailsMessage.className = 'small mb-2 text-danger';
                el.detailsMessage.textContent = error.message;
            }
        }
    };

    window.healthBillingMarkSelectedPaid = async function () {
        const el = reportElements();
        const groupIds = Array.from(document.querySelectorAll(
            '#healthBillingReportRows .health-billing-select:checked'
        )).map(checkbox => checkbox.value);
        if (!groupIds.length) return;
        const confirmed = window.confirm(
            `${groupIds.length} निवडलेल्या विद्यार्थ्यांची सर्व बाकी बिले Paid म्हणून नोंदवायची?`
        );
        if (!confirmed) return;

        if (el.paidButton) el.paidButton.disabled = true;
        setReportMessage('Paid स्थिती जतन होत आहे…', 'muted');
        try {
            const response = await fetch('/api/santha/health/billing', {
                method: 'PATCH',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    academic_year: String(healthBillingAcademicYear || window._hstYear || '2026-27'),
                    group_ids: groupIds
                })
            });
            const result = await response.json();
            if (!response.ok || !result.success) {
                throw new Error(result.error || 'Paid स्थिती जतन झाली नाही');
            }
            setReportMessage(
                `${result.students || groupIds.length} विद्यार्थ्यांची ${result.updated} बाकी बिल नोंदी Paid झाल्या.`,
                'success'
            );
            await loadReport(currentPage);
            await healthBillingLoadData();
        } catch (error) {
            setReportMessage(error.message, 'danger');
            updatePaidButton();
        }
    };

    function escapeHtml(value) {
        return String(value == null ? '' : value).replace(/[&<>"']/g, char => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#39;'
        })[char]);
    }

    function getReportFilters() {
        const el = reportElements();
        return {
            query: el.search ? el.search.value.trim() : '',
            hostel: el.hostel ? el.hostel.value : '',
            status: el.status ? el.status.value : 'all'
        };
    }

    window.healthBillingExportExcel = function () {
        const url = new URL(reportUrl(1, 200), window.location.origin);
        url.searchParams.set('format', 'xlsx');
        window.location.assign(url.toString());
    };

    window.healthBillingPreviewReport = async function () {
        const preview = window.open('', '_blank');
        if (!preview) {
            setReportMessage('Preview साठी नवीन tab उघडता आला नाही. Browser मध्ये pop-ups परवानगी द्या.', 'danger');
            return;
        }
        preview.document.open();
        preview.document.write('<!doctype html><html lang="mr"><meta charset="utf-8"><title>Billing report</title><body style="font-family:sans-serif;padding:24px">Report तयार होत आहे…</body></html>');
        preview.document.close();

        try {
            const filters = getReportFilters();
            const firstPage = await fetchReportPage(1, 200);
            const records = firstPage.students.slice();
            for (let page = 2; page <= firstPage.pages; page += 1) {
                const pageData = await fetchReportPage(page, 200);
                records.push(...pageData.students);
            }
            const paidTotal = records.reduce((sum, student) =>
                sum + Number(student.paid_amount || 0), 0);
            const unpaidTotal = records.reduce((sum, student) =>
                sum + Number(student.unpaid_amount || 0), 0);
            const billCount = records.reduce((sum, student) =>
                sum + Number(student.bill_count || 0), 0);
            const fmt = value => Number(value || 0).toLocaleString('en-IN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
            const statusLabel = filters.status === 'paid' ? 'Paid विद्यार्थी' :
                filters.status === 'unpaid' ? 'बाकी असलेले विद्यार्थी' : 'सर्व विद्यार्थी';
            const rows = records.map((student, index) => {
                const status = student.status === 'paid' ? 'Paid' :
                    student.status === 'mixed' ? 'काही Paid / काही बाकी' : 'बाकी';
                return `
                <tr>
                    <td>${index + 1}</td>
                    <td>${escapeHtml(student.student_name)}</td>
                    <td>${escapeHtml(student.hostel_name)}</td>
                    <td class="number">${student.bill_count}</td>
                    <td>${escapeHtml(student.latest_bill_date || '—')}</td>
                    <td class="number">${fmt(student.total_amount)}</td>
                    <td class="number">${fmt(student.paid_amount)}</td>
                    <td class="number">${fmt(student.unpaid_amount)}</td>
                    <td>${status}</td>
                </tr>
            `;
            }).join('');
            const generated = `
                <!doctype html>
                <html lang="mr">
                <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <title>संजीवनी आरोग्य — Billing Report</title>
                    <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap" rel="stylesheet">
                    <style>
                        @page { size: A4 portrait; margin: 12mm; }
                        body { color:#17212b; font:13px 'Noto Sans Devanagari',Arial,sans-serif; }
                        header { border-bottom:2px solid #198754; margin-bottom:14px; padding-bottom:10px; }
                        h1 { font-size:20px; margin:0 0 6px; }
                        .meta { color:#495057; margin:3px 0; }
                        .summary { display:flex; gap:12px; margin:12px 0; }
                        .summary div { border:1px solid #ced4da; border-radius:6px; flex:1; padding:8px; }
                        table { border-collapse:collapse; width:100%; }
                        th,td { border:1px solid #9aa4ad; padding:6px 7px; text-align:left; }
                        th { background:#e9f1f8; }
                        td.number, th.number { text-align:right; }
                        tfoot td { font-weight:700; background:#f3f6f8; }
                        .no-print { background:#0d6efd; border:0; border-radius:5px; color:#fff; cursor:pointer; font:inherit; margin:0 0 14px; padding:9px 15px; }
                        @media print { .no-print { display:none; } }
                    </style>
                </head>
                <body>
                    <button class="no-print" onclick="window.print()">Print करा</button>
                    <header>
                        <h1>संजीवनी आरोग्य — विद्यार्थी Billing Report</h1>
                        <div class="meta">शैक्षणिक वर्ष: ${escapeHtml(healthBillingAcademicYear)}</div>
                        <div class="meta">यादी: ${escapeHtml(statusLabel)} · विद्यार्थी: ${records.length} · बिल नोंदी: ${billCount}</div>
                        ${filters.hostel ? `<div class="meta">वसतिगृह: ${escapeHtml(filters.hostel)}</div>` : ''}
                        ${filters.query ? `<div class="meta">शोध: ${escapeHtml(filters.query)}</div>` : ''}
                    </header>
                    <div class="summary">
                        <div>एकूण बिल रक्कम: ₹ ${fmt(paidTotal + unpaidTotal)}</div>
                        <div>Paid: ₹ ${fmt(paidTotal)}</div>
                        <div>बाकी: ₹ ${fmt(unpaidTotal)}</div>
                    </div>
                    <table>
                        <thead><tr><th>क्र.</th><th>विद्यार्थी</th><th>वसतिगृह</th><th class="number">वेळा</th><th>शेवटचे बिल दिनांक</th><th class="number">एकूण (₹)</th><th class="number">Paid (₹)</th><th class="number">बाकी (₹)</th><th>स्थिती</th></tr></thead>
                        <tbody>${rows || '<tr><td colspan="9">या फिल्टरमध्ये नोंदी नाहीत.</td></tr>'}</tbody>
                        <tfoot><tr><td colspan="3">एकूण ${records.length} विद्यार्थी · ${billCount} बिल नोंदी</td><td class="number">${billCount}</td><td></td><td class="number">₹ ${fmt(paidTotal + unpaidTotal)}</td><td class="number">₹ ${fmt(paidTotal)}</td><td class="number">₹ ${fmt(unpaidTotal)}</td><td></td></tr></tfoot>
                    </table>
                </body>
                </html>
            `;
            preview.document.open();
            preview.document.write(generated);
            preview.document.close();
        } catch (error) {
            preview.document.body.textContent = error.message;
            setReportMessage(error.message, 'danger');
        }
    };

    document.addEventListener('DOMContentLoaded', function () {
        const el = reportElements();
        if (el.search) {
            el.search.addEventListener('input', function () {
                clearTimeout(searchTimer);
                searchTimer = setTimeout(() => loadReport(1), 300);
            });
        }
        if (el.hostel) el.hostel.addEventListener('change', () => loadReport(1));
        if (el.status) el.status.addEventListener('change', () => loadReport(1));
        if (el.selectPage) {
            el.selectPage.addEventListener('change', function () {
                document.querySelectorAll('#healthBillingReportRows .health-billing-select:not(:disabled)')
                    .forEach(checkbox => { checkbox.checked = el.selectPage.checked; });
                updatePaidButton();
            });
        }
    });
})();
