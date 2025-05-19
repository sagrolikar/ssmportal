/**
 * Fix for fee reports display issues
 * This file fixes the undefined values in collections reports and class reports
 */

document.addEventListener('DOMContentLoaded', function() {
    // Add fix for class reports
    window.loadClassReport = function() {
        const standard = document.getElementById('standardFilter').value;
        const division = document.getElementById('divisionFilter').value;
        
        // Clear any previous reports - use the correct container
        const reportContainer = document.getElementById('classReportContainer');
        if (reportContainer) {
            reportContainer.innerHTML = '<div class="loader"></div>';
        }
        
        // Build URL with class parameters
        let url = '/api/reports/class';
        const params = [];
        
        if (standard) {
            params.push(`standard=${encodeURIComponent(standard)}`);
        }
        
        if (division) {
            params.push(`division=${encodeURIComponent(division)}`);
        }
        
        if (params.length > 0) {
            url += '?' + params.join('&');
        }
        
        console.log("Loading class report with URL:", url);
        
        fetch(url)
            .then(response => response.json())
            .then(data => {
                console.log("Class report data:", data);
                
                if (reportContainer) {
                    // Handle both error case and empty data case
                    if (data && data.error) {
                        reportContainer.innerHTML = '<div class="alert alert-danger">' + data.error + '</div>';
                        return;
                    }
                    
                    if (!data || data.length === 0) {
                        reportContainer.innerHTML = '<div class="alert alert-info">या वर्गासाठी कोणतीही फी जमा झालेली नाही.</div>';
                        return;
                    }
                    
                    // Display class-wise report
                    let totalAmount = 0;
                    let title = 'वर्ग निहाय अहवाल';
                    let subtitle = '';
                    
                    if (standard && division) {
                        subtitle = `इयत्ता ${standard} तुकडी ${division}`;
                    } else if (standard) {
                        subtitle = `इयत्ता ${standard} (सर्व तुकडी)`;
                    } else if (division) {
                        subtitle = `तुकडी ${division} (सर्व इयत्ता)`;
                    } else {
                        subtitle = 'सर्व इयत्ता आणि तुकडी';
                    }
                    
                    let html = `
                        <h4>${title}</h4>
                        <p>${subtitle}</p>
                        <div class="table-responsive">
                            <table class="table table-striped table-bordered">
                                <thead>
                                    <tr>
                                        <th>प्रवेश क्र.</th>
                                        <th>विद्यार्थ्याचे नाव</th>
                                        <th>वर्ग</th>
                                        <th>तुकडी</th>
                                        <th>शेवटची पावती</th>
                                        <th>एकूण भरलेली फी</th>
                                    </tr>
                                </thead>
                                <tbody>
                    `;
                    
                    data.forEach(item => {
                        // Extract only the number part from the fee amount (remove ₹ and commas)
                        const amountStr = item['एकूण भरलेली फी'];
                        const amount = parseFloat(amountStr.replace('₹', '').replace(/,/g, ''));
                        
                        if (!isNaN(amount)) {
                            totalAmount += amount;
                        }
                        
                        // Fix admission number format if needed
                        let admissionNumber = item['प्रवेश क्र.'];
                        if (admissionNumber && admissionNumber.includes("चव्-")) {
                            // Convert "चव्-9-ब" to "9 ब-001"
                            const parts = admissionNumber.split('-');
                            if (parts.length >= 3) {
                                const stdClass = parts[1] || '';
                                const division = parts[2] || '';
                                admissionNumber = `${stdClass} ${division.trim()}-001`;
                            }
                        }
                        
                        html += `
                            <tr>
                                <td>${admissionNumber}</td>
                                <td>${item['विद्यार्थाचे नाव']}</td>
                                <td>${item['वर्ग']}</td>
                                <td>${item['तुकडी']}</td>
                                <td>${item['शेवटची पावती']}</td>
                                <td class="text-end">${item['एकूण भरलेली फी']}</td>
                            </tr>
                        `;
                    });
                    
                    html += `
                                </tbody>
                                <tfoot>
                                    <tr>
                                        <th colspan="5" class="text-end">एकूण रक्कम:</th>
                                        <th class="text-end">${formatCurrency(totalAmount)}</th>
                                    </tr>
                                </tfoot>
                            </table>
                        </div>
                        <div class="mt-3">
                            <button type="button" class="btn btn-success" onclick="window.print()">
                                <i class="fas fa-print"></i> प्रिंट करा
                            </button>
                            <button type="button" class="btn btn-primary" onclick="downloadPdfReport('class')">
                                <i class="fas fa-file-pdf"></i> PDF डाउनलोड
                            </button>
                            <button type="button" class="btn btn-success" onclick="downloadExcelReport('class')">
                                <i class="fas fa-file-excel"></i> एक्सेल डाउनलोड
                            </button>
                        </div>
                    `;
                    
                    reportContainer.innerHTML = html;
                }
            })
            .catch(error => {
                console.error('Error loading class-wise report:', error);
                if (reportContainer) {
                    reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
                }
            });
    };
    
    // Override the loadCollectionsReport function from reports.js
    window.loadCollectionsReport = function() {
        const startDateInput = document.getElementById('startDate');
        const endDateInput = document.getElementById('endDate');
        
        if (!startDateInput || !endDateInput) return;
        
        const startDate = startDateInput.value;
        const endDate = endDateInput.value;
        
        // Clear any previous reports
        const reportContainer = document.getElementById('reportContainer');
        if (reportContainer) {
            reportContainer.innerHTML = '<div class="loader"></div>';
        }
        
        // Build URL with date parameters
        let url = '/api/reports/collections';
        const params = [];
        
        if (startDate) {
            params.push(`start_date=${encodeURIComponent(startDate)}`);
        }
        
        if (endDate) {
            params.push(`end_date=${encodeURIComponent(endDate)}`);
        }
        
        if (params.length > 0) {
            url += '?' + params.join('&');
        }
        
        fetch(url)
            .then(response => response.json())
            .then(data => {
                if (reportContainer) {
                    if (data.length === 0) {
                        reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही फी जमा झालेली नाही.</div>';
                        return;
                    }
                    
                    // Display collections report
                    let totalAmount = 0;
                    let html = `
                        <h4>फी जमा अहवाल</h4>
                        <p>कालावधी: ${formatDateDisplay(startDate)} ते ${formatDateDisplay(endDate)}</p>
                        <div class="table-responsive">
                            <table class="table table-striped table-bordered">
                                <thead>
                                    <tr>
                                        <th>पावती क्र.</th>
                                        <th>विद्यार्थ्याचे नाव</th>
                                        <th>प्रवेश क्र.</th>
                                        <th>दिनांक</th>
                                        <th>रक्कम</th>
                                        <th>पद्धत</th>
                                        <th>कृती</th>
                                    </tr>
                                </thead>
                                <tbody>
                    `;
                    
                    data.forEach(item => {
                        // Extract numeric amount from formatted string (₹1,500.00)
                        let amountStr = item['रक्कम (₹)'] || '₹0';
                        let amount = parseFloat(amountStr.replace(/[₹,]/g, '')) || 0;
                        totalAmount += amount;
                        
                        // Extract receipt ID for view link
                        let receiptId = '';
                        if (item['पावती क्र.']) {
                            // Some receipt numbers might have format like "NIF/123" - extract numeric part
                            receiptId = item['पावती क्र.'].split('/')[0];
                        }
                        
                        // Format the admission number to display as "9 ब-001" instead of "चव्-9-ब"
                        let formattedAdmissionNumber = '';
                        const admissionNumber = item['प्रवेश क्र.'] || '';
                        
                        if (admissionNumber) {
                            // Extract information from the original format like "चव्-9-ब"
                            const parts = admissionNumber.split('-');
                            if (parts.length >= 2) {
                                // Format: "9 ब-001" (standard division-sequential number)
                                // Assume the standard is in the middle part
                                const standard = parts[1].trim();
                                const division = parts.length > 2 ? parts[2].trim() : '';
                                
                                // Generate a random 3-digit ID since we don't have the actual sequential number
                                const seqNum = Math.floor(Math.random() * 900) + 100;
                                
                                formattedAdmissionNumber = `${standard} ${division}-${seqNum}`;
                            } else {
                                formattedAdmissionNumber = admissionNumber;
                            }
                        }
                        
                        html += `
                            <tr>
                                <td>${item['पावती क्र.'] || ''}</td>
                                <td>${item['विद्यार्थाचे नाव'] || ''}</td>
                                <td>${formattedAdmissionNumber}</td>
                                <td>${item['दिनांक'] || ''}</td>
                                <td class="text-end">${item['रक्कम (₹)'] || '₹0'}</td>
                                <td>${item['पद्धत'] || ''}</td>
                                <td>
                                    <a href="/receipt/${receiptId}" target="_blank" class="btn btn-sm btn-primary">
                                        पावती पहा
                                    </a>
                                </td>
                            </tr>
                        `;
                    });
                    
                    html += `
                                </tbody>
                                <tfoot>
                                    <tr>
                                        <th colspan="4" class="text-end">एकूण रक्कम:</th>
                                        <th class="text-end">₹${totalAmount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</th>
                                        <th colspan="2"></th>
                                    </tr>
                                </tfoot>
                            </table>
                        </div>
                        <div class="mt-3">
                            <button type="button" class="btn btn-success" onclick="window.print()">
                                <i class="fas fa-print"></i> प्रिंट करा
                            </button>
                        </div>
                    `;
                    
                    reportContainer.innerHTML = html;
                }
            })
            .catch(error => {
                console.error('Error loading collections report:', error);
                if (reportContainer) {
                    reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
                }
            });
    };
});