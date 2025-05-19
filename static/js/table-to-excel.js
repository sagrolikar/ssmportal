/**
 * Excel Export Utility for Fee Management System
 * This script helps to export HTML tables directly to Excel format (CSV)
 */

// Export table to Excel (CSV format)
function exportTableToExcel(tableId, filename = 'report') {
    const table = document.getElementById(tableId);
    
    // If table doesn't exist or is empty, show error
    if (!table || !table.rows || table.rows.length <= 1) {
        showAlert('अहवाल उपलब्ध नाही! कृपया प्रथम अहवाल दाखवा.', 'error');
        return;
    }
    
    // Create CSV content
    let csvContent = '';
    const rows = table.rows;
    
    // Process each row
    for (let i = 0; i < rows.length; i++) {
        const row = rows[i];
        const rowData = [];
        
        // Process each cell in this row
        const cells = row.cells;
        for (let j = 0; j < cells.length; j++) {
            let cellText = cells[j].textContent.trim();
            
            // Quote cells with commas, quotes, or newlines
            if (cellText.includes(',') || cellText.includes('"') || cellText.includes('\n')) {
                // Replace double quotes with double double quotes
                cellText = cellText.replace(/"/g, '""');
                // Wrap in quotes
                cellText = `"${cellText}"`;
            }
            
            rowData.push(cellText);
        }
        
        // Add row to CSV content
        csvContent += rowData.join(',') + '\r\n';
    }
    
    // Create and trigger a download
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    
    // Create download link
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', `${filename}.csv`);
    link.style.display = 'none';
    
    // Add to document and click to download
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
    
    // Export the table
    exportTableToExcel('classReportTable', filename);
}

// Initialize the export buttons
document.addEventListener('DOMContentLoaded', function() {
    // Set up click handler for class excel button
    const classExcelBtn = document.getElementById('class-excel-btn');
    if (classExcelBtn) {
        classExcelBtn.addEventListener('click', function() {
            // Check if we have a table
            const classTable = document.querySelector('#reportContainer table');
            if (classTable) {
                // Set ID for the table to make it easier to export
                classTable.id = 'classReportTable';
                exportClassReport();
            } else {
                showAlert('अहवाल प्रथम दाखवा', 'warning');
            }
        });
    }
});