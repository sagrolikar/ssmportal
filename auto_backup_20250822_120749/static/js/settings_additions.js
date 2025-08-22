// School info update functionality
document.addEventListener('DOMContentLoaded', function() {
    // Handle school info form submission
    const schoolInfoForm = document.getElementById('schoolInfoForm');
    if (schoolInfoForm) {
        schoolInfoForm.addEventListener('submit', function(e) {
            e.preventDefault();
            updateSchoolInfo();
        });
    }
    
    // Add event listeners for Excel report download
    setupReportDownloads();
});

// Function to update school information
function updateSchoolInfo() {
    const schoolInfoForm = document.getElementById('schoolInfoForm');
    if (!schoolInfoForm) return;
    
    const formData = new FormData(schoolInfoForm);
    const loader = showLoader();
    
    fetch('/api/school/update', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        hideLoader(loader);
        
        if (data.success) {
            showAlert(data.message || 'शाळेची माहिती यशस्वीरित्या अपडेट केली आहे.');
            
            // Reload the page to show updated info
            setTimeout(() => {
                window.location.reload();
            }, 1500);
        } else {
            showAlert(data.error || 'शाळेची माहिती अपडेट करताना त्रुटी आली!', 'danger');
        }
    })
    .catch(error => {
        console.error('Error updating school info:', error);
        hideLoader(loader);
        showAlert('शाळेची माहिती अपडेट करताना त्रुटी आली!', 'danger');
    });
}

// Function to set up report download buttons
function setupReportDownloads() {
    // Excel download for collections report
    document.querySelectorAll('.download-excel-report').forEach(button => {
        button.addEventListener('click', function() {
            const reportType = this.dataset.reportType || 'collections';
            const startDate = document.getElementById('startDate')?.value;
            const endDate = document.getElementById('endDate')?.value;
            const standard = document.getElementById('standardFilter')?.value;
            const division = document.getElementById('divisionFilter')?.value;
            
            // Build download URL
            let url = `/api/reports/export?type=${reportType}`;
            if (startDate) url += `&start_date=${startDate}`;
            if (endDate) url += `&end_date=${endDate}`;
            if (standard) url += `&standard=${encodeURIComponent(standard)}`;
            if (division) url += `&division=${encodeURIComponent(division)}`;
            
            // Trigger download
            window.location.href = url;
        });
    });
}