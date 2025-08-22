// Reports JavaScript for the Fee Management System

document.addEventListener('DOMContentLoaded', function() {
    // Set default date ranges to current month
    setDefaultDateRange();
    
    // Load dynamic classes and divisions for reports
    loadClassesAndDivisionsForReports();
    
    // Don't auto-load collections report on page load
    
    // Setup date filter form submission
    const dateFilterForm = document.getElementById('dateFilterForm');
    if (dateFilterForm) {
        dateFilterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loadCollectionsReport();
        });
    }
    
    // Setup fee types report button
    const feeTypesReportBtn = document.getElementById('feeTypesReportBtn');
    if (feeTypesReportBtn) {
        feeTypesReportBtn.addEventListener('click', function() {
            loadFeeTypesReport();
        });
    }
    
    // Setup class report form submission
    const classReportForm = document.getElementById('classReportForm');
    if (classReportForm) {
        classReportForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loadClassReport();
        });
    }
    
    // Setup regular fee report form submission
    const regularFeeReportForm = document.getElementById('regularFeeReportForm');
    if (regularFeeReportForm) {
        regularFeeReportForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loadRegularFeeReport();
        });
    }
    
    // Setup package fee report form submission
    const packageFeeReportForm = document.getElementById('packageFeeReportForm');
    if (packageFeeReportForm) {
        packageFeeReportForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loadPackageFeeReport();
        });
    }
    
    // Setup online payments report form submission
    const onlinePaymentsFilterForm = document.getElementById('onlinePaymentsFilterForm');
    if (onlinePaymentsFilterForm) {
        onlinePaymentsFilterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            loadOnlinePaymentsReport();
        });
    }
    
    // Setup PDF report download buttons
    document.querySelectorAll('.download-pdf-report').forEach(function(button) {
        button.addEventListener('click', function() {
            const reportType = this.dataset.reportType;
            downloadPdfReport(reportType);
        });
    });
    
    // Setup Excel report download buttons
    document.querySelectorAll('.download-excel-report').forEach(function(button) {
        button.addEventListener('click', function() {
            const reportType = this.dataset.reportType;
            downloadExcelReport(reportType);
        });
    });
    
    // Add report tab change events
    document.querySelectorAll('button[data-bs-toggle="tab"]').forEach(function(tab) {
        tab.addEventListener('shown.bs.tab', function(e) {
            if (e.target.id === 'monthly-report-tab') {
                loadCollectionsReport();
            } else if (e.target.id === 'class-report-tab') {
                // Clear report container when switching to class report tab
                const reportContainer = document.getElementById('reportContainer');
                if (reportContainer) {
                    reportContainer.innerHTML = '<div class="alert alert-info">कृपया वर्ग निवडा आणि अहवाल दाखवा बटन क्लिक करा</div>';
                }
            }
        });
    });
});

// Function to set default date range to current year (to ensure all data is visible)
function setDefaultDateRange() {
    const today = new Date();
    // Use first day of the year instead of first day of month - to show all data
    const firstDay = new Date(today.getFullYear(), 0, 1);
    // Use last day of the year instead of last day of month - to show all data
    const lastDay = new Date(today.getFullYear(), 11, 31);
    
    const startDateInput = document.getElementById('startDate');
    const endDateInput = document.getElementById('endDate');
    
    if (startDateInput) {
        startDateInput.value = formatDateForInput(firstDay);
    }
    
    if (endDateInput) {
        endDateInput.value = formatDateForInput(lastDay);
    }
    
    console.log("Date range set to full year:", firstDay, "to", lastDay);
}

// Function to format date for input field (YYYY-MM-DD)
function formatDateForInput(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    
    return `${year}-${month}-${day}`;
}

// Function to load collections report
function loadCollectionsReport() {
    console.log("Loading collections report...");
    const startDateInput = document.getElementById('startDate');
    const endDateInput = document.getElementById('endDate');
    
    if (!startDateInput || !endDateInput) {
        console.error("Date inputs not found");
        return;
    }
    
    const startDate = startDateInput.value;
    const endDate = endDateInput.value;
    
    console.log("Date range:", startDate, "to", endDate);
    
    // Clear any previous reports - use the correct container ID
    const reportContainer = document.getElementById('monthlyReportContainer');
    if (reportContainer) {
        reportContainer.innerHTML = '<div class="loader"></div>';
        console.log("Monthly report container found and cleared");
    } else {
        console.error("Monthly report container not found");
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
                                    <th>इयत्ता</th>
                                    <th>दिनांक</th>
                                    <th>रक्कम</th>
                                    <th>पद्धत</th>
                                    <th>कृती</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                data.forEach(item => {
                    totalAmount += item.total_amount;
                    
                    html += `
                        <tr>
                            <td>${item.receipt_id}</td>
                            <td>${item.student_name}</td>
                            <td>${item.standard} ${item.division}</td>
                            <td>${item.payment_date}</td>
                            <td class="text-end">${formatCurrency(item.total_amount)}</td>
                            <td>${item.payment_mode}</td>
                            <td>
                                <a href="/receipt/${item.receipt_id}" target="_blank" class="btn btn-sm btn-primary">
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
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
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
}

// Function to load fee types report
function loadFeeTypesReport() {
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
    let url = '/api/reports/fee_types';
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
                
                // Display fee types report
                let totalAmount = 0;
                let html = `
                    <h4>फी प्रकार अहवाल</h4>
                    <p>कालावधी: ${formatDateDisplay(startDate)} ते ${formatDateDisplay(endDate)}</p>
                    <div class="table-responsive">
                        <table class="table table-striped table-bordered">
                            <thead>
                                <tr>
                                    <th>फी प्रकार</th>
                                    <th>एकूण रक्कम</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                data.forEach(item => {
                    totalAmount += item.total;
                    
                    html += `
                        <tr>
                            <td>${item.name}</td>
                            <td class="text-end">${formatCurrency(item.total)}</td>
                        </tr>
                    `;
                });
                
                html += `
                            </tbody>
                            <tfoot>
                                <tr>
                                    <th class="text-end">एकूण रक्कम:</th>
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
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
            console.error('Error loading fee types report:', error);
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
            }
        });
}

// Function to format date for display (DD-MM-YYYY)
function formatDateDisplay(dateString) {
    if (!dateString) return '';
    
    const parts = dateString.split('-');
    if (parts.length !== 3) return dateString;
    
    return `${parts[2]}-${parts[1]}-${parts[0]}`;
}

// Function to load class-wise report
function loadClassReport() {
    console.log("Loading class report...");
    const standardFilter = document.getElementById('standardFilter');
    const divisionFilter = document.getElementById('divisionFilter');
    
    if (!standardFilter || !divisionFilter) {
        console.error("Standard or division filter not found");
        return;
    }
    
    const standard = standardFilter.value;
    const division = divisionFilter.value;
    
    console.log("Selected standard:", standard, "division:", division);
    
    // Clear any previous reports
    const reportContainer = document.getElementById('reportContainer');
    if (reportContainer) {
        reportContainer.innerHTML = '<div class="text-center p-5">' +
            '<div class="spinner-border text-primary mb-3" style="width: 3rem; height: 3rem;" role="status"></div>' +
            '<p class="h5 text-primary">अहवाल लोड होत आहे...</p>' +
            '<p class="text-muted">कृपया थोडा वेळ थांबा, मोठ्या डेटासाठी अधिक वेळ लागू शकतो</p>' +
            '</div>';
    } else {
        console.error("Report container not found");
    }
    
    // Build URL with class parameters
    let url = '/api/reports/class';
    const params = [];
    
    if (standard) {
        params.push(`standard=${encodeURIComponent(standard)}`);
        console.log("Adding standard parameter:", standard);
    }
    
    if (division) {
        params.push(`division=${encodeURIComponent(division)}`);
        console.log("Adding division parameter:", division);
    }
    
    if (params.length > 0) {
        url += '?' + params.join('&');
    }
    
    console.log("Loading class report with URL:", url);
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (reportContainer) {
                console.log("Class report data:", data);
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
                
                console.log("Report title:", title);
                console.log("Report subtitle:", subtitle);
                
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
                    
                    html += `
                        <tr>
                            <td>${item['प्रवेश क्र.']}</td>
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
                                    <th colspan="4" class="text-end">एकूण रक्कम:</th>
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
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
            console.error('Error loading class-wise report:', error);
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
            }
        });
}

// Function to download PDF report
function downloadPdfReport(reportType) {
    let url = '/api/reports/pdf?type=' + reportType;
    
    // Add parameters based on the report type
    if (reportType === 'collections') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    } else if (reportType === 'class') {
        const standard = document.getElementById('standardFilter').value;
        const division = document.getElementById('divisionFilter').value;
        
        if (standard) {
            url += '&standard=' + encodeURIComponent(standard);
        }
        
        if (division) {
            url += '&division=' + encodeURIComponent(division);
        }
    } else if (reportType === 'regular-fee') {
        const startDate = document.getElementById('regularStartDate').value;
        const endDate = document.getElementById('regularEndDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    } else if (reportType === 'package-fee') {
        const startDate = document.getElementById('packageStartDate').value;
        const endDate = document.getElementById('packageEndDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    }
    
    // Open the URL in a new tab (or download directly)
    window.open(url, '_blank');
}

// Function to download Excel report
function downloadExcelReport(reportType) {
    let url = '/api/reports/export?type=' + reportType;
    
    // Add parameters based on the report type
    if (reportType === 'collections') {
        const startDate = document.getElementById('startDate').value;
        const endDate = document.getElementById('endDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    } else if (reportType === 'class') {
        const standard = document.getElementById('standardFilter').value;
        const division = document.getElementById('divisionFilter').value;
        
        if (standard) {
            url += '&standard=' + encodeURIComponent(standard);
        }
        
        if (division) {
            url += '&division=' + encodeURIComponent(division);
        }
    } else if (reportType === 'regular-fee') {
        const startDate = document.getElementById('regularStartDate').value;
        const endDate = document.getElementById('regularEndDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    } else if (reportType === 'package-fee') {
        const startDate = document.getElementById('packageStartDate').value;
        const endDate = document.getElementById('packageEndDate').value;
        
        if (startDate) {
            url += '&start_date=' + encodeURIComponent(startDate);
        }
        
        if (endDate) {
            url += '&end_date=' + encodeURIComponent(endDate);
        }
    }
    
    // Open the URL in a new tab (or download directly)
    window.open(url, '_blank');
}

// Function to load regular fee report
function loadRegularFeeReport() {
    const startDateInput = document.getElementById('regularStartDate');
    const endDateInput = document.getElementById('regularEndDate');
    
    if (!startDateInput || !endDateInput) return;
    
    const startDate = startDateInput.value;
    const endDate = endDateInput.value;
    
    // Clear any previous reports
    const reportContainer = document.getElementById('reportContainer');
    if (reportContainer) {
        reportContainer.innerHTML = '<div class="loader"></div>';
    }
    
    // Build URL with date parameters
    let url = '/api/reports/fee_types';
    const params = [];
    
    if (startDate) {
        params.push(`start_date=${encodeURIComponent(startDate)}`);
    }
    
    if (endDate) {
        params.push(`end_date=${encodeURIComponent(endDate)}`);
    }
    
    params.push(`category=नियमित फी`);
    
    if (params.length > 0) {
        url += '?' + params.join('&');
    }
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (reportContainer) {
                if (data.length === 0) {
                    reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही नियमित फी जमा झालेली नाही.</div>';
                    return;
                }
                
                // Display regular fee types report
                let totalAmount = 0;
                let html = `
                    <h4>नियमित फी अहवाल</h4>
                    <p>कालावधी: ${formatDateDisplay(startDate)} ते ${formatDateDisplay(endDate)}</p>
                    <div class="table-responsive">
                        <table class="table table-striped table-bordered">
                            <thead>
                                <tr>
                                    <th>फी प्रकार</th>
                                    <th>एकूण रक्कम</th>
                                    <th>पावत्यांची संख्या</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                data.forEach(item => {
                    totalAmount += item.total;
                    
                    html += `
                        <tr>
                            <td>${item.name}</td>
                            <td class="text-end">${formatCurrency(item.total)}</td>
                            <td class="text-center">${item.count}</td>
                        </tr>
                    `;
                });
                
                html += `
                            </tbody>
                            <tfoot>
                                <tr>
                                    <th class="text-end">एकूण रक्कम:</th>
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
                                    <th></th>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                    <div class="mt-3">
                        <button type="button" class="btn btn-success" onclick="window.print()">
                            <i class="fas fa-print"></i> प्रिंट करा
                        </button>
                        <button type="button" class="btn btn-danger download-pdf-report" data-report-type="regular-fee">
                            <i class="fas fa-file-pdf"></i> PDF डाउनलोड करा
                        </button>
                    </div>
                `;
                
                reportContainer.innerHTML = html;
                
                // Reattach event listener to the newly added button
                document.querySelectorAll('.download-pdf-report').forEach(function(button) {
                    button.addEventListener('click', function() {
                        const reportType = this.dataset.reportType;
                        downloadPdfReport(reportType);
                    });
                });
            }
        })
        .catch(error => {
            console.error('Error loading regular fee report:', error);
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
            }
        });
}

// Function to load package fee report
function loadPackageFeeReport() {
    const startDateInput = document.getElementById('packageStartDate');
    const endDateInput = document.getElementById('packageEndDate');
    
    if (!startDateInput || !endDateInput) return;
    
    const startDate = startDateInput.value;
    const endDate = endDateInput.value;
    
    // Clear any previous reports
    const reportContainer = document.getElementById('reportContainer');
    if (reportContainer) {
        reportContainer.innerHTML = '<div class="loader"></div>';
    }
    
    // Build URL with date parameters
    let url = '/api/reports/fee_types';
    const params = [];
    
    if (startDate) {
        params.push(`start_date=${encodeURIComponent(startDate)}`);
    }
    
    if (endDate) {
        params.push(`end_date=${encodeURIComponent(endDate)}`);
    }
    
    params.push(`category=पॅकेज फी`);
    
    if (params.length > 0) {
        url += '?' + params.join('&');
    }
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (reportContainer) {
                if (data.length === 0) {
                    reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही पॅकेज फी जमा झालेली नाही.</div>';
                    return;
                }
                
                // Display package fee types report
                let totalAmount = 0;
                let html = `
                    <h4>पॅकेज फी अहवाल</h4>
                    <p>कालावधी: ${formatDateDisplay(startDate)} ते ${formatDateDisplay(endDate)}</p>
                    <div class="table-responsive">
                        <table class="table table-striped table-bordered">
                            <thead>
                                <tr>
                                    <th>फी प्रकार</th>
                                    <th>एकूण रक्कम</th>
                                    <th>पावत्यांची संख्या</th>
                                </tr>
                            </thead>
                            <tbody>
                `;
                
                data.forEach(item => {
                    totalAmount += item.total;
                    
                    html += `
                        <tr>
                            <td>${item.name}</td>
                            <td class="text-end">${formatCurrency(item.total)}</td>
                            <td class="text-center">${item.count}</td>
                        </tr>
                    `;
                });
                
                html += `
                            </tbody>
                            <tfoot>
                                <tr>
                                    <th class="text-end">एकूण रक्कम:</th>
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
                                    <th></th>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                    <div class="mt-3">
                        <button type="button" class="btn btn-success" onclick="window.print()">
                            <i class="fas fa-print"></i> प्रिंट करा
                        </button>
                        <button type="button" class="btn btn-danger download-pdf-report" data-report-type="package-fee">
                            <i class="fas fa-file-pdf"></i> PDF डाउनलोड करा
                        </button>
                    </div>
                `;
                
                reportContainer.innerHTML = html;
                
                // Reattach event listener to the newly added button
                document.querySelectorAll('.download-pdf-report').forEach(function(button) {
                    button.addEventListener('click', function() {
                        const reportType = this.dataset.reportType;
                        downloadPdfReport(reportType);
                    });
                });
            }
        })
        .catch(error => {
            console.error('Error loading package fee report:', error);
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
            }
        });
}

// Function to load classes and divisions dynamically from database
function loadClassesAndDivisionsForReports() {
    console.log("Loading classes and divisions for reports...");
    
    // Load classes
    fetch('/api/get-classes-for-reports')
        .then(response => response.json())
        .then(classes => {
            console.log("Loaded classes:", classes);
            const standardFilter = document.getElementById('standardFilter');
            if (standardFilter && classes) {
                // Clear existing options except the first one
                standardFilter.innerHTML = '<option value="">-- सर्व इयत्ता --</option>';
                
                // Add dynamic classes
                classes.forEach(className => {
                    const option = document.createElement('option');
                    option.value = className;
                    option.textContent = className;
                    standardFilter.appendChild(option);
                });
            }
        })
        .catch(error => {
            console.error('Error loading classes:', error);
        });
    
    // Load divisions
    fetch('/api/get-divisions-for-reports')
        .then(response => response.json())
        .then(divisions => {
            console.log("Loaded divisions:", divisions);
            const divisionFilter = document.getElementById('divisionFilter');
            if (divisionFilter && divisions) {
                // Clear existing options except the first one
                divisionFilter.innerHTML = '<option value="">-- सर्व तुकडी --</option>';
                
                // Add dynamic divisions
                divisions.forEach(divisionName => {
                    const option = document.createElement('option');
                    option.value = divisionName;
                    option.textContent = divisionName;
                    divisionFilter.appendChild(option);
                });
            }
        })
        .catch(error => {
            console.error('Error loading divisions:', error);
        });
}

// Function to load online payments report
function loadOnlinePaymentsReport() {
    const startDateInput = document.getElementById('onlineStartDate');
    const endDateInput = document.getElementById('onlineEndDate');
    
    if (!startDateInput || !endDateInput) return;
    
    const startDate = startDateInput.value;
    const endDate = endDateInput.value;
    
    // Clear any previous reports
    const reportContainer = document.getElementById('onlinePaymentsContainer');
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
    
    // Add filter for online payments only
    params.push('report_type=online-payments');
    
    if (params.length > 0) {
        url += '?' + params.join('&');
    }
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (reportContainer) {
                if (data.length === 0) {
                    reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही ऑनलाइन पेमेंट झालेली नाही.</div>';
                    return;
                }
                
                // Display online payments report
                let totalAmount = 0;
                let html = `
                    <h4>ऑनलाइन पेमेंट अहवाल</h4>
                    <p>कालावधी: ${formatDateDisplay(startDate)} ते ${formatDateDisplay(endDate)}</p>
                    <p class="text-muted"><small>बँक स्टेटमेंट मॅच करण्यासाठी</small></p>
                    <div class="table-responsive">
                        <table class="table table-striped table-bordered table-sm">
                            <thead class="table-dark" id="onlinePaymentsTableHead">
                                <!-- Dynamic header will be generated based on fee types -->
                            </thead>
                            <tbody>
                `;
                
                // Generate dynamic header based on first record
                if (data.length > 0) {
                    const firstRecord = data[0];
                    const staticColumns = ['ऑनलाइन पेमेंट क्र.', 'पावती क्र.', 'प्रवेश क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक', 'पेमेंट मोड', 'रेफरन्स नंबर', 'फी प्रकार'];
                    const excludeColumns = ['एकूण रक्कम'];
                    
                    // Get fee type columns (all columns except static and total)
                    const feeTypeColumns = Object.keys(firstRecord).filter(key => 
                        !staticColumns.includes(key) && !excludeColumns.includes(key)
                    );
                    
                    // Create header row
                    let headerHtml = '<tr>';
                    staticColumns.forEach(col => {
                        headerHtml += `<th>${col}</th>`;
                    });
                    feeTypeColumns.forEach(col => {
                        headerHtml += `<th class="text-end" style="font-size: 0.85em; writing-mode: vertical-rl; text-orientation: mixed;">${col}</th>`;
                    });
                    headerHtml += '<th class="text-end">एकूण रक्कम</th>';
                    headerHtml += '</tr>';
                    
                    document.getElementById('onlinePaymentsTableHead').innerHTML = headerHtml;
                }

                data.forEach(item => {
                    const amount = parseFloat(item['एकूण रक्कम']) || 0;
                    totalAmount += amount;
                    
                    // Generate row with dynamic columns
                    const staticColumns = ['ऑनलाइन पेमेंट क्र.', 'पावती क्र.', 'प्रवेश क्र.', 'विद्यार्थाचे नाव', 'वर्ग', 'तुकडी', 'दिनांक', 'पेमेंट मोड', 'रेफरन्स नंबर', 'फी प्रकार'];
                    const excludeColumns = ['एकूण रक्कम'];
                    
                    const feeTypeColumns = Object.keys(item).filter(key => 
                        !staticColumns.includes(key) && !excludeColumns.includes(key)
                    );
                    
                    html += '<tr>';
                    
                    // Static columns
                    staticColumns.forEach(col => {
                        if (col === 'ऑनलाइन पेमेंट क्र.') {
                            html += `<td class="text-center"><strong>${item[col] || ''}</strong></td>`;
                        } else {
                            html += `<td>${item[col] || ''}</td>`;
                        }
                    });
                    
                    // Fee type columns (only show columns that have non-zero amounts in any receipt)
                    feeTypeColumns.forEach(col => {
                        const feeAmount = parseFloat(item[col]) || 0;
                        html += `<td class="text-end">${feeAmount > 0 ? formatCurrency(feeAmount) : ''}</td>`;
                    });
                    
                    // Total amount
                    html += `<td class="text-end"><strong>${formatCurrency(amount)}</strong></td>`;
                    html += '</tr>';
                });
                
                html += `
                            </tbody>
                            <tfoot class="table-secondary">
                                <tr>
                                    <th colspan="9" class="text-end">एकूण रक्कम:</th>
                                    <th class="text-end">${formatCurrency(totalAmount)}</th>
                                </tr>
                            </tfoot>
                        </table>
                    </div>
                    <div class="mt-3">
                        <button type="button" class="btn btn-success" onclick="window.print()">
                            <i class="fas fa-print"></i> प्रिंट करा
                        </button>
                        <button type="button" class="btn btn-primary" onclick="exportSimpleExcel()">
                            <i class="fas fa-file-excel"></i> एक्सेल डाउनलोड
                        </button>
                    </div>
                `;
                
                reportContainer.innerHTML = html;
            }
        })
        .catch(error => {
            console.error('Error loading online payments report:', error);
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
            }
        });
}
