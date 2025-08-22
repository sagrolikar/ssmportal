/**
 * Excel Export Utility for Fee Management System
 * This script helps to export HTML tables directly to Excel format (CSV)
 */

// Export table to Excel (XLS format using HTML table)
function exportTableToExcel(tableId, filename = 'report') {
    // Check if table exists
    const table = document.getElementById(tableId) || document.querySelector('#reportContainer table');
    
    // If no table is found or is empty, show error
    if (!table || !table.rows || table.rows.length <= 1) {
        showAlert('अहवाल उपलब्ध नाही! कृपया प्रथम अहवाल दाखवा.', 'error');
        return;
    }
    
    // Create a workbook with HTML table
    let html = '<html xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel" xmlns="http://www.w3.org/TR/REC-html40">';
    html += '<head>';
    html += '<meta http-equiv="Content-Type" content="text/html; charset=UTF-8">';
    html += '<!--[if gte mso 9]><xml><x:ExcelWorkbook><x:ExcelWorksheets><x:ExcelWorksheet><x:Name>Sheet1</x:Name><x:WorksheetOptions><x:DisplayGridlines/></x:WorksheetOptions></x:ExcelWorksheet></x:ExcelWorksheets></x:ExcelWorkbook></xml><![endif]-->';
    html += '<style>td, th { border: 1px solid #ccc; padding: 4px; } table { border-collapse: collapse; } </style>';
    html += '</head>';
    html += '<body>';
    html += '<table>';
    
    // Add header row
    html += '<thead><tr>';
    const headerCells = table.querySelectorAll('thead th');
    for (let i = 0; i < headerCells.length; i++) {
        html += `<th>${headerCells[i].textContent.trim()}</th>`;
    }
    html += '</tr></thead>';
    
    // Add data rows
    html += '<tbody>';
    const bodyRows = table.querySelectorAll('tbody tr');
    for (let i = 0; i < bodyRows.length; i++) {
        html += '<tr>';
        const cells = bodyRows[i].querySelectorAll('td');
        for (let j = 0; j < cells.length; j++) {
            let content = cells[j].textContent.trim();
            // Special handling for currency
            if (content.includes('₹')) {
                html += `<td style="mso-number-format:'₹#,##0.00'">${content}</td>`;
            } else {
                html += `<td>${content}</td>`;
            }
        }
        html += '</tr>';
    }
    html += '</tbody>';
    
    // Add footer row if exists
    const footerRow = table.querySelector('tfoot tr');
    if (footerRow) {
        html += '<tfoot><tr>';
        const footerCells = footerRow.querySelectorAll('th, td');
        for (let i = 0; i < footerCells.length; i++) {
            html += `<th>${footerCells[i].textContent.trim()}</th>`;
        }
        html += '</tr></tfoot>';
    }
    
    html += '</table>';
    html += '</body>';
    html += '</html>';
    
    // Convert to Blob and download
    const blob = new Blob([html], { type: 'application/vnd.ms-excel' });
    const url = URL.createObjectURL(blob);
    
    // Create download link
    const link = document.createElement('a');
    link.href = url;
    link.download = `${filename}.xls`;
    link.style.display = 'none';
    
    // Trigger download
    document.body.appendChild(link);
    link.click();
    
    // Clean up
    document.body.removeChild(link);
    setTimeout(() => URL.revokeObjectURL(url), 100);
    
    showAlert('एक्सेल फाइल डाउनलोड केली', 'success');
}

// Direct table export for class reports
function exportClassReport() {
    const standardFilter = document.getElementById('standardFilter');
    const divisionFilter = document.getElementById('divisionFilter');
    
    let filename = 'वर्ग_निहाय_अहवाल';
    
    // Add class and division to filename if available
    if (standardFilter && standardFilter.value) {
        filename += `_${standardFilter.value}`;
        if (divisionFilter && divisionFilter.value) {
            filename += `_${divisionFilter.value}`;
        }
    }
    
    // Find the table in reportContainer
    const classTable = document.querySelector('#reportContainer table');
    if (!classTable) {
        showAlert('अहवाल प्रथम दाखवा', 'warning');
        return;
    }
    
    // Export the table directly
    exportTableToExcel(null, filename);
}

// Initialize the export buttons
document.addEventListener('DOMContentLoaded', function() {
    // Set up click handler for class excel button
    const classExcelBtn = document.getElementById('class-excel-btn');
    if (classExcelBtn) {
        classExcelBtn.addEventListener('click', function() {
            exportClassReport();
        });
    }
    
    // Set up click handlers for all download-excel-report buttons
    const excelButtons = document.querySelectorAll('.download-excel-report');
    if (excelButtons) {
        excelButtons.forEach(btn => {
            btn.addEventListener('click', function() {
                const reportType = this.dataset.reportType;
                if (reportType === 'class') {
                    exportClassReport();
                }
            });
        });
    }
});