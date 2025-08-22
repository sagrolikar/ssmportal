/**
 * Backup and Restore Functionality
 * बॅकअप आणि रिस्टोर कार्यक्षमता
 */

document.addEventListener('DOMContentLoaded', function() {
    // Initialize backup/restore functionality
    initializeBackupRestore();
});

function initializeBackupRestore() {
    // JSON Backup/Restore
    const downloadBtn = document.getElementById('downloadBackupBtn');
    const restoreForm = document.getElementById('restoreForm');
    const confirmCheckbox = document.getElementById('confirmRestore');
    const restoreBtn = document.getElementById('restoreBtn');

    // Offline Instance Backup/Restore
    const downloadOfflineBtn = document.getElementById('downloadOfflineBackupBtn');
    const restoreOfflineForm = document.getElementById('restoreOfflineForm');
    const confirmOfflineCheckbox = document.getElementById('confirmOfflineRestore');
    const offlineRestoreBtn = document.getElementById('offlineRestoreBtn');

    // JSON Download backup functionality
    if (downloadBtn) {
        downloadBtn.addEventListener('click', downloadBackup);
    }

    // Offline Download backup functionality
    if (downloadOfflineBtn) {
        downloadOfflineBtn.addEventListener('click', downloadOfflineBackup);
    }

    // JSON Restore form functionality
    if (restoreForm) {
        restoreForm.addEventListener('submit', restoreBackup);
    }

    // Offline Restore form functionality
    if (restoreOfflineForm) {
        restoreOfflineForm.addEventListener('submit', restoreOfflineBackup);
    }

    // Enable/disable restore buttons based on checkboxes
    if (confirmCheckbox && restoreBtn) {
        confirmCheckbox.addEventListener('change', function() {
            restoreBtn.disabled = !this.checked;
        });
    }

    if (confirmOfflineCheckbox && offlineRestoreBtn) {
        confirmOfflineCheckbox.addEventListener('change', function() {
            offlineRestoreBtn.disabled = !this.checked;
        });
    }
}

function downloadBackup() {
    const btn = document.getElementById('downloadBackupBtn');
    const statusDiv = document.getElementById('backupStatus');
    
    // Show loading state
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>बॅकअप तयार करत आहे...';
    statusDiv.innerHTML = '<div class="alert alert-info">डेटाबेस बॅकअप तयार करत आहे...</div>';
    
    fetch('/api/backup/download')
        .then(response => {
            if (!response.ok) {
                return response.text().then(text => {
                    throw new Error(`Backup failed: ${text}`);
                });
            }
            
            // Get filename from response headers
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'fee_management_backup.json';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="([^"]+)"/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }
            
            return response.blob().then(blob => ({ blob, filename }));
        })
        .then(({ blob, filename }) => {
            // Create download link
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            // Show success message
            statusDiv.innerHTML = `
                <div class="alert alert-success">
                    <i class="fas fa-check-circle me-2"></i>
                    बॅकअप यशस्वीरित्या डाउनलोड झाला: <strong>${filename}</strong>
                    <br><small>फाईल आपल्या Downloads folder मध्ये save झाली आहे.</small>
                </div>`;
        })
        .catch(error => {
            console.error('Backup download error:', error);
            statusDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    बॅकअप डाउनलोड करताना त्रुटी: ${error.message}
                </div>`;
        })
        .finally(() => {
            // Reset button state
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-download me-2"></i>बॅकअप डाउनलोड करा';
        });
}

function restoreBackup(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const statusDiv = document.getElementById('restoreStatus');
    const restoreBtn = document.getElementById('restoreBtn');
    
    // Show loading state
    restoreBtn.disabled = true;
    restoreBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>रिस्टोर करत आहे...';
    statusDiv.innerHTML = '<div class="alert alert-warning">डेटा रिस्टोर करत आहे... कृपया वाट पहा.</div>';
    
    fetch('/api/backup/restore', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                statusDiv.innerHTML = `
                    <div class="alert alert-success">
                        <i class="fas fa-check-circle me-2"></i>
                        <strong>रिस्टोर यशस्वी!</strong><br>
                        ${data.message}
                        <br><small>विद्यार्थी: ${data.summary.students}, पावत्या: ${data.summary.receipts}</small>
                    </div>`;
                
                // Reset form
                form.reset();
                document.getElementById('confirmRestore').checked = false;
                restoreBtn.disabled = true;
                
                // Refresh page after 3 seconds
                setTimeout(() => {
                    window.location.reload();
                }, 3000);
                
            } else {
                throw new Error(data.error || 'Unknown error');
            }
        })
        .catch(error => {
            console.error('Restore error:', error);
            statusDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    रिस्टोर करताना त्रुटी: ${error.message}
                </div>`;
        })
        .finally(() => {
            // Reset button state
            restoreBtn.disabled = document.getElementById('confirmRestore').checked ? false : true;
            restoreBtn.innerHTML = '<i class="fas fa-upload me-2"></i>डेटा रिस्टोर करा';
        });
}

function downloadOfflineBackup() {
    const btn = document.getElementById('downloadOfflineBackupBtn');
    const statusDiv = document.getElementById('offlineBackupStatus');
    
    // Show loading state
    btn.disabled = true;
    btn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Instance बॅकअप तयार करत आहे...';
    statusDiv.innerHTML = '<div class="alert alert-info">Complete offline instance backup तयार करत आहे...</div>';
    
    fetch('/api/backup/offline-download')
        .then(response => {
            if (!response.ok) {
                return response.text().then(text => {
                    throw new Error(`Instance backup failed: ${text}`);
                });
            }
            
            // Get filename from response headers
            const contentDisposition = response.headers.get('Content-Disposition');
            let filename = 'instance_backup.tar.gz';
            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="([^"]+)"/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }
            
            return response.blob().then(blob => ({ blob, filename }));
        })
        .then(({ blob, filename }) => {
            // Create download link
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            // Show success message
            statusDiv.innerHTML = `
                <div class="alert alert-success">
                    <i class="fas fa-check-circle me-2"></i>
                    Instance बॅकअप यशस्वीरित्या डाउनलोड झाला: <strong>${filename}</strong>
                    <br><small>हा फाईल extract करून instance/ फोल्डर portable application मध्ये वापरा.</small>
                </div>`;
        })
        .catch(error => {
            console.error('Instance backup download error:', error);
            statusDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Instance बॅकअप डाउनलोड करताना त्रुटी: ${error.message}
                </div>`;
        })
        .finally(() => {
            // Reset button state
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-folder-open me-2"></i>Instance बॅकअप डाउनलोड';
        });
}

function restoreOfflineBackup(event) {
    event.preventDefault();
    
    const form = event.target;
    const formData = new FormData(form);
    const statusDiv = document.getElementById('offlineRestoreStatus');
    const restoreBtn = document.getElementById('offlineRestoreBtn');
    
    // Show loading state
    restoreBtn.disabled = true;
    restoreBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Instance रिस्टोर करत आहे...';
    statusDiv.innerHTML = '<div class="alert alert-warning">Instance डेटा रिस्टोर करत आहे... कृपया वाट पहा.</div>';
    
    fetch('/api/backup/offline-restore', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                statusDiv.innerHTML = `
                    <div class="alert alert-success">
                        <i class="fas fa-check-circle me-2"></i>
                        <strong>Instance रिस्टोर यशस्वी!</strong><br>
                        ${data.message}
                        <br><small>विद्यार्थी: ${data.summary.students}, पावत्या: ${data.summary.receipts}</small>
                    </div>`;
                
                // Reset form
                form.reset();
                document.getElementById('confirmOfflineRestore').checked = false;
                restoreBtn.disabled = true;
                
                // Refresh page after 3 seconds
                setTimeout(() => {
                    window.location.reload();
                }, 3000);
                
            } else {
                throw new Error(data.error || 'Unknown error');
            }
        })
        .catch(error => {
            console.error('Instance restore error:', error);
            statusDiv.innerHTML = `
                <div class="alert alert-danger">
                    <i class="fas fa-exclamation-triangle me-2"></i>
                    Instance रिस्टोर करताना त्रुटी: ${error.message}
                </div>`;
        })
        .finally(() => {
            // Reset button state
            restoreBtn.disabled = document.getElementById('confirmOfflineRestore').checked ? false : true;
            restoreBtn.innerHTML = '<i class="fas fa-folder-upload me-2"></i>Instance डेटा रिस्टोर करा';
        });
}

// Utility function to show alert messages
function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    // Insert at top of page
    const container = document.querySelector('.container-fluid');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}