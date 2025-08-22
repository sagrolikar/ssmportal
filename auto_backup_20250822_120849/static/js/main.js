// Main JavaScript file for the Fee Management System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tabs
    var tabElements = document.querySelectorAll('a[data-bs-toggle="tab"]');
    tabElements.forEach(function(tabElement) {
        tabElement.addEventListener('shown.bs.tab', function(event) {
            const activeTab = event.target.getAttribute('href').substring(1);
            localStorage.setItem('activeTab', activeTab);
        });
    });

    // Restore active tab
    var activeTab = localStorage.getItem('activeTab');
    if (activeTab) {
        const tab = document.querySelector(`a[href="#${activeTab}"]`);
        if (tab) {
            new bootstrap.Tab(tab).show();
        }
    }

    // Add new student form
    const addStudentForm = document.getElementById('addStudentForm');
    if (addStudentForm) {
        addStudentForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const formData = new FormData(addStudentForm);
            const studentData = {
                name: formData.get('studentName'),
                roll_number: formData.get('rollNumber'),
                standard: formData.get('standard'),
                division: formData.get('division'),
                admission_number: formData.get('admissionNumber')
            };
            
            fetch('/api/students/add', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(studentData)
            })
            .then(response => response.json())
            .then(data => {
                if (data.id) {
                    // Reset form
                    addStudentForm.reset();
                    
                    // Show success message
                    const successAlert = document.createElement('div');
                    successAlert.className = 'alert alert-success alert-dismissible fade show';
                    successAlert.innerHTML = `
                        विद्यार्थी यशस्वीरित्या जोडला गेला!
                        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                    `;
                    
                    const alertContainer = document.getElementById('alertContainer');
                    alertContainer.innerHTML = '';
                    alertContainer.appendChild(successAlert);
                    
                    // Reload students list if it exists
                    if (typeof loadStudents === 'function') {
                        loadStudents();
                    }
                }
            })
            .catch(error => {
                console.error('Error adding student:', error);
                
                // Show error message
                const errorAlert = document.createElement('div');
                errorAlert.className = 'alert alert-danger alert-dismissible fade show';
                errorAlert.innerHTML = `
                    विद्यार्थी जोडताना त्रुटी आली!
                    <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
                `;
                
                const alertContainer = document.getElementById('alertContainer');
                alertContainer.innerHTML = '';
                alertContainer.appendChild(errorAlert);
            });
        });
    }
});

// Helper function to format currency in Rupees
function formatCurrency(amount) {
    return new Intl.NumberFormat('hi-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2
    }).format(amount);
}

// Helper function to show loader
function showLoader() {
    const loaderDiv = document.createElement('div');
    loaderDiv.className = 'loader';
    
    const container = document.querySelector('.container');
    container.appendChild(loaderDiv);
    
    return loaderDiv;
}

// Helper function to hide loader
function hideLoader(loader) {
    if (loader && loader.parentNode) {
        loader.parentNode.removeChild(loader);
    }
}

// Function to show an alert
function showAlert(message, type = 'success') {
    const alertContainer = document.getElementById('alertContainer');
    if (!alertContainer) return;
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    alertContainer.innerHTML = '';
    alertContainer.appendChild(alert);
    
    // Auto dismiss after 5 seconds
    setTimeout(() => {
        if (alert.parentNode) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }
    }, 5000);
}
