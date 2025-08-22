/**
 * Style fixer for the Fee Management System
 * This script fixes styling issues with tables, especially in reports
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize the style fixer
    initializeStyleFixer();
    
    // Add mutation observer to detect when report tables are added to the DOM
    observeReportContainerChanges();
});

// Function to initialize the style fixer
function initializeStyleFixer() {
    // Fix any tables that are already in the DOM
    fixTableStyles();
    
    // Add click event listeners to tabs to fix styles when switching tabs
    document.querySelectorAll('button[data-bs-toggle="tab"]').forEach(function(tab) {
        tab.addEventListener('shown.bs.tab', function() {
            // Use setTimeout to ensure the DOM has been updated
            setTimeout(fixTableStyles, 300);
        });
    });
}

// Function to observe changes to the report container
function observeReportContainerChanges() {
    const reportContainer = document.getElementById('reportContainer');
    if (!reportContainer) return;
    
    // Create a new MutationObserver
    const observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            if (mutation.type === 'childList') {
                // Fix table styles when the DOM is updated
                fixTableStyles();
            }
        });
    });
    
    // Start observing the report container
    observer.observe(reportContainer, { childList: true, subtree: true });
}

// Function to fix table styles
function fixTableStyles() {
    // Fix all table rows and cells
    document.querySelectorAll('table tbody tr, table tfoot tr').forEach(function(row) {
        row.style.backgroundColor = '#ffffff';
        row.style.color = '#333333';
        
        // Fix all cells in the row
        row.querySelectorAll('td, th').forEach(function(cell) {
            cell.style.backgroundColor = '#ffffff';
            cell.style.color = '#333333';
        });
    });
    
    // Special style for footer rows
    document.querySelectorAll('table tfoot tr').forEach(function(row) {
        row.style.backgroundColor = '#f8f9fa';
        
        // Fix all cells in the footer row
        row.querySelectorAll('th').forEach(function(cell) {
            cell.style.backgroundColor = '#f8f9fa';
            cell.style.color = '#000080';
            cell.style.fontWeight = 'bold';
        });
    });
    
    // Remove any dark background classes from tables
    document.querySelectorAll('table').forEach(function(table) {
        table.classList.remove('table-dark', 'bg-dark', 'bg-primary', 'bg-secondary');
        table.style.backgroundColor = '#ffffff';
        table.style.color = '#333333';
    });
}