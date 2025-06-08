// Fee Collection JavaScript for the Fee Management System

document.addEventListener('DOMContentLoaded', function() {
    // Load all students for selection
    loadStudents();
    
    // Set up student search functionality
    const studentSearchInput = document.getElementById('studentSearch');
    if (studentSearchInput) {
        studentSearchInput.addEventListener('input', function() {
            searchStudents(this.value);
        });
    }
    
    // Set up fee collection form submission
    const feeCollectionForm = document.getElementById('feeCollectionForm');
    if (feeCollectionForm) {
        feeCollectionForm.addEventListener('submit', function(e) {
            e.preventDefault();
            collectFees();
        });
    }
    
    // Load fee types for fee collection
    loadFeeTypesForCollection();
    
    // Load class-wise fee statistics
    loadClassWiseFeeStats();
    
    // Set up payment mode change event
    const paymentModeSelect = document.getElementById('paymentMode');
    if (paymentModeSelect) {
        paymentModeSelect.addEventListener('change', function() {
            toggleReferenceNumberField();
        });
        // Initialize on page load
        toggleReferenceNumberField();
    }
    
    // Set up print receipt search button
    const searchReceiptBtn = document.getElementById('searchReceiptBtn');
    if (searchReceiptBtn) {
        searchReceiptBtn.addEventListener('click', function() {
            const searchQuery = document.getElementById('receiptSearch').value;
            searchReceipts(searchQuery);
        });
    }
    
    // Load recent receipts when tab is clicked
    const printReceiptTab = document.getElementById('print-receipt-tab');
    if (printReceiptTab) {
        printReceiptTab.addEventListener('click', function() {
            loadRecentReceipts();
        });
    }
});

// Function to load all students
function loadStudents() {
    // Show empty list initially - students should search to see results
    const studentsList = document.getElementById('studentsList');
    if (studentsList) {
        studentsList.innerHTML = '<tr><td colspan="5" class="text-center text-muted">विद्यार्थी शोधण्यासाठी वरील search box वापरा</td></tr>';
    }
}

// Function to load all students (used internally)
function loadAllStudents() {
    const loader = showLoader();
    
    fetch('/api/students')
        .then(response => response.json())
        .then(students => {
            const studentsList = document.getElementById('studentsList');
            if (!studentsList) {
                hideLoader(loader);
                return;
            }
            
            studentsList.innerHTML = '';
            
            if (students.length === 0) {
                studentsList.innerHTML = '<tr><td colspan="5" class="text-center">कोणताही विद्यार्थी सापडला नाही</td></tr>';
                hideLoader(loader);
                return;
            }
            
            students.forEach(student => {
                const row = document.createElement('tr');
                row.dataset.studentId = student.id;
                row.innerHTML = `
                    <td>${student.name}</td>
                    <td>${student.roll_number}</td>
                    <td>${student.standard}</td>
                    <td>${student.division}</td>
                    <td>
                        <button type="button" class="btn btn-primary btn-sm select-student-btn">
                            निवडा
                        </button>
                    </td>
                `;
                
                studentsList.appendChild(row);
            });
            
            // Add event listeners for select buttons
            document.querySelectorAll('.select-student-btn').forEach(button => {
                button.addEventListener('click', function() {
                    const studentId = this.closest('tr').dataset.studentId;
                    const student = students.find(s => s.id == studentId);
                    selectStudent(student);
                });
            });
            
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error loading students:', error);
            hideLoader(loader);
            showAlert('विद्यार्थी लोड करताना त्रुटी आली!', 'danger');
        });
}

// Function to search students
function searchStudents(query) {
    if (!query || query.trim() === '') {
        // If search is empty, show empty list with instruction
        const studentsList = document.getElementById('studentsList');
        if (studentsList) {
            studentsList.innerHTML = '<tr><td colspan="5" class="text-center text-muted">विद्यार्थी शोधण्यासाठी वरील search box वापरा</td></tr>';
        }
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/students/search?query=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(students => {
            const studentsList = document.getElementById('studentsList');
            if (!studentsList) {
                hideLoader(loader);
                return;
            }
            
            studentsList.innerHTML = '';
            
            if (students.length === 0) {
                studentsList.innerHTML = '<tr><td colspan="5" class="text-center">कोणताही विद्यार्थी सापडला नाही</td></tr>';
                hideLoader(loader);
                return;
            }
            
            students.forEach(student => {
                const row = document.createElement('tr');
                row.dataset.studentId = student.id;
                row.innerHTML = `
                    <td>${student.name}</td>
                    <td>${student.roll_number}</td>
                    <td>${student.standard}</td>
                    <td>${student.division}</td>
                    <td>
                        <button type="button" class="btn btn-primary btn-sm select-student-btn">
                            निवडा
                        </button>
                    </td>
                `;
                
                studentsList.appendChild(row);
            });
            
            // Add event listeners for select buttons
            document.querySelectorAll('.select-student-btn').forEach(button => {
                button.addEventListener('click', function() {
                    const studentId = this.closest('tr').dataset.studentId;
                    const student = students.find(s => s.id == studentId);
                    selectStudent(student);
                });
            });
            
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error searching students:', error);
            hideLoader(loader);
            showAlert('विद्यार्थी शोधताना त्रुटी आली!', 'danger');
        });
}

// Function to select a student for fee collection
function selectStudent(student) {
    // Store selected student ID in a hidden field
    const selectedStudentIdInput = document.getElementById('selectedStudentId');
    if (selectedStudentIdInput) {
        selectedStudentIdInput.value = student.id;
    }
    
    // Display selected student info
    const selectedStudentInfo = document.getElementById('selectedStudentInfo');
    if (selectedStudentInfo) {
        selectedStudentInfo.innerHTML = `
            <div class="card mb-3">
                <div class="card-header" style="background-color: #FF9933; color: white;">
                    <strong><i class="fas fa-user-graduate me-2"></i>निवडलेला विद्यार्थी</strong>
                </div>
                <div class="card-body">
                    <h5 class="card-title" style="color: #000080;">${student.name}</h5>
                    <p class="card-text" style="color: #333;">
                        <strong>इयत्ता:</strong> ${student.standard} ${student.division}<br>
                        <strong>अनुक्रमांक:</strong> ${student.roll_number}<br>
                        <strong>प्रवेश क्रमांक:</strong> ${student.admission_number}
                    </p>
                </div>
            </div>
        `;
    }
    
    // Load fee types for this specific student (with class/division filtering)
    loadFeeTypesForStudent(student.id);
    
    // Hide student search and show fee collection form
    const studentSearchSection = document.getElementById('studentSearchSection');
    const feeCollectionSection = document.getElementById('feeCollectionSection');
    
    if (studentSearchSection && feeCollectionSection) {
        studentSearchSection.classList.add('d-none');
        feeCollectionSection.classList.remove('d-none');
    }
}

// Function to load fee types for specific student (with class/division filtering)
function loadFeeTypesForStudent(studentId) {
    // Load regular fees for this student
    fetch(`/api/fee_types?category=नियमित फी&student_id=${studentId}`)
        .then(response => response.json())
        .then(feeTypes => {
            const regularFeeList = document.getElementById('regularFeeList');
            
            if (regularFeeList) {
                regularFeeList.innerHTML = '';
                
                if (feeTypes.length === 0) {
                    regularFeeList.innerHTML = '<div class="alert alert-info">या विद्यार्थ्यासाठी कोणतेही नियमित फी प्रकार उपलब्ध नाहीत</div>';
                } else {
                    feeTypes.forEach(feeType => {
                        const feeItem = createFeeItemForCollection(feeType);
                        regularFeeList.appendChild(feeItem);
                    });
                }
            }
            
            // Now load package fees for this student
            return fetch(`/api/fee_types?category=पॅकेज फी&student_id=${studentId}`);
        })
        .then(response => response.json())
        .then(feeTypes => {
            const packageFeeList = document.getElementById('packageFeeList');
            
            if (packageFeeList) {
                packageFeeList.innerHTML = '';
                
                if (feeTypes.length === 0) {
                    packageFeeList.innerHTML = '<div class="alert alert-info">या विद्यार्थ्यासाठी कोणतेही पॅकेज फी प्रकार उपलब्ध नाहीत</div>';
                } else {
                    feeTypes.forEach(feeType => {
                        const feeItem = createFeeItemForCollection(feeType);
                        packageFeeList.appendChild(feeItem);
                    });
                }
            }
            
            // Add event listeners for fee amount inputs
            document.querySelectorAll('.fee-amount-input').forEach(input => {
                input.addEventListener('change', updateTotalAmount);
                input.addEventListener('input', updateTotalAmount);
            });
            
            // Add event listeners for fee checkboxes
            document.querySelectorAll('.fee-checkbox').forEach(checkbox => {
                checkbox.addEventListener('change', function() {
                    const amountInput = this.closest('.fee-item').querySelector('.fee-amount-input');
                    amountInput.disabled = !this.checked;
                    
                    if (!this.checked) {
                        amountInput.value = 0;
                    } else {
                        amountInput.value = amountInput.dataset.defaultAmount;
                    }
                    
                    updateTotalAmount();
                });
            });
        })
        .catch(error => {
            console.error('Error loading fee types for collection:', error);
            showAlert('फी प्रकार लोड करताना त्रुटी आली!', 'danger');
        });
}

// Function to load fee types for collection (general - without student filtering)
function loadFeeTypesForCollection() {
    // Load regular fees
    fetch('/api/fee_types?category=नियमित फी')
        .then(response => response.json())
        .then(feeTypes => {
            const regularFeeList = document.getElementById('regularFeeList');
            
            if (regularFeeList) {
                regularFeeList.innerHTML = '';
                
                if (feeTypes.length === 0) {
                    regularFeeList.innerHTML = '<div class="alert alert-info">कोणतेही नियमित फी प्रकार उपलब्ध नाहीत</div>';
                } else {
                    feeTypes.forEach(feeType => {
                        const feeItem = createFeeItemForCollection(feeType);
                        regularFeeList.appendChild(feeItem);
                    });
                }
            }
            
            // Now load package fees
            return fetch('/api/fee_types?category=पॅकेज फी');
        })
        .then(response => response.json())
        .then(feeTypes => {
            const packageFeeList = document.getElementById('packageFeeList');
            
            if (packageFeeList) {
                packageFeeList.innerHTML = '';
                
                if (feeTypes.length === 0) {
                    packageFeeList.innerHTML = '<div class="alert alert-info">कोणतेही पॅकेज फी प्रकार उपलब्ध नाहीत</div>';
                } else {
                    feeTypes.forEach(feeType => {
                        const feeItem = createFeeItemForCollection(feeType);
                        packageFeeList.appendChild(feeItem);
                    });
                }
            }
            
            // Add event listeners for fee amount inputs
            document.querySelectorAll('.fee-amount-input').forEach(input => {
                input.addEventListener('change', updateTotalAmount);
                input.addEventListener('input', updateTotalAmount);
            });
            
            // Add event listeners for fee checkboxes
            document.querySelectorAll('.fee-checkbox').forEach(checkbox => {
                checkbox.addEventListener('change', function() {
                    const amountInput = this.closest('.fee-item').querySelector('.fee-amount-input');
                    amountInput.disabled = !this.checked;
                    
                    if (!this.checked) {
                        amountInput.value = 0;
                    } else {
                        amountInput.value = amountInput.dataset.defaultAmount;
                    }
                    
                    updateTotalAmount();
                });
            });
        })
        .catch(error => {
            console.error('Error loading fee types for collection:', error);
            showAlert('फी प्रकार लोड करताना त्रुटी आली!', 'danger');
        });
}

// Function to create a fee item for collection
function createFeeItemForCollection(feeType) {
    const feeItem = document.createElement('div');
    feeItem.className = 'fee-item mb-3 row';
    feeItem.dataset.feeId = feeType.id;
    feeItem.style.backgroundColor = '#f8f9fa';
    feeItem.style.padding = '10px';
    feeItem.style.borderRadius = '5px';
    feeItem.style.border = '1px solid #dee2e6';
    
    feeItem.innerHTML = `
        <div class="col-md-6">
            <div class="form-check">
                <input type="checkbox" class="form-check-input fee-checkbox" id="fee_${feeType.id}">
                <label class="form-check-label" for="fee_${feeType.id}" style="color: #333; font-weight: 500;">${feeType.name}</label>
            </div>
        </div>
        <div class="col-md-6">
            <input type="number" class="form-control fee-amount-input" 
                   data-fee-id="${feeType.id}"
                   data-default-amount="${feeType.amount}"
                   value="0" min="0" step="1" 
                   style="background-color: #fff !important; color: #000080 !important; font-weight: 500;"
                   disabled>
        </div>
    `;
    
    return feeItem;
}

// Function to update the total amount
function updateTotalAmount() {
    let total = 0;
    
    document.querySelectorAll('.fee-amount-input').forEach(input => {
        if (!input.disabled) {
            total += parseFloat(input.value) || 0;
        }
    });
    
    const totalAmountDisplay = document.getElementById('totalAmount');
    if (totalAmountDisplay) {
        totalAmountDisplay.textContent = formatCurrency(total);
    }
    
    const totalAmountInput = document.getElementById('totalAmountInput');
    if (totalAmountInput) {
        totalAmountInput.value = total;
    }
}

// Function to toggle reference number field based on payment mode
function toggleReferenceNumberField() {
    const paymentModeSelect = document.getElementById('paymentMode');
    const referenceNumberGroup = document.getElementById('referenceNumberGroup');
    const paymentDateGroup = document.getElementById('paymentDateGroup');
    
    if (!paymentModeSelect || !referenceNumberGroup) return;
    
    const paymentMode = paymentModeSelect.value;
    const isCash = paymentMode === 'रोख';
    
    if (isCash) {
        referenceNumberGroup.classList.add('d-none');
        if (paymentDateGroup) paymentDateGroup.classList.add('d-none');
    } else {
        referenceNumberGroup.classList.remove('d-none');
        
        // Show payment date field for online payments
        if (paymentMode === 'ऑनलाइन' && paymentDateGroup) {
            paymentDateGroup.classList.remove('d-none');
            // Set default date to today
            const today = new Date().toISOString().split('T')[0];
            const paymentDateInput = document.getElementById('paymentDate');
            if (paymentDateInput) {
                paymentDateInput.value = today;
            }
        } else if (paymentDateGroup) {
            paymentDateGroup.classList.add('d-none');
            const paymentDateInput = document.getElementById('paymentDate');
            if (paymentDateInput) {
                paymentDateInput.value = '';
            }
        }
    }
}

// Function to collect fees
function collectFees() {
    const selectedStudentIdInput = document.getElementById('selectedStudentId');
    const paymentModeSelect = document.getElementById('paymentMode');
    const paymentReferenceInput = document.getElementById('paymentReference');
    const totalAmountInput = document.getElementById('totalAmountInput');
    
    if (!selectedStudentIdInput || !paymentModeSelect || !totalAmountInput) {
        showAlert('फॉर्म भरताना त्रुटी आली!', 'danger');
        return;
    }
    
    const studentId = selectedStudentIdInput.value;
    const paymentMode = paymentModeSelect.value;
    const paymentReference = paymentReferenceInput ? paymentReferenceInput.value : '';
    const totalAmount = parseFloat(totalAmountInput.value) || 0;
    
    if (!studentId || totalAmount <= 0) {
        showAlert('कृपया योग्य विद्यार्थी आणि फी निवडा!', 'danger');
        return;
    }
    
    // Collect fee details
    const feeDetails = [];
    document.querySelectorAll('.fee-checkbox:checked').forEach(checkbox => {
        const feeItem = checkbox.closest('.fee-item');
        const feeId = feeItem.dataset.feeId;
        const amountInput = feeItem.querySelector('.fee-amount-input');
        const amount = parseFloat(amountInput.value) || 0;
        
        if (amount > 0) {
            feeDetails.push({
                fee_type_id: feeId,
                amount: amount
            });
        }
    });
    
    if (feeDetails.length === 0) {
        showAlert('कृपया किमान एक फी प्रकार निवडा!', 'danger');
        return;
    }
    
    const loader = showLoader();
    
    // Send fee collection data to server
    // Get mobile number for SMS
    const mobileNumber = document.getElementById('mobileNumber').value.trim();
    
    // Get payment date if online payment
    let paymentDate = null;
    if (paymentMode === 'ऑनलाइन') {
        const paymentDateInput = document.getElementById('paymentDate');
        if (paymentDateInput && paymentDateInput.value) {
            paymentDate = paymentDateInput.value;
        }
    }
    
    fetch('/api/collect_fee', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            student_id: studentId,
            fee_details: feeDetails,
            payment_mode: paymentMode,
            payment_reference: paymentReference,
            payment_date: paymentDate,
            total_amount: totalAmount,
            mobile_number: mobileNumber
        })
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            // Show success message with SMS status
            let successMessage = `फी यशस्वीपणे भरली गेली! पावती क्र.: ${data.receipt_number}`;
            if (data.sms_sent) {
                successMessage += '\n📱 SMS यशस्वीपणे पाठवली गेली!';
            } else if (mobileNumber) {
                successMessage += '\n⚠️ SMS पाठवताना त्रुटी झाली.';
            }
            
            showAlert(successMessage, 'success');
            
            // Show receipt options
            showReceiptOptions(data.receipt_id);
            
            // Reset form and go back to student search
            resetFeeCollectionForm();
        }
    })
    .catch(error => {
        console.error('Error collecting fees:', error);
        hideLoader(loader);
        showAlert('फी जमा करताना त्रुटी आली!', 'danger');
    });
}

// Function to show receipt options in a modal dialog
function showReceiptOptions(receiptId) {
    // Create modal HTML
    const modalHTML = `
    <div class="modal fade" id="receiptOptionsModal" tabindex="-1" aria-labelledby="receiptOptionsModalLabel" aria-hidden="true">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header" style="background-color: #FF9933; color: white;">
                    <h5 class="modal-title" id="receiptOptionsModalLabel">पावती प्रिंट करा</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal" aria-label="Close"></button>
                </div>
                <div class="modal-body">
                    <p class="lead text-center">पावती यशस्वीपणे तयार केली आहे.</p>
                    
                    <div class="row mt-4 justify-content-center">
                        <div class="col-md-8">
                            <div class="card">
                                <div class="card-header text-center" style="background-color: #046A38; color: white;">
                                    <h5 class="mb-0">पावती प्रिंट करा</h5>
                                </div>
                                <div class="card-body text-center">
                                    <p class="card-text mb-4">मूळ आणि नक्कल यांसह A4 पेजवर दोन पावत्या प्रिंट करा</p>
                                    <a href="/receipt/${receiptId}" target="_blank" class="btn btn-success btn-lg">
                                        <i class="fas fa-print me-2"></i> पावती प्रिंट करा
                                    </a>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">बंद करा</button>
                </div>
            </div>
        </div>
    </div>
    `;
    
    // Add modal to document
    const modalContainer = document.createElement('div');
    modalContainer.innerHTML = modalHTML;
    document.body.appendChild(modalContainer);
    
    // Initialize and show the modal
    const modal = new bootstrap.Modal(document.getElementById('receiptOptionsModal'));
    modal.show();
    
    // Remove modal from DOM when it's hidden
    document.getElementById('receiptOptionsModal').addEventListener('hidden.bs.modal', function() {
        document.body.removeChild(modalContainer);
    });
}

// Function to show success message after fee collection and open receipt
function showSuccessMessage(receiptId) {
    // Create alert HTML
    const alertHTML = `
    <div class="alert alert-success alert-dismissible fade show" role="alert">
        <h4 class="alert-heading"><i class="fas fa-check-circle me-2"></i>यशस्वी!</h4>
        <p>फी यशस्वीरित्या जमा केली गेली आहे. पावती आपोआप उघडत आहे...</p>
        <hr>
        <div class="d-flex justify-content-center">
            <a href="/receipt/${receiptId}" target="_blank" class="btn btn-sm btn-primary me-2">
                <i class="fas fa-print me-1"></i> एकल पावती पहा
            </a>
            <a href="/receipt/${receiptId}?format=dual" target="_blank" class="btn btn-sm btn-success">
                <i class="fas fa-copy me-1"></i> दुहेरी पावती पहा
            </a>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    </div>
    `;
    
    // Add the alert to the page
    const alertContainer = document.createElement('div');
    alertContainer.className = 'mb-4';
    alertContainer.innerHTML = alertHTML;
    
    const studentSearchSection = document.getElementById('studentSearchSection');
    studentSearchSection.insertBefore(alertContainer, studentSearchSection.firstChild);
    
    // Automatically open the dual receipt in a new tab
    setTimeout(() => {
        window.open(`/receipt/${receiptId}?format=dual`, '_blank');
    }, 500);
    
    // Auto-remove the alert after 15 seconds
    setTimeout(() => {
        if (alertContainer.parentNode) {
            alertContainer.parentNode.removeChild(alertContainer);
        }
    }, 15000);
}

// Function to switch to receipt tab and highlight a receipt
function switchToReceiptTab(receiptId) {
    // Switch to the receipt tab
    const printReceiptTab = document.getElementById('print-receipt-tab');
    if (printReceiptTab) {
        bootstrap.Tab.getOrCreateInstance(printReceiptTab).show();
        
        // Load receipts with the specific one
        if (receiptId) {
            searchReceipts(receiptId);
        } else {
            loadRecentReceipts();
        }
    }
}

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
        
        // Format date
        const paymentDate = new Date(receipt.payment_date);
        const formattedDate = `${paymentDate.getDate()}-${paymentDate.getMonth() + 1}-${paymentDate.getFullYear()}`;
        
        row.innerHTML = `
            <td>${receipt.receipt_number}</td>
            <td>${receipt.student_name}</td>
            <td>${receipt.student_standard} ${receipt.student_division}</td>
            <td>${formattedDate}</td>
            <td>${formatCurrency(receipt.total_amount)}</td>
            <td>${receipt.payment_mode}</td>
            <td>
                <div class="btn-group">
                    <a href="/receipt/${receipt.id}" target="_blank" class="btn btn-primary btn-sm me-1">
                        <i class="fas fa-print"></i> एकल
                    </a>
                    <a href="/dual_receipt/${receipt.id}" target="_blank" class="btn btn-success btn-sm">
                        <i class="fas fa-copy"></i> दुहेरी
                    </a>
                </div>
            </td>
        `;
        
        receiptsList.appendChild(row);
    });
}

// Function to reset fee collection form
function resetFeeCollectionForm() {
    // Reset selected student
    const selectedStudentIdInput = document.getElementById('selectedStudentId');
    if (selectedStudentIdInput) {
        selectedStudentIdInput.value = '';
    }
    
    const selectedStudentInfo = document.getElementById('selectedStudentInfo');
    if (selectedStudentInfo) {
        selectedStudentInfo.innerHTML = '';
    }
    
    // Reset fee checkboxes and amounts
    document.querySelectorAll('.fee-checkbox').forEach(checkbox => {
        checkbox.checked = false;
    });
    
    document.querySelectorAll('.fee-amount-input').forEach(input => {
        input.value = 0;
        input.disabled = true;
    });
    
    // Reset payment fields
    const paymentModeSelect = document.getElementById('paymentMode');
    if (paymentModeSelect) {
        paymentModeSelect.value = 'रोख';
        toggleReferenceNumberField();
    }
    
    const paymentReferenceInput = document.getElementById('paymentReference');
    if (paymentReferenceInput) {
        paymentReferenceInput.value = '';
    }
    
    // Reset total
    updateTotalAmount();
    
    // Show student search section again
    const studentSearchSection = document.getElementById('studentSearchSection');
    const feeCollectionSection = document.getElementById('feeCollectionSection');
    
    if (studentSearchSection && feeCollectionSection) {
        studentSearchSection.classList.remove('d-none');
        feeCollectionSection.classList.add('d-none');
    }
    
    // Clear student search input
    const studentSearchInput = document.getElementById('studentSearch');
    if (studentSearchInput) {
        studentSearchInput.value = '';
    }
    
    // Reload students list
    loadStudents();
    
    // Reload class-wise stats after fee collection
    loadClassWiseFeeStats();
}

// Load class-wise fee collection statistics
function loadClassWiseFeeStats() {
    fetch('/api/class_wise_fee_stats')
        .then(response => response.json())
        .then(data => {
            const statsContainer = document.getElementById('classWiseFeeStats');
            if (!statsContainer) return;
            
            if (data.length === 0) {
                statsContainer.innerHTML = '<div class="col-12"><p class="text-muted">अद्याप कोणतीही फी संकलन झालेली नाही</p></div>';
                return;
            }
            
            let statsHtml = '';
            data.forEach(stat => {
                const progressBarColor = stat.percentage > 75 ? 'success' : 
                                       stat.percentage > 50 ? 'warning' : 'danger';
                
                statsHtml += `
                    <div class="col-md-3 col-sm-6 mb-3">
                        <div class="card border-primary">
                            <div class="card-body text-center">
                                <h6 class="card-title text-primary">इयत्ता ${stat.class}</h6>
                                <div class="mb-2">
                                    <small class="text-muted">एकूण विद्यार्थी: ${stat.total_students}</small>
                                </div>
                                <div class="mb-2">
                                    <strong>₹${formatCurrency(stat.total_collected)}</strong>
                                    <br><small class="text-muted">${stat.total_receipts} पावत्या</small>
                                </div>
                                <div class="progress" style="height: 8px;">
                                    <div class="progress-bar bg-${progressBarColor}" 
                                         role="progressbar" 
                                         style="width: ${stat.percentage}%"
                                         aria-valuenow="${stat.percentage}" 
                                         aria-valuemin="0" 
                                         aria-valuemax="100">
                                    </div>
                                </div>
                                <small class="text-muted">${stat.percentage}% संकलन</small>
                            </div>
                        </div>
                    </div>
                `;
            });
            
            statsContainer.innerHTML = statsHtml;
        })
        .catch(error => {
            console.error('Error loading class-wise stats:', error);
            const statsContainer = document.getElementById('classWiseFeeStats');
            if (statsContainer) {
                statsContainer.innerHTML = '<div class="col-12"><p class="text-danger">आकडेवारी लोड करण्यात त्रुटी</p></div>';
            }
        });
}

// Enable/disable SMS button based on mobile number and selected student
function toggleSmsButton() {
    const mobileNumber = document.getElementById('mobileNumber').value.trim();
    const smsBtn = document.getElementById('sendSmsBtn');
    const selectedStudent = document.querySelector('.selected-student');
    
    if (mobileNumber.length >= 10 && selectedStudent) {
        smsBtn.disabled = false;
    } else {
        smsBtn.disabled = true;
    }
}

// Send SMS manually
function sendSmsManually() {
    const mobileNumber = document.getElementById('mobileNumber').value.trim();
    const selectedStudent = document.querySelector('.selected-student');
    
    if (!mobileNumber || !selectedStudent) {
        showAlert('कृपया विद्यार्थी निवडा आणि मोबाइल नंबर द्या', 'warning');
        return;
    }
    
    if (mobileNumber.length < 10) {
        showAlert('कृपया वैध मोबाइल नंबर द्या', 'warning');
        return;
    }
    
    const loader = showLoader();
    
    fetch('/api/send_sms', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            mobile_number: mobileNumber,
            student_name: selectedStudent.textContent,
            message_type: 'test'
        })
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert('SMS यशस्वीपणे पाठवली गेली!', 'success');
        } else {
            showAlert('SMS पाठवताना त्रुटी झाली: ' + (data.error || 'अज्ञात त्रुटी'), 'error');
        }
    })
    .catch(error => {
        console.error('Error sending SMS:', error);
        hideLoader(loader);
        showAlert('SMS पाठवताना त्रुटी झाली', 'error');
    });
}

// Add event listener for mobile number input
document.addEventListener('DOMContentLoaded', function() {
    const mobileNumberInput = document.getElementById('mobileNumber');
    if (mobileNumberInput) {
        mobileNumberInput.addEventListener('input', toggleSmsButton);
    }
});
