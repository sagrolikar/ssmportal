/**
 * Fix for Monthly Reports undefined values
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log("Monthly report fix script loaded");
    
    // Function to format currency values consistently
    function formatCurrencyValue(value) {
        if (value === undefined || value === null) return '₹0.00';
        if (typeof value === 'string') {
            // Remove any existing ₹ symbol and commas
            return '₹' + parseFloat(value.replace(/[₹,]/g, '')).toLocaleString('en-IN', {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2
            });
        }
        return '₹' + value.toLocaleString('en-IN', {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });
    }

    // Function to safely extract and format date values
    function formatDateValue(dateStr) {
        if (!dateStr) return '';
        try {
            // Format date as DD-MM-YYYY
            const date = new Date(dateStr);
            if (isNaN(date.getTime())) return dateStr; // Return original if not valid date
            
            const day = date.getDate().toString().padStart(2, '0');
            const month = (date.getMonth() + 1).toString().padStart(2, '0');
            const year = date.getFullYear();
            
            return `${day}-${month}-${year}`;
        } catch (error) {
            console.error('Error formatting date:', error);
            return dateStr || '';
        }
    }

    // Function to fix undefined values in the report
    function fixUndefinedValues() {
        console.log("Fixing undefined values in report");
        const reportContainer = document.getElementById('reportContainer');
        if (!reportContainer) return;

        // Fix table cells with undefined text
        const tableCells = reportContainer.querySelectorAll('td');
        tableCells.forEach(cell => {
            // Check for undefined text
            if (cell.textContent === 'undefined' || cell.textContent.includes('undefined')) {
                console.log("Found undefined in table cell:", cell.textContent);
                // Check if this is likely a currency cell (text-end class or right-aligned)
                if (cell.classList.contains('text-end') || 
                    cell.style.textAlign === 'right' || 
                    cell.textContent.includes('₹')) {
                    cell.textContent = '₹0.00';
                } else if (cell.textContent === 'undefined') {
                    // Non-currency empty cell
                    cell.textContent = '';
                } else {
                    // Replace just the undefined part in mixed text
                    cell.textContent = cell.textContent.replace(/undefined/g, '');
                }
            }
        });

        // Fix table headers with undefined text
        const tableHeaders = reportContainer.querySelectorAll('th');
        tableHeaders.forEach(header => {
            if (header.textContent === 'undefined' || header.textContent.includes('undefined')) {
                console.log("Found undefined in table header:", header.textContent);
                header.textContent = header.textContent.replace(/undefined/g, '');
            }
        });
        
        // Remove any rows that have only undefined or empty values
        const tableRows = reportContainer.querySelectorAll('tr');
        tableRows.forEach(row => {
            const cells = row.querySelectorAll('td');
            let isEmpty = true;
            
            // Check if all cells in this row are empty or have only undefined
            cells.forEach(cell => {
                const cellContent = cell.textContent.replace(/undefined/g, '').trim();
                if (cellContent && cellContent !== '₹0.00' && cellContent !== '0.00') {
                    isEmpty = false;
                }
            });
            
            // Hide rows that are completely empty or just have undefined values
            if (isEmpty && cells.length > 0) {
                row.style.display = 'none';
            }
        });

        // Fix any undefined in paragraphs (like date ranges)
        const paragraphs = reportContainer.querySelectorAll('p');
        paragraphs.forEach(p => {
            if (p.textContent.includes('undefined')) {
                console.log("Found undefined in paragraph:", p.textContent);
                // If this is a date range paragraph
                if (p.textContent.includes('कालावधी')) {
                    const dateText = p.textContent.replace(/undefined/g, '');
                    p.textContent = dateText;
                } else {
                    p.textContent = p.textContent.replace(/undefined/g, '');
                }
            }
        });
    }

    // Create completely new collections report function
    function createCompletelyNewCollectionsReport() {
        const startDateInput = document.getElementById('startDate');
        const endDateInput = document.getElementById('endDate');
        
        if (!startDateInput || !endDateInput) return;
        
        // Make sure we have valid dates
        const startDate = startDateInput.value || '';
        const endDate = endDateInput.value || '';
        
        console.log("Date range:", startDate, "to", endDate);
        
        // Clear any previous reports - we're only using monthlyReportContainer now
        const reportContainer = document.getElementById('monthlyReportContainer');
        if (!reportContainer) return;
        
        reportContainer.innerHTML = '<div class="loader"></div>';
        console.log("Monthly report container found and cleared");
        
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
                    if (!data || data.length === 0) {
                        reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही फी जमा झालेली नाही.</div>';
                        return;
                    }
                    
                    // Display collections report
                    let totalAmount = 0;
                    let html = `
                        <h4>फी जमा अहवाल</h4>
                        <p>कालावधी: ${formatDateValue(startDate)} ते ${formatDateValue(endDate)}</p>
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
                            let parts = item['पावती क्र.'].split('/');
                            receiptId = parts.length > 1 ? parts[1] : item['पावती क्र.'];
                        }
                        
                        // Format the admission number to display correctly
                        let formattedAdmissionNumber = item['प्रवेश क्र.'] || '';
                        
                        html += `
                            <tr>
                                <td>${item['पावती क्र.'] || ''}</td>
                                <td>${item['विद्यार्थाचे नाव'] || ''}</td>
                                <td>${formattedAdmissionNumber}</td>
                                <td>${item['दिनांक'] || ''}</td>
                                <td class="text-end">${formatCurrencyValue(amountStr)}</td>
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
                                        <th class="text-end">${formatCurrencyValue(totalAmount)}</th>
                                        <th colspan="2"></th>
                                    </tr>
                                </tfoot>
                            </table>
                        </div>
                        <div class="mt-3">
                            <button type="button" class="btn btn-success" onclick="window.print()">
                                <i class="fas fa-print"></i> प्रिंट करा
                            </button>
                            <button type="button" class="btn btn-primary" onclick="downloadPdfReport('collections')">
                                <i class="fas fa-file-pdf"></i> PDF डाउनलोड
                            </button>
                            <button type="button" class="btn btn-success" onclick="downloadExcelReport('collections')">
                                <i class="fas fa-file-excel"></i> एक्सेल डाउनलोड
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

    // Override the loadCollectionsReport function 
    window.loadCollectionsReport = createCompletelyNewCollectionsReport;

    // Add an observer on the report container to fix any undefined values after it changes
    const observeReportChanges = () => {
        const reportContainer = document.getElementById('reportContainer');
        if (!reportContainer) return;

        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                    // Fix any undefined values in the report with a slight delay
                    setTimeout(fixUndefinedValues, 200);
                }
            });
        });

        observer.observe(reportContainer, { childList: true, subtree: true });
        console.log("Report container observer set up");
    };

    // Initialize our observer
    observeReportChanges();
    
    // Initial fix for any already loaded content
    setTimeout(fixUndefinedValues, 500);
    
    // Make sure dateFilterForm submits to our new function
    const dateFilterForm = document.getElementById('dateFilterForm');
    if (dateFilterForm) {
        dateFilterForm.addEventListener('submit', function(e) {
            e.preventDefault();
            createCompletelyNewCollectionsReport();
        });
        console.log("Date filter form handler replaced");
    }
    
    // Initial load of reports data with our fixed function
    setTimeout(createCompletelyNewCollectionsReport, 300);
});