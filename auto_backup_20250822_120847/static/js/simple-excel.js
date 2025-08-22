/**
 * Simple Excel Export for Varg Nihay Ahval (Class Reports)
 * This file provides a very simple alternative to the complex Excel export
 */

// Wait for document to be ready
document.addEventListener('DOMContentLoaded', function() {
    // Add event listener to the simple excel export button
    const simpleExcelBtn = document.getElementById('simple-excel-btn');
    if (simpleExcelBtn) {
        simpleExcelBtn.addEventListener('click', function() {
            exportSimpleExcel();
        });
    }
});

/**
 * Export the current report table as a simple Excel file
 * Direct copy approach using Office HTML format
 */
function exportSimpleExcel() {
    console.log("Starting simple Excel export");
    
    // Get the report table
    const table = document.querySelector('#reportContainer table');
    if (!table) {
        console.log("Table not found in reportContainer");
        alert('कृपया प्रथम अहवाल दाखवा.');
        return;
    }
    
    console.log("Found table with rows:", table.rows ? table.rows.length : 0);
    
    // Get class and division info for filename
    const standardFilter = document.getElementById('standardFilter');
    const divisionFilter = document.getElementById('divisionFilter');
    
    let filename = 'वर्ग_निहाय_अहवाल';
    if (standardFilter && standardFilter.value) {
        filename += `_${standardFilter.value}`;
        if (divisionFilter && divisionFilter.value) {
            filename += `_${divisionFilter.value}`;
        }
    }
    
    console.log("Generating Excel with filename:", filename);
    
    // Generate Excel HTML with ultra compatibility mode
    let excelHTML = `
        <html xmlns:o="urn:schemas-microsoft-com:office:office" 
              xmlns:x="urn:schemas-microsoft-com:office:excel" 
              xmlns="http://www.w3.org/TR/REC-html40">
        <head>
            <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
            <!--[if gte mso 9]>
            <xml>
                <x:ExcelWorkbook>
                    <x:ExcelWorksheets>
                        <x:ExcelWorksheet>
                            <x:Name>वर्ग अहवाल</x:Name>
                            <x:WorksheetOptions>
                                <x:DisplayGridlines/>
                            </x:WorksheetOptions>
                        </x:ExcelWorksheet>
                    </x:ExcelWorksheets>
                </x:ExcelWorkbook>
            </xml>
            <![endif]-->
            <style>
                table, th, td {
                    border: 1px solid black;
                    border-collapse: collapse;
                    font-family: 'Arial Unicode MS', 'Mangal', sans-serif;
                }
                th {
                    background-color: #f2f2f2;
                    font-weight: bold;
                    text-align: center;
                }
                td {
                    padding: 5px;
                }
                .number-cell {
                    text-align: right;
                }
            </style>
        </head>
        <body>
            <table border="1">
    `;
    
    try {
        // Add header row
        const headerRow = table.querySelector('thead tr');
        if (headerRow) {
            excelHTML += '<thead><tr>';
            const headers = headerRow.querySelectorAll('th');
            console.log("Processing", headers.length, "header cells");
            
            headers.forEach(th => {
                excelHTML += `<th>${th.innerText || th.textContent}</th>`;
            });
            excelHTML += '</tr></thead>';
        } else {
            console.log("No header row found");
        }
        
        // Add data rows
        excelHTML += '<tbody>';
        const rows = table.querySelectorAll('tbody tr');
        console.log("Processing", rows.length, "body rows");
        
        rows.forEach((row, rowIndex) => {
            excelHTML += '<tr>';
            const cells = row.querySelectorAll('td');
            
            cells.forEach((cell, index) => {
                const cellText = cell.innerText || cell.textContent || '';
                
                // For fee amount column, set a special class and format
                if (cellText.includes('₹')) {
                    const numberValue = cellText.replace('₹', '').replace(/,/g, '').trim();
                    excelHTML += `<td class="number-cell" style="mso-number-format:'₹#,##0.00'">${cellText}</td>`;
                } else {
                    excelHTML += `<td>${cellText}</td>`;
                }
            });
            excelHTML += '</tr>';
        });
        excelHTML += '</tbody>';
        
        // Add footer row if it exists
        const footerRow = table.querySelector('tfoot tr');
        if (footerRow) {
            excelHTML += '<tfoot><tr>';
            const footerCells = footerRow.querySelectorAll('th, td');
            console.log("Processing", footerCells.length, "footer cells");
            
            footerCells.forEach(cell => {
                const cellText = cell.innerText || cell.textContent || '';
                
                if (cellText.includes('₹')) {
                    excelHTML += `<th style="text-align:right; mso-number-format:'₹#,##0.00'">${cellText}</th>`;
                } else {
                    excelHTML += `<th>${cellText}</th>`;
                }
            });
            excelHTML += '</tr></tfoot>';
        } else {
            console.log("No footer row found");
        }
    } catch (error) {
        console.error("Error generating Excel HTML:", error);
    }
    
    // Close the HTML
    excelHTML += `
            </table>
        </body>
        </html>
    `;
    
    // Create a Blob and download
    const blob = new Blob([excelHTML], {type: 'application/vnd.ms-excel'});
    const url = window.URL.createObjectURL(blob);
    
    console.log("Created blob URL, preparing download");
    
    // Create download link
    const a = document.createElement('a');
    a.href = url;
    a.download = filename + '.xls';
    document.body.appendChild(a);
    a.click();
    
    // Clean up
    setTimeout(function() {
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
    }, 0);
    
    // Show success message
    alert('एक्सेल फाइल डाउनलोड झाली');
}