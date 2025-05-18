// Settings page JavaScript for the Fee Management System

document.addEventListener('DOMContentLoaded', function() {
    // Load fee types when the settings page loads
    loadFeeTypes();
    
    // Handle the fee types form submission
    const feeSettingsForm = document.getElementById('feeSettingsForm');
    if (feeSettingsForm) {
        feeSettingsForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveFeeTypes();
        });
    }
    
    // Handle adding new fee type
    const addFeeTypeForm = document.getElementById('addFeeTypeForm');
    if (addFeeTypeForm) {
        addFeeTypeForm.addEventListener('submit', function(e) {
            e.preventDefault();
            addNewFeeType();
        });
    }
});

// Function to load fee types from the server
function loadFeeTypes() {
    const loader = showLoader();
    
    fetch('/api/fee_types')
        .then(response => response.json())
        .then(feeTypes => {
            const regularFeeTableBody = document.getElementById('regularFeeTableBody');
            const otherFeeTableBody = document.getElementById('otherFeeTableBody');
            
            if (regularFeeTableBody) regularFeeTableBody.innerHTML = '';
            if (otherFeeTableBody) otherFeeTableBody.innerHTML = '';
            
            feeTypes.forEach(feeType => {
                const row = createFeeTypeRow(feeType);
                
                if (feeType.category === 'नियमित फी' && regularFeeTableBody) {
                    regularFeeTableBody.appendChild(row);
                } else if (otherFeeTableBody) {
                    otherFeeTableBody.appendChild(row);
                }
            });
            
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error loading fee types:', error);
            hideLoader(loader);
            showAlert('फी प्रकार लोड करताना त्रुटी आली!', 'danger');
        });
}

// Function to create a table row for a fee type
function createFeeTypeRow(feeType) {
    const row = document.createElement('tr');
    row.dataset.feeId = feeType.id;
    
    row.innerHTML = `
        <td>${feeType.name}</td>
        <td>
            <input type="number" class="form-control fee-amount-input" 
                   value="${feeType.amount}" min="0" step="1"
                   data-original-value="${feeType.amount}">
        </td>
    `;
    
    return row;
}

// Function to save fee types
function saveFeeTypes() {
    const loader = showLoader();
    
    // Get all fee amount inputs
    const feeInputs = document.querySelectorAll('.fee-amount-input');
    const updatedFees = [];
    
    feeInputs.forEach(input => {
        const feeId = input.closest('tr').dataset.feeId;
        const amount = parseFloat(input.value);
        
        updatedFees.push({
            id: feeId,
            amount: amount
        });
    });
    
    // Send updated fees to the server
    fetch('/api/fee_types/update', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(updatedFees)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            hideLoader(loader);
            showAlert('फी रक्कम यशस्वीरित्या अपडेट केली गेली!');
            
            // Update original values
            feeInputs.forEach(input => {
                input.dataset.originalValue = input.value;
            });
        }
    })
    .catch(error => {
        console.error('Error saving fee types:', error);
        hideLoader(loader);
        showAlert('फी रक्कम अपडेट करताना त्रुटी आली!', 'danger');
    });
}

// Function to add a new fee type
function addNewFeeType() {
    const nameInput = document.getElementById('newFeeName');
    const amountInput = document.getElementById('newFeeAmount');
    const categorySelect = document.getElementById('newFeeCategory');
    
    if (!nameInput || !amountInput || !categorySelect) return;
    
    const name = nameInput.value.trim();
    const amount = parseFloat(amountInput.value);
    const category = categorySelect.value;
    
    if (!name || isNaN(amount)) {
        showAlert('कृपया सर्व आवश्यक माहिती भरा!', 'danger');
        return;
    }
    
    const loader = showLoader();
    
    fetch('/api/fee_types/add', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            name: name,
            amount: amount,
            category: category
        })
    })
    .then(response => response.json())
    .then(newFeeType => {
        hideLoader(loader);
        
        if (newFeeType.id) {
            showAlert('नवीन फी प्रकार यशस्वीरित्या जोडला गेला!');
            
            // Reset form
            nameInput.value = '';
            amountInput.value = '';
            
            // Reload fee types
            loadFeeTypes();
        }
    })
    .catch(error => {
        console.error('Error adding fee type:', error);
        hideLoader(loader);
        showAlert('नवीन फी प्रकार जोडताना त्रुटी आली!', 'danger');
    });
}
