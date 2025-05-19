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
    // Get the report table
    const table = document.querySelector('#reportContainer table');
    if (!table || table.rows.length <= 1) {
        alert('कृपया प्रथम अहवाल दाखवा.');
        return;
    }
    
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
    
    // Generate Excel HTML
    let excelHTML = `
        <html xmlns:o="urn:schemas-microsoft-com:office:office" 
              xmlns:x="urn:schemas-microsoft-com:office:excel" 
              xmlns="http://www.w3.org/TR/REC-html40">
        <head>
            <meta charset="UTF-8">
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
                    font-family: 'Arial Unicode MS';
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
            <table>
    `;
    
    // Add header row
    excelHTML += '<tr>';
    const headerRow = table.querySelector('thead tr');
    if (headerRow) {
        headerRow.querySelectorAll('th').forEach(th => {
            excelHTML += `<th>${th.innerText}</th>`;
        });
    }
    excelHTML += '</tr>';
    
    // Add data rows
    const rows = table.querySelectorAll('tbody tr');
    rows.forEach(row => {
        excelHTML += '<tr>';
        row.querySelectorAll('td').forEach((cell, index) => {
            // For fee amount column (usually last), set a special class and number format
            if (index === 5 && cell.innerText.includes('₹')) {
                // Currency column
                const numberValue = cell.innerText.replace('₹', '').replace(/,/g, '');
                excelHTML += `<td class="number-cell" x:num="${numberValue}" style="mso-number-format:'₹#,##0.00'">${cell.innerText}</td>`;
            } else {
                excelHTML += `<td>${cell.innerText}</td>`;
            }
        });
        excelHTML += '</tr>';
    });
    
    // Add footer row if it exists
    const footerRow = table.querySelector('tfoot tr');
    if (footerRow) {
        excelHTML += '<tr>';
        footerRow.querySelectorAll('th, td').forEach(cell => {
            if (cell.innerText.includes('₹')) {
                // Currency cell
                const numberValue = cell.innerText.replace('₹', '').replace(/,/g, '');
                excelHTML += `<td class="number-cell" x:num="${numberValue}" style="mso-number-format:'₹#,##0.00';font-weight:bold;">${cell.innerText}</td>`;
            } else {
                excelHTML += `<th>${cell.innerText}</th>`;
            }
        });
        excelHTML += '</tr>';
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