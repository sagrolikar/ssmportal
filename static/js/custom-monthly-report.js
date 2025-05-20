/**
 * Custom Monthly Report Script
 * मासिक अहवाल दाखवणारे स्क्रिप्ट
 * 
 * फी जमा अहवाल काढण्यासाठी बनवलेले
 */

document.addEventListener('DOMContentLoaded', function() {
    console.log("Custom monthly report script loaded");
    
    // Override the loadCollectionsReport function
    // Replace the existing function with our custom implementation
    if (typeof window.loadCollectionsReport === 'function') {
        console.log("Overriding the loadCollectionsReport function");
        
        // Save the original function for reference if needed
        window.originalLoadCollectionsReport = window.loadCollectionsReport;
        
        // Replace with our custom implementation
        window.loadCollectionsReport = function() {
            console.log("Using custom monthly report function");
            const startDateInput = document.getElementById('startDate');
            const endDateInput = document.getElementById('endDate');
            
            if (!startDateInput || !endDateInput) {
                console.error("Date inputs not found");
                return;
            }
            
            const startDate = startDateInput.value;
            const endDate = endDateInput.value;
            
            console.log("Date range:", startDate, "to", endDate);
            
            // Only use monthlyReportContainer, not reportContainer
            const reportContainer = document.getElementById('monthlyReportContainer');
            if (!reportContainer) {
                console.error("Monthly report container not found");
                return;
            }
            
            reportContainer.innerHTML = '<div class="text-center p-5">' +
                '<div class="spinner-border text-primary mb-3" style="width: 3rem; height: 3rem;" role="status"></div>' +
                '<p class="h5 text-primary">अहवाल लोड होत आहे...</p>' +
                '<p class="text-muted">कृपया थोडा वेळ थांबा, मोठ्या डेटासाठी अधिक वेळ लागू शकतो</p>' +
                '</div>';
            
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
            
            // Fetch report data from API
            fetch(url)
                .then(response => response.json())
                .then(data => {
                    if (!data || data.length === 0) {
                        reportContainer.innerHTML = '<div class="alert alert-info">या कालावधीत कोणतीही फी जमा झालेली नाही.</div>';
                        return;
                    }
                    
                    // Calculate totals
                    let totalAmount = 0;
                    data.forEach(item => {
                        // Extract amount from formatted string (₹1,234.56)
                        const amountStr = item['रक्कम (₹)'] || '₹0';
                        const amount = parseFloat(amountStr.replace(/[₹,]/g, '')) || 0;
                        totalAmount += amount;
                    });
                    
                    // Format the date range
                    const dateRangeText = formatDateDisplay(startDate) + ' ते ' + formatDateDisplay(endDate);
                    
                    // Generate monthly summary report
                    const monthlySummary = {};
                    
                    data.forEach(item => {
                        // Extract month and year from date
                        const dateStr = item['दिनांक'] || '';
                        if (dateStr) {
                            const dateParts = dateStr.split('-');
                            if (dateParts.length === 3) {
                                const month = parseInt(dateParts[1]);
                                const year = parseInt(dateParts[2]);
                                const monthKey = `${month}-${year}`;
                                
                                // Extract amount
                                const amountStr = item['रक्कम (₹)'] || '₹0';
                                const amount = parseFloat(amountStr.replace(/[₹,]/g, '')) || 0;
                                
                                if (!monthlySummary[monthKey]) {
                                    monthlySummary[monthKey] = {
                                        month: month,
                                        year: year,
                                        total: 0,
                                        count: 0
                                    };
                                }
                                
                                monthlySummary[monthKey].total += amount;
                                monthlySummary[monthKey].count += 1;
                            }
                        }
                    });
                    
                    // Convert to array and sort by date
                    const monthlyData = Object.values(monthlySummary).sort((a, b) => {
                        if (a.year !== b.year) return a.year - b.year;
                        return a.month - b.month;
                    });
                    
                    // Map of month numbers to Marathi month names
                    const monthNames = [
                        'जानेवारी', 'फेब्रुवारी', 'मार्च', 'एप्रिल', 'मे', 'जून', 
                        'जुलै', 'ऑगस्ट', 'सप्टेंबर', 'ऑक्टोबर', 'नोव्हेंबर', 'डिसेंबर'
                    ];
                    
                    // Generate ONLY monthly report HTML (removed detailed report)
                    let monthlyReportHtml = `
                        <div class="card mb-4">
                            <div class="card-header bg-primary text-white">
                                <h5 class="mb-0">मासिक फी संकलन अहवाल (${dateRangeText})</h5>
                            </div>
                            <div class="card-body">
                                <div class="table-responsive">
                                    <table class="table table-bordered table-striped">
                                        <thead>
                                            <tr>
                                                <th>महिना</th>
                                                <th>वर्ष</th>
                                                <th class="text-end">रक्कम (₹)</th>
                                                <th class="text-end">पावत्यांची संख्या</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                    `;
                    
                    if (monthlyData.length === 0) {
                        monthlyReportHtml += `<tr><td colspan="4" class="text-center">कोणताही डेटा उपलब्ध नाही</td></tr>`;
                    } else {
                        for (const item of monthlyData) {
                            const monthName = monthNames[item.month - 1] || `महिना ${item.month}`;
                            monthlyReportHtml += `
                                <tr>
                                    <td>${monthName}</td>
                                    <td>${item.year}</td>
                                    <td class="text-end">₹${item.total.toLocaleString('en-IN', {
                                        minimumFractionDigits: 2,
                                        maximumFractionDigits: 2
                                    })}</td>
                                    <td class="text-end">${item.count}</td>
                                </tr>
                            `;
                        }
                    }
                    
                    // Add total row
                    monthlyReportHtml += `
                                        </tbody>
                                        <tfoot>
                                            <tr class="fw-bold">
                                                <td colspan="2" class="text-end">एकूण</td>
                                                <td class="text-end">₹${totalAmount.toLocaleString('en-IN', {
                                                    minimumFractionDigits: 2,
                                                    maximumFractionDigits: 2
                                                })}</td>
                                                <td class="text-end">${data.length}</td>
                                            </tr>
                                        </tfoot>
                                    </table>
                                </div>
                            </div>
                        </div>
                    `;
                    
                    // Only show the monthly report (detailed report removed)
                    reportContainer.innerHTML = monthlyReportHtml;
                })
                .catch(error => {
                    console.error('Error loading collections report:', error);
                    reportContainer.innerHTML = '<div class="alert alert-danger">अहवाल लोड करताना त्रुटी आली!</div>';
                });
        };
    }
    
    // Re-load the collections report with our new function
    setTimeout(function() {
        if (typeof window.loadCollectionsReport === 'function') {
            window.loadCollectionsReport();
        }
    }, 500);
});