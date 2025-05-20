// Print Receipts JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Load recent receipts when page loads
    loadRecentReceipts();
    
    // Set up receipt search button
    const searchReceiptBtn = document.getElementById('searchReceiptBtn');
    if (searchReceiptBtn) {
        searchReceiptBtn.addEventListener('click', function() {
            const searchQuery = document.getElementById('receiptSearch').value;
            searchReceipts(searchQuery);
        });
    }
    
    // Set up receipt search input for enter key
    const receiptSearchInput = document.getElementById('receiptSearch');
    if (receiptSearchInput) {
        receiptSearchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchReceipts(this.value);
            }
        });
    }
});

// Function to load recent receipts
function loadRecentReceipts() {
    const loader = showLoader();
    
    fetch('/api/receipts/recent')
        .then(response => response.json())
        .then(receipts => {
            const receiptsList = document.getElementById('receiptsList');
            if (!receiptsList) {
                hideLoader(loader);
                return;
            }
            
            updateReceiptsList(receipts, receiptsList);
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error loading recent receipts:', error);
            hideLoader(loader);
            showAlert('पावत्या लोड करताना त्रुटी आली!', 'danger');
        });
}

// Function to search receipts
function searchReceipts(query) {
    if (!query) {
        loadRecentReceipts();
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/receipts/search?query=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(receipts => {
            const receiptsList = document.getElementById('receiptsList');
            if (!receiptsList) {
                hideLoader(loader);
                return;
            }
            
            updateReceiptsList(receipts, receiptsList);
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error searching receipts:', error);
            hideLoader(loader);
            showAlert('पावत्या शोधताना त्रुटी आली!', 'danger');
        });
}

// Function to update receipts list
function updateReceiptsList(receipts, receiptsList) {
    receiptsList.innerHTML = '';
    
    if (receipts.length === 0) {
        receiptsList.innerHTML = '<tr><td colspan="7" class="text-center">कोणतीही पावती सापडली नाही</td></tr>';
        return;
    }
    
    receipts.forEach(receipt => {
        const row = document.createElement('tr');
        row.dataset.receiptId = receipt.id;
        
        // Format date (coming as ISO string or formatted date)
        let formattedDate = receipt.payment_date;
        if (receipt.payment_date && receipt.payment_date.includes('T')) {
            const paymentDate = new Date(receipt.payment_date);
            formattedDate = `${paymentDate.getDate()}-${paymentDate.getMonth() + 1}-${paymentDate.getFullYear()}`;
        }
        
        row.innerHTML = `
            <td>${receipt.receipt_number}</td>
            <td>${receipt.student_name}</td>
            <td>${receipt.student_standard} ${receipt.student_division || ''}</td>
            <td>${formattedDate}</td>
            <td>${formatCurrency(receipt.total_amount)}</td>
            <td>${receipt.payment_mode}</td>
            <td>
                <div class="btn-group">
                    <a href="/receipt/${receipt.id}" target="_blank" class="btn btn-primary btn-sm me-1">
                        <i class="fas fa-print"></i> एकल
                    </a>
                    <a href="/receipt/${receipt.id}?format=dual" target="_blank" class="btn btn-success btn-sm">
                        <i class="fas fa-copy"></i> दुहेरी
                    </a>
                </div>
            </td>
        `;
        
        receiptsList.appendChild(row);
    });
}

// Function to show loader
function showLoader() {
    const loader = document.createElement('div');
    loader.className = 'loading-overlay';
    loader.innerHTML = '<div class="spinner-border text-primary" role="status"><span class="visually-hidden">लोड होत आहे...</span></div>';
    document.body.appendChild(loader);
    return loader;
}

// Function to hide loader
function hideLoader(loader) {
    document.body.removeChild(loader);
}

// Function to show alert
function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    const container = document.querySelector('.card-body');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// Function to format currency
function formatCurrency(amount) {
    if (amount === undefined || amount === null) {
        return '₹0.00';
    }
    
    return '₹' + parseFloat(amount).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}