// Receipt Management JavaScript for Admin Settings

// Receipt Management Functions
function searchReceiptsForDelete() {
    const searchInput = document.getElementById('receiptDeleteSearch');
    const query = searchInput.value.trim();
    
    if (!query) {
        showAlert('कृपया पावती क्रमांक किंवा विद्यार्थ्याचे नाव टाईप करा!', 'warning');
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/search/receipts?query=${encodeURIComponent(query)}`, {
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(receipts => {
            hideLoader(loader);
            displayReceiptsForDelete(receipts);
            updateReceiptStats();
        })
        .catch(error => {
            console.error('Error searching receipts:', error);
            hideLoader(loader);
            showAlert('पावती शोधताना त्रुटी आली!', 'danger');
        });
}

function loadRecentReceipts() {
    const loader = showLoader();
    
    fetch('/search/receipts?query=', {
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(receipts => {
            hideLoader(loader);
            displayReceiptsForDelete(receipts);
            updateReceiptStats();
        })
        .catch(error => {
            console.error('Error loading recent receipts:', error);
            hideLoader(loader);
            showAlert('नवीनतम पावत्या लोड करताना त्रुटी आली!', 'danger');
        });
}

function displayReceiptsForDelete(receipts) {
    const tableBody = document.getElementById('receiptDeleteList');
    if (!tableBody) return;
    
    if (!receipts || receipts.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="8" class="text-center">कोणत्याही पावत्या आढळल्या नाहीत</td></tr>';
        return;
    }
    
    let html = '';
    receipts.forEach(receipt => {
        const paymentDate = new Date(receipt.payment_date).toLocaleDateString('hi-IN');
        const createdBy = receipt.created_by || 'Unknown';
        
        html += `
            <tr>
                <td><strong>${receipt.receipt_number}</strong></td>
                <td>${receipt.student_name}</td>
                <td>${receipt.student_standard} ${receipt.student_division}</td>
                <td>${paymentDate}</td>
                <td>₹${receipt.total_amount.toFixed(2)}</td>
                <td><span class="badge bg-secondary">${receipt.payment_mode}</span></td>
                <td><span class="badge bg-info">${createdBy}</span></td>
                <td>
                    <button class="btn btn-danger btn-sm" onclick="confirmDeleteReceipt(${receipt.id}, '${receipt.receipt_number}', '${receipt.student_name}', ${receipt.total_amount})">
                        <i class="fas fa-trash"></i> Delete
                    </button>
                </td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = html;
}

function confirmDeleteReceipt(receiptId, receiptNumber, studentName, amount) {
    const confirmMessage = `हे खरोखर delete करायचे का?

पावती तपशील:
• पावती क्रमांक: ${receiptNumber}
• विद्यार्थी: ${studentName}
• रक्कम: ₹${amount}

सावधान: हे कायमचे delete होईल!`;
    
    if (confirm(confirmMessage)) {
        deleteReceipt(receiptId);
    }
}

function deleteReceipt(receiptId) {
    const loader = showLoader();
    
    fetch(`/api/receipts/delete/${receiptId}`, {
        method: 'DELETE',
        credentials: 'same-origin',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert(data.message, 'success');
            
            // Reload the receipts list
            const searchInput = document.getElementById('receiptDeleteSearch');
            if (searchInput.value.trim()) {
                searchReceiptsForDelete();
            } else {
                loadRecentReceipts();
            }
            
            // Update statistics
            updateReceiptStats();
        } else {
            showAlert(data.error || 'रसीद delete करताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error deleting receipt:', error);
        hideLoader(loader);
        showAlert('रसीद delete करताना त्रुटी आली!', 'danger');
    });
}

function updateReceiptStats() {
    // Get today's receipts count and total receipts
    fetch('/api/dashboard-stats', {
            credentials: 'same-origin'
        })
        .then(response => response.json())
        .then(stats => {
            const todayCount = document.getElementById('todayReceiptsCount');
            const totalCount = document.getElementById('totalReceiptsCount');
            
            if (todayCount) todayCount.textContent = stats.today_receipts || 0;
            if (totalCount) totalCount.textContent = stats.total_receipts || 0;
        })
        .catch(error => {
            console.error('Error updating receipt stats:', error);
        });
}

// Receipt Print Functions
function searchReceiptsForPrint() {
    const searchInput = document.getElementById('receiptPrintSearch');
    const query = searchInput.value.trim();
    
    if (!query) {
        showAlert('कृपया पावती क्रमांक किंवा विद्यार्थ्याचे नाव टाईप करा!', 'warning');
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/search/receipts?query=${encodeURIComponent(query)}`, {
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(receipts => {
            hideLoader(loader);
            displayReceiptsForPrint(receipts);
        })
        .catch(error => {
            console.error('Error searching receipts for print:', error);
            hideLoader(loader);
            showAlert('पावती शोधताना त्रुटी आली!', 'danger');
        });
}

function loadRecentReceiptsForPrint() {
    const loader = showLoader();
    
    fetch('/search/receipts?query=', {
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json'
            }
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return response.json();
        })
        .then(receipts => {
            hideLoader(loader);
            displayReceiptsForPrint(receipts);
        })
        .catch(error => {
            console.error('Error loading recent receipts for print:', error);
            hideLoader(loader);
            showAlert('नवीनतम पावत्या लोड करताना त्रुटी आली!', 'danger');
        });
}

function displayReceiptsForPrint(receipts) {
    const tableBody = document.getElementById('receiptPrintList');
    if (!tableBody) return;
    
    if (!receipts || receipts.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="8" class="text-center">कोणत्याही पावत्या आढळल्या नाहीत</td></tr>';
        return;
    }
    
    let html = '';
    receipts.forEach(receipt => {
        const paymentDate = new Date(receipt.payment_date).toLocaleDateString('hi-IN');
        const createdBy = receipt.created_by || 'Unknown';
        
        html += `
            <tr>
                <td><strong>${receipt.receipt_number}</strong></td>
                <td>${receipt.student_name}</td>
                <td>${receipt.student_standard} ${receipt.student_division}</td>
                <td>${paymentDate}</td>
                <td>₹${receipt.total_amount.toFixed(2)}</td>
                <td><span class="badge bg-secondary">${receipt.payment_mode}</span></td>
                <td><span class="badge bg-info">${createdBy}</span></td>
                <td>
                    <button class="btn btn-success btn-sm" onclick="printExistingReceipt(${receipt.id}, '${receipt.receipt_number}')">
                        <i class="fas fa-print"></i> प्रिंट
                    </button>
                </td>
            </tr>
        `;
    });
    
    tableBody.innerHTML = html;
}

function printExistingReceipt(receiptId, receiptNumber) {
    // Open receipt in new window/tab for printing
    const printUrl = `/view/receipt/${receiptId}`;
    const printWindow = window.open(printUrl, '_blank', 'width=800,height=600,scrollbars=yes,resizable=yes');
    
    if (printWindow) {
        printWindow.focus();
        showAlert(`पावती ${receiptNumber} प्रिंट के लिए तयार आहे!`, 'success');
    } else {
        showAlert('प्रिंट window उघडता आली नाही. कृपया popup blocker बंद करा.', 'warning');
    }
}

// Initialize receipt management when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Receipt Management event listeners
    const searchReceiptDeleteBtn = document.getElementById('searchReceiptDeleteBtn');
    if (searchReceiptDeleteBtn) {
        searchReceiptDeleteBtn.addEventListener('click', function() {
            searchReceiptsForDelete();
        });
    }

    const loadRecentReceiptsBtn = document.getElementById('loadRecentReceiptsBtn');
    if (loadRecentReceiptsBtn) {
        loadRecentReceiptsBtn.addEventListener('click', function() {
            loadRecentReceipts();
        });
    }

    // Allow searching by pressing Enter key in receipt search input
    const receiptDeleteSearch = document.getElementById('receiptDeleteSearch');
    if (receiptDeleteSearch) {
        receiptDeleteSearch.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchReceiptsForDelete();
            }
        });
    }
    
    // Receipt Print event listeners
    const searchReceiptPrintBtn = document.getElementById('searchReceiptPrintBtn');
    if (searchReceiptPrintBtn) {
        searchReceiptPrintBtn.addEventListener('click', function() {
            searchReceiptsForPrint();
        });
    }

    const loadRecentReceiptsPrintBtn = document.getElementById('loadRecentReceiptsPrintBtn');
    if (loadRecentReceiptsPrintBtn) {
        loadRecentReceiptsPrintBtn.addEventListener('click', function() {
            loadRecentReceiptsForPrint();
        });
    }

    // Allow searching by pressing Enter key in receipt print search input
    const receiptPrintSearch = document.getElementById('receiptPrintSearch');
    if (receiptPrintSearch) {
        receiptPrintSearch.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchReceiptsForPrint();
            }
        });
    }
    
    // Load initial stats when page loads
    updateReceiptStats();
});