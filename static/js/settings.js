// Settings page JavaScript for the Fee Management System

document.addEventListener('DOMContentLoaded', function() {
    // Load fee types when the settings page loads
    loadFeeTypes();
    
    // Handle tab switching to load appropriate fee types
    const feeSettingsTabs = document.getElementById('feeSettingsTabs');
    if (feeSettingsTabs) {
        feeSettingsTabs.addEventListener('click', function(e) {
            const tabButton = e.target.closest('[data-bs-toggle="tab"]');
            if (tabButton) {
                const targetId = tabButton.getAttribute('data-bs-target');
                if (targetId === '#regular-fee') {
                    loadFeeTypes('नियमित फी');
                } else if (targetId === '#package-fee') {
                    loadFeeTypes('पॅकेज फी');
                }
            }
        });
    }
    
    // Handle the fee types form submission
    const feeSettingsForm = document.getElementById('feeSettingsForm');
    if (feeSettingsForm) {
        feeSettingsForm.addEventListener('submit', function(e) {
            e.preventDefault();
            saveFeeTypes();
        });
    }
    
    // Handle student search in the manage students tab
    const searchStudentBtn = document.getElementById('searchStudentBtn');
    if (searchStudentBtn) {
        searchStudentBtn.addEventListener('click', function() {
            searchStudentsForManagement();
        });
    }
    
    // Allow searching by pressing Enter key in student search input
    const studentSearchInput = document.getElementById('studentSearchInput');
    if (studentSearchInput) {
        studentSearchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchStudentsForManagement();
            }
        });
    }

    // Receipt Management functionality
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
    
    // Handle student search for modification
    const searchStudentForModifyBtn = document.getElementById('searchStudentForModifyBtn');
    if (searchStudentForModifyBtn) {
        searchStudentForModifyBtn.addEventListener('click', function() {
            searchStudentsForModification();
        });
    }
    
    // Allow searching by pressing Enter key in student modify search input
    const studentModifySearchInput = document.getElementById('studentModifySearchInput');
    if (studentModifySearchInput) {
        studentModifySearchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                searchStudentsForModification();
            }
        });
    }
    
    // Setup event delegation for edit student buttons
    const studentModifyResultsBody = document.getElementById('studentModifyResultsBody');
    if (studentModifyResultsBody) {
        studentModifyResultsBody.addEventListener('click', function(e) {
            const editBtn = e.target.closest('.edit-student-btn');
            if (editBtn) {
                const studentId = editBtn.dataset.studentId;
                loadStudentForEditing(studentId);
            }
        });
    }
    
    // Handle the student update form submission
    const updateStudentForm = document.getElementById('updateStudentForm');
    if (updateStudentForm) {
        updateStudentForm.addEventListener('submit', function(e) {
            e.preventDefault();
            updateStudent();
        });
    }
    
    // Handle cancel edit button
    const cancelEditBtn = document.getElementById('cancelEditBtn');
    if (cancelEditBtn) {
        cancelEditBtn.addEventListener('click', function() {
            document.getElementById('studentEditForm').classList.add('d-none');
        });
    }
    
    // Setup template download links
    const downloadRegularFeeTemplateBtn = document.getElementById('downloadRegularFeeTemplate');
    if (downloadRegularFeeTemplateBtn) {
        downloadRegularFeeTemplateBtn.href = '/download/regular_fee_template';
    }
    
    const downloadPackageFeeTemplateBtn = document.getElementById('downloadPackageFeeTemplate');
    if (downloadPackageFeeTemplateBtn) {
        downloadPackageFeeTemplateBtn.href = '/download/package_fee_template';
    }
    
    // Handle delete student button clicks using event delegation
    const studentResultsBody = document.getElementById('studentResultsBody');
    if (studentResultsBody) {
        studentResultsBody.addEventListener('click', function(e) {
            const deleteBtn = e.target.closest('.delete-student-btn');
            if (deleteBtn) {
                const studentId = deleteBtn.dataset.studentId;
                const studentName = deleteBtn.dataset.studentName;
                
                if (confirm(`तुम्हाला खरंच विद्यार्थी "${studentName}" हटवायचा आहे का? ही क्रिया मागे घेता येणार नाही.`)) {
                    deleteStudent(studentId);
                }
            }
        });
    }
    
    // Handle delete all students button
    const deleteAllFeeRecordsBtn = document.getElementById('deleteAllFeeRecordsBtn');
    if (deleteAllFeeRecordsBtn) {
        deleteAllFeeRecordsBtn.addEventListener('click', function() {
            deleteAllFeeRecords();
        });
    }
    
    const deleteAllStudentsBtn = document.getElementById('deleteAllStudentsBtn');
    if (deleteAllStudentsBtn) {
        deleteAllStudentsBtn.addEventListener('click', function() {
            deleteAllStudents();
        });
    }
    
    // Handle package fee types form submission
    const packageFeeSettingsForm = document.getElementById('packageFeeSettingsForm');
    if (packageFeeSettingsForm) {
        packageFeeSettingsForm.addEventListener('submit', function(e) {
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
    
    // Handle regular fee file upload
    const regularFeeUploadForm = document.getElementById('regularFeeUploadForm');
    if (regularFeeUploadForm) {
        regularFeeUploadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            uploadFeeFile('regular');
        });
    }
    
    // Handle package fee file upload
    const packageFeeUploadForm = document.getElementById('packageFeeUploadForm');
    if (packageFeeUploadForm) {
        packageFeeUploadForm.addEventListener('submit', function(e) {
            e.preventDefault();
            uploadFeeFile('package');
        });
    }
    
    // Template download links - already setup earlier
    document.getElementById('downloadRegularFeeTemplate')?.setAttribute('href', '/download/regular_fee_template');
    document.getElementById('downloadPackageFeeTemplate')?.setAttribute('href', '/download/package_fee_template');
});

// Function to load fee types from the server
function loadFeeTypes(category = null) {
    const loader = showLoader();
    
    if (category) {
        // Load specific category
        fetch(`/api/fee_types?category=${encodeURIComponent(category)}`)
            .then(response => response.json())
            .then(feeTypes => {
                const tableBodyId = category === 'नियमित फी' ? 'regularFeeTableBody' : 'packageFeeTableBody';
                const tableBody = document.getElementById(tableBodyId);
                
                if (tableBody) tableBody.innerHTML = '';
                
                if (feeTypes.length === 0 && tableBody) {
                    tableBody.innerHTML = '<tr><td colspan="3" class="text-center">कोणताही फी प्रकार उपलब्ध नाही</td></tr>';
                } else {
                    feeTypes.forEach(feeType => {
                        const row = createFeeTypeRow(feeType);
                        if (tableBody) {
                            tableBody.appendChild(row);
                        }
                    });
                }
                
                hideLoader(loader);
            })
            .catch(error => {
                console.error('Error loading fee types:', error);
                hideLoader(loader);
                showAlert('फी प्रकार लोड करताना त्रुटी आली!', 'danger');
            });
    } else {
        // Load both categories (initial load)
        fetch('/api/fee_types?category=नियमित फी')
            .then(response => response.json())
            .then(feeTypes => {
                const regularFeeTableBody = document.getElementById('regularFeeTableBody');
                
                if (regularFeeTableBody) regularFeeTableBody.innerHTML = '';
                
                if (feeTypes.length === 0 && regularFeeTableBody) {
                    regularFeeTableBody.innerHTML = '<tr><td colspan="3" class="text-center">कोणताही फी प्रकार उपलब्ध नाही</td></tr>';
                } else {
                    feeTypes.forEach(feeType => {
                        const row = createFeeTypeRow(feeType);
                        if (regularFeeTableBody) {
                            regularFeeTableBody.appendChild(row);
                        }
                    });
                }
                
                // Now load package fees
                return fetch('/api/fee_types?category=पॅकेज फी');
            })
            .then(response => response.json())
            .then(feeTypes => {
                const packageFeeTableBody = document.getElementById('packageFeeTableBody');
                
                if (packageFeeTableBody) packageFeeTableBody.innerHTML = '';
                
                if (feeTypes.length === 0 && packageFeeTableBody) {
                    packageFeeTableBody.innerHTML = '<tr><td colspan="3" class="text-center">कोणताही फी प्रकार उपलब्ध नाही</td></tr>';
                } else {
                    feeTypes.forEach(feeType => {
                        const row = createFeeTypeRow(feeType);
                        if (packageFeeTableBody) {
                            packageFeeTableBody.appendChild(row);
                        }
                    });
                }
                
                hideLoader(loader);
            })
            .catch(error => {
                console.error('Error loading fee types:', error);
                hideLoader(loader);
                showAlert('फी प्रकार लोड करताना त्रुटी आली!', 'danger');
            });
    }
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
        <td>
            <button type="button" class="btn btn-danger btn-sm delete-fee-btn" data-fee-id="${feeType.id}">
                <i class="fas fa-trash"></i>
            </button>
        </td>
    `;
    
    // Add event listener to delete button
    const deleteButton = row.querySelector('.delete-fee-btn');
    if (deleteButton) {
        deleteButton.addEventListener('click', function() {
            deleteFeeType(feeType.id);
        });
    }
    
    return row;
}

// Function to delete a fee type
function deleteFeeType(feeId) {
    if (!confirm('तुम्हाला खात्री आहे की तुम्ही या फी प्रकार हटवू इच्छिता?')) {
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/fee_types/delete/${feeId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert('फी प्रकार यशस्वीरित्या हटवला गेला!');
            loadFeeTypes(); // Reload the list
        } else {
            showAlert('फी प्रकार हटवताना त्रुटी आली: ' + (data.error || 'अज्ञात त्रुटी'), 'danger');
        }
    })
    .catch(error => {
        console.error('Error deleting fee type:', error);
        hideLoader(loader);
        showAlert('फी प्रकार हटवताना त्रुटी आली!', 'danger');
    });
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

// Function to handle file uploads for fees
function uploadFeeFile(type) {
    const fileInput = type === 'regular' ? 
        document.getElementById('regularFeeFile') : 
        document.getElementById('packageFeeFile');
    
    if (!fileInput || !fileInput.files || fileInput.files.length === 0) {
        showAlert('कृपया एक फाईल निवडा!', 'danger');
        return;
    }
    
    const file = fileInput.files[0];
    console.log("Uploading file:", file.name, "Size:", file.size, "Type:", file.type);
    
    // Validate the file type
    if (!file.name.endsWith('.xlsx')) {
        showAlert('फक्त Excel (.xlsx) फाइल्स स्वीकारल्या जातात!', 'danger');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    const loader = showLoader();
    
    // Use the correct endpoint - this was incorrect in original code
    const endpoint = type === 'regular' ? 
        '/upload/regular_fee' : 
        '/upload/package_fee';
    
    console.log("Uploading to endpoint:", endpoint);
    
    fetch(endpoint, {
        method: 'POST',
        body: formData
    })
    .then(response => {
        console.log("Response status:", response.status);
        return response.json();
    })
    .then(data => {
        hideLoader(loader);
        console.log("Upload response data:", data);
        
        if (data.success) {
            showAlert(data.message || 'फाईल यशस्वीरित्या अपलोड केली!', 'success');
            
            // Reset the file input
            fileInput.value = '';
        } else {
            showAlert(data.error || 'फाईल अपलोड करताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error uploading file:', error);
        hideLoader(loader);
        showAlert('फाईल अपलोड करताना त्रुटी आली!', 'danger');
    });
}

// Function to search students for the management tab
function searchStudentsForManagement() {
    const searchInput = document.getElementById('studentSearchInput');
    if (!searchInput) return;
    
    const query = searchInput.value.trim();
    if (!query || query.length < 2) {
        showAlert('कृपया कमीत कमी २ अक्षरे प्रविष्ट करा', 'warning');
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/students/search?query=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(students => {
            const resultsBody = document.getElementById('studentResultsBody');
            if (!resultsBody) {
                hideLoader(loader);
                return;
            }
            
            resultsBody.innerHTML = '';
            
            if (students.length === 0) {
                resultsBody.innerHTML = '<tr><td colspan="5" class="text-center">कोणताही विद्यार्थी सापडला नाही</td></tr>';
                hideLoader(loader);
                return;
            }
            
            students.forEach(student => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${student.admission_number}</td>
                    <td>${student.name}</td>
                    <td>${student.standard}</td>
                    <td>${student.division}</td>
                    <td>
                        <button type="button" class="btn btn-danger btn-sm delete-student-btn" 
                                data-student-id="${student.id}" 
                                data-student-name="${student.name}">
                            <i class="fas fa-trash"></i> हटवा
                        </button>
                    </td>
                `;
                resultsBody.appendChild(row);
            });
            
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error searching students:', error);
            hideLoader(loader);
            showAlert('विद्यार्थी शोधताना त्रुटी आली!', 'danger');
        });
}

// Function to delete a student
function deleteStudent(studentId) {
    if (!studentId) return;
    
    const loader = showLoader();
    
    fetch(`/api/students/delete/${studentId}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert(data.message || 'विद्यार्थी यशस्वीरित्या हटवला गेला!', 'success');
            
            // Clear the search input and results
            const searchInput = document.getElementById('studentSearchInput');
            if (searchInput) searchInput.value = '';
            
            const resultsBody = document.getElementById('studentResultsBody');
            if (resultsBody) resultsBody.innerHTML = '';
        } else {
            showAlert(data.error || 'विद्यार्थी हटवताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error deleting student:', error);
        hideLoader(loader);
        showAlert('विद्यार्थी हटवताना त्रुटी आली!', 'danger');
    });
}

// Function to delete all fee records (keep students)
function deleteAllFeeRecords() {
    if (!confirm('या कृतीमुळे सर्व फी रेकॉर्ड हटविले जातील, पण विद्यार्थी डेटा कायम राहील. तुम्हाला खात्री आहे का?')) {
        return;
    }
    
    const loader = showLoader();
    
    fetch('/api/fee-records/delete-all', {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert(data.message || 'सर्व फी रेकॉर्ड यशस्वीरित्या हटवले गेले!', 'success');
        } else {
            showAlert(data.error || 'फी रेकॉर्ड हटवताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error deleting fee records:', error);
        hideLoader(loader);
        showAlert('फी रेकॉर्ड हटवताना त्रुटी आली!', 'danger');
    });
}

// Function to delete all students
function deleteAllStudents() {
    if (!confirm('या कृतीमुळे सर्व विद्यार्थी आणि त्यांचे फी रेकॉर्ड हटविले जातील. तुम्हाला खात्री आहे का?')) {
        return;
    }
    
    const loader = showLoader();
    
    fetch('/api/students/delete-all', {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert(data.message || 'सर्व विद्यार्थी यशस्वीरित्या हटवले गेले!', 'success');
            
            // Clear the search input and results
            const searchInput = document.getElementById('studentSearchInput');
            if (searchInput) searchInput.value = '';
            
            const resultsBody = document.getElementById('studentResultsBody');
            if (resultsBody) resultsBody.innerHTML = '';
        } else {
            showAlert(data.error || 'विद्यार्थी हटवताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error deleting all students:', error);
        hideLoader(loader);
        showAlert('विद्यार्थी हटवताना त्रुटी आली!', 'danger');
    });
}

// Function to search students for the modification tab
function searchStudentsForModification() {
    const searchInput = document.getElementById('studentModifySearchInput');
    if (!searchInput) return;
    
    const query = searchInput.value.trim();
    if (!query || query.length < 2) {
        showAlert('कृपया कमीत कमी २ अक्षरे प्रविष्ट करा', 'warning');
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/students/search?query=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(students => {
            const resultsBody = document.getElementById('studentModifyResultsBody');
            if (!resultsBody) {
                hideLoader(loader);
                return;
            }
            
            resultsBody.innerHTML = '';
            
            if (students.length === 0) {
                resultsBody.innerHTML = '<tr><td colspan="5" class="text-center">कोणताही विद्यार्थी सापडला नाही</td></tr>';
                hideLoader(loader);
                return;
            }
            
            students.forEach(student => {
                const row = document.createElement('tr');
                row.innerHTML = `
                    <td>${student.admission_number}</td>
                    <td>${student.name}</td>
                    <td>${student.standard}</td>
                    <td>${student.division}</td>
                    <td>
                        <button type="button" class="btn btn-primary btn-sm edit-student-btn" 
                                data-student-id="${student.id}">
                            <i class="fas fa-edit"></i> संपादित करा
                        </button>
                    </td>
                `;
                resultsBody.appendChild(row);
            });
            
            hideLoader(loader);
        })
        .catch(error => {
            console.error('Error searching students:', error);
            hideLoader(loader);
            showAlert('विद्यार्थी शोधताना त्रुटी आली!', 'danger');
        });
}

// Function to load student data for editing
function loadStudentForEditing(studentId) {
    if (!studentId) return;
    
    const loader = showLoader();
    
    fetch(`/api/students/${studentId}`)
        .then(response => response.json())
        .then(student => {
            hideLoader(loader);
            
            if (!student || !student.id) {
                showAlert('विद्यार्थी माहिती मिळवताना त्रुटी आली!', 'danger');
                return;
            }
            
            // Fill the form with student data
            document.getElementById('editStudentId').value = student.id;
            document.getElementById('editStudentName').value = student.name;
            document.getElementById('editRollNumber').value = student.roll_number;
            document.getElementById('editStandard').value = student.standard;
            document.getElementById('editDivision').value = student.division;
            document.getElementById('editAdmissionNumber').value = student.admission_number;
            
            // Show the edit form
            document.getElementById('studentEditForm').classList.remove('d-none');
        })
        .catch(error => {
            console.error('Error loading student data:', error);
            hideLoader(loader);
            showAlert('विद्यार्थी माहिती मिळवताना त्रुटी आली!', 'danger');
        });
}

// Function to update student information
function updateStudent() {
    const studentId = document.getElementById('editStudentId').value;
    const name = document.getElementById('editStudentName').value.trim();
    const rollNumber = document.getElementById('editRollNumber').value.trim();
    const standard = document.getElementById('editStandard').value;
    const division = document.getElementById('editDivision').value;
    const admissionNumber = document.getElementById('editAdmissionNumber').value.trim();
    
    if (!name || !rollNumber || !standard || !division || !admissionNumber) {
        showAlert('कृपया सर्व आवश्यक माहिती भरा!', 'danger');
        return;
    }
    
    const loader = showLoader();
    
    fetch(`/api/students/update/${studentId}`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            name: name,
            roll_number: rollNumber,
            standard: standard,
            division: division,
            admission_number: admissionNumber
        })
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert('विद्यार्थी माहिती यशस्वीरित्या अपडेट केली गेली!', 'success');
            
            // Hide the edit form
            document.getElementById('studentEditForm').classList.add('d-none');
            
            // Clear the search and results
            document.getElementById('studentModifySearchInput').value = '';
            document.getElementById('studentModifyResultsBody').innerHTML = '';
        } else {
            showAlert(data.error || 'विद्यार्थी माहिती अपडेट करताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error updating student:', error);
        hideLoader(loader);
        showAlert('विद्यार्थी माहिती अपडेट करताना त्रुटी आली!', 'danger');
    });
}
