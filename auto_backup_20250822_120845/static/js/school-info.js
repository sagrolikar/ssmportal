/**
 * School Information Management Script
 * शाळा माहिती व्यवस्थापन स्क्रिप्ट
 */

document.addEventListener('DOMContentLoaded', function() {
    const schoolInfoForm = document.getElementById('schoolInfoForm');
    
    if (schoolInfoForm) {
        schoolInfoForm.addEventListener('submit', handleSchoolInfoSubmit);
    }
});

function handleSchoolInfoSubmit(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    
    // Show loading state
    const submitButton = form.querySelector('button[type="submit"]');
    const originalText = submitButton.innerHTML;
    submitButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> सेव्ह करत आहे...';
    submitButton.disabled = true;
    
    // Submit form data
    fetch('/api/school/update', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert(data.message, 'success');
            
            // If logo was uploaded, reload the page to show new logo
            if (formData.get('schoolLogo') && formData.get('schoolLogo').size > 0) {
                setTimeout(() => {
                    window.location.reload();
                }, 1500);
            }
        } else {
            showAlert(data.error || 'माहिती अपडेट करताना त्रुटी झाली', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('माहिती अपडेट करताना त्रुटी झाली', 'danger');
    })
    .finally(() => {
        // Restore button state
        submitButton.innerHTML = originalText;
        submitButton.disabled = false;
    });
}

function showAlert(message, type = 'success') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    // Find the form container and insert alert before it
    const formContainer = document.querySelector('#school-info .card-body');
    if (formContainer) {
        formContainer.insertBefore(alertDiv, formContainer.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}