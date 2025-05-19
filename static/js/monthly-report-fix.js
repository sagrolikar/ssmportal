/**
 * Fix for Monthly Reports undefined values
 */

document.addEventListener('DOMContentLoaded', function() {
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

    // Observer for watching the report container
    const observeReportChanges = () => {
        const reportContainer = document.getElementById('reportContainer');
        if (!reportContainer) return;

        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.type === 'childList' && mutation.addedNodes.length > 0) {
                    // Fix any undefined values in the report
                    fixUndefinedValues();
                }
            });
        });

        observer.observe(reportContainer, { childList: true, subtree: true });
    };

    // Function to fix undefined values in the report
    function fixUndefinedValues() {
        const reportContainer = document.getElementById('reportContainer');
        if (!reportContainer) return;

        // Fix table cells with undefined text
        const tableCells = reportContainer.querySelectorAll('td');
        tableCells.forEach(cell => {
            // Check for undefined text
            if (cell.textContent === 'undefined' || cell.textContent.includes('undefined')) {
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
                    cell.textContent = cell.textContent.replace('undefined', '');
                }
            }
        });

        // Fix table headers with undefined text
        const tableHeaders = reportContainer.querySelectorAll('th');
        tableHeaders.forEach(header => {
            if (header.textContent === 'undefined' || header.textContent.includes('undefined')) {
                header.textContent = header.textContent.replace('undefined', '');
            }
        });

        // Fix any undefined in paragraphs (like date ranges)
        const paragraphs = reportContainer.querySelectorAll('p');
        paragraphs.forEach(p => {
            if (p.textContent.includes('undefined')) {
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

    // Override the loadCollectionsReport function to ensure no undefined values
    const originalLoadCollectionsReport = window.loadCollectionsReport;
    if (typeof originalLoadCollectionsReport === 'function') {
        window.loadCollectionsReport = function() {
            const startDateInput = document.getElementById('startDate');
            const endDateInput = document.getElementById('endDate');
            
            if (!startDateInput || !endDateInput) return;
            
            // Make sure we have valid dates
            const startDate = startDateInput.value || '';
            const endDate = endDateInput.value || '';
            
            console.log("Date range:", startDate, "to", endDate);
            
            // Clear any previous reports
            const reportContainer = document.getElementById('reportContainer');
            if (reportContainer) {
                reportContainer.innerHTML = '<div class="loader"></div>';
                console.log("Monthly report container found and cleared");
            }
            
            // Call the original function
            originalLoadCollectionsReport();
            
            // Check for issues after a slight delay to allow data to load
            setTimeout(fixUndefinedValues, 1000);
        };
    }

    // Initialize our observer
    observeReportChanges();
    
    // Initial fix for any already loaded content
    setTimeout(fixUndefinedValues, 500);
});