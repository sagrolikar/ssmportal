// dashboard.js - Charts and statistics for the dashboard

// Helper function to format currency in Rupees
function formatCurrency(amount) {
    return new Intl.NumberFormat('hi-IN', {
        minimumFractionDigits: 0,
        maximumFractionDigits: 2
    }).format(amount);
}

document.addEventListener('DOMContentLoaded', function() {
    // Fetch dashboard data
    fetchDashboardData();
    
    // Load class-wise statistics
    loadClassWiseStats();
    
    // Initialize charts
    initializeCharts();
});

// Function to fetch dashboard data
function fetchDashboardData() {
    fetch('/api/dashboard/stats')
        .then(response => response.json())
        .then(data => {
            // Update dashboard stats
            updateDashboardStats(data);
            // Update charts with the data
            updateCharts(data);
            // Update table-wise collections
            if (data.table_collections) {
                updateTableWiseCollections(data.table_collections);
            }
        })
        .catch(error => {
            console.error('Error fetching dashboard data:', error);
        });
}

// Function to update dashboard statistics
function updateDashboardStats(data) {
    if (!data) return;
    
    // Update total collected
    const totalCollectedElement = document.querySelector('.stat-card:nth-child(1) .stat-value');
    if (totalCollectedElement && data.total_collected !== undefined) {
        totalCollectedElement.textContent = `${formatCurrency(data.total_collected)} ₹`;
    }
    
    // Update total payments
    const totalPaymentsElement = document.querySelector('.stat-card:nth-child(2) .stat-value');
    if (totalPaymentsElement && data.total_payments !== undefined) {
        totalPaymentsElement.textContent = data.total_payments;
    }
    
    // Update total students
    const totalStudentsElement = document.querySelector('.stat-card:nth-child(3) .stat-value');
    if (totalStudentsElement && data.total_students !== undefined) {
        totalStudentsElement.textContent = data.total_students;
    }
    
    // Update table-wise collections for today
    if (data.table_collections) {
        updateTableWiseCollections(data.table_collections);
    }
    
    // Update target percentage
    const targetPercentElement = document.querySelector('.stat-card:nth-child(4) .stat-value');
    if (targetPercentElement && data.target_percent !== undefined) {
        targetPercentElement.textContent = `${data.target_percent}%`;
    }
}

// Function to initialize charts
function initializeCharts() {
    // Collection progress chart
    const collectionCtx = document.getElementById('collectionChart');
    if (collectionCtx) {
        window.collectionChart = new Chart(collectionCtx, {
            type: 'line',
            data: {
                labels: ['जानेवारी', 'फेब्रुवारी', 'मार्च', 'एप्रिल', 'मे', 'जून', 'जुलै', 'ऑगस्ट', 'सप्टेंबर', 'ऑक्टोबर', 'नोव्हेंबर', 'डिसेंबर'],
                datasets: [{
                    label: 'फी जमा (रुपये)',
                    backgroundColor: 'rgba(13, 110, 253, 0.2)',
                    borderColor: 'rgba(13, 110, 253, 1)',
                    data: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'top',
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
    
    // Fee type distribution chart
    const feeTypeCtx = document.getElementById('feeTypeChart');
    if (feeTypeCtx) {
        window.feeTypeChart = new Chart(feeTypeCtx, {
            type: 'doughnut',
            data: {
                labels: ['नियमित फी', 'पॅकेज फी', 'इतर'],
                datasets: [{
                    label: 'फी वितरण',
                    backgroundColor: [
                        'rgba(13, 110, 253, 0.7)',
                        'rgba(25, 135, 84, 0.7)',
                        'rgba(255, 193, 7, 0.7)'
                    ],
                    borderColor: [
                        'rgba(13, 110, 253, 1)',
                        'rgba(25, 135, 84, 1)',
                        'rgba(255, 193, 7, 1)'
                    ],
                    data: [0, 0, 0],
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'right',
                    }
                }
            }
        });
    }
}

// Function to update charts with real data
function updateCharts(data) {
    if (!data) return;
    
    // Update collection chart
    if (window.collectionChart && data.monthly_collections) {
        window.collectionChart.data.datasets[0].data = data.monthly_collections;
        window.collectionChart.update();
    }
    
    // Update fee type chart
    if (window.feeTypeChart && data.fee_type_distribution) {
        window.feeTypeChart.data.labels = data.fee_type_distribution.labels;
        window.feeTypeChart.data.datasets[0].data = data.fee_type_distribution.data;
        window.feeTypeChart.update();
    }
}

// Function to load class-wise fee statistics
function loadClassWiseStats() {
    console.log('Loading class-wise statistics...');
    fetch('/api/class-wise-stats')
        .then(response => {
            console.log('API response status:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('Class-wise stats data:', data);
            const statsContainer = document.getElementById('classWiseStats');
            if (data.success && data.stats && data.stats.length > 0) {
                let statsHtml = '<div class="table-responsive">';
                statsHtml += '<table class="table table-sm table-striped">';
                statsHtml += '<thead class="table-primary">';
                statsHtml += '<tr><th>वर्ग</th><th>एकूण</th><th>भरलेले</th><th>टक्केवारी</th></tr>';
                statsHtml += '</thead><tbody>';
                
                data.stats.forEach(stat => {
                    const percentage = stat.total_students > 0 ? 
                        ((stat.paid_students / stat.total_students) * 100).toFixed(1) : 0;
                    
                    let progressBarClass = 'bg-danger';
                    if (percentage >= 75) progressBarClass = 'bg-success';
                    else if (percentage >= 50) progressBarClass = 'bg-warning';
                    
                    statsHtml += `<tr>
                        <td><strong>${stat.standard}</strong></td>
                        <td>${stat.total_students}</td>
                        <td>${stat.paid_students}</td>
                        <td>
                            <div class="progress" style="height: 20px;">
                                <div class="progress-bar ${progressBarClass}" 
                                     style="width: ${percentage}%"
                                     aria-valuenow="${percentage}" aria-valuemin="0" aria-valuemax="100">
                                    ${percentage}%
                                </div>
                            </div>
                        </td>
                    </tr>`;
                });
                
                statsHtml += '</tbody></table></div>';
                
                // Add summary
                const totalStudents = data.stats.reduce((sum, stat) => sum + stat.total_students, 0);
                const totalPaid = data.stats.reduce((sum, stat) => sum + stat.paid_students, 0);
                const overallPercentage = totalStudents > 0 ? ((totalPaid / totalStudents) * 100).toFixed(1) : 0;
                
                statsHtml += `<div class="mt-3 p-2 bg-light rounded">
                    <small class="text-muted">
                        <strong>एकूण:</strong> ${totalStudents} विद्यार्थी | 
                        <strong>भरलेले:</strong> ${totalPaid} | 
                        <strong>एकूण टक्केवारी:</strong> ${overallPercentage}%
                    </small>
                </div>`;
                
                statsContainer.innerHTML = statsHtml;
            } else {
                statsContainer.innerHTML = `
                    <div class="text-center text-muted">
                        <i class="fas fa-info-circle fa-2x mb-2"></i>
                        <p>अद्याप कोणतीही आकडेवारी उपलब्ध नाही</p>
                        <small>विद्यार्थी जोडा आणि फी भरा</small>
                    </div>
                `;
            }
        })
        .catch(error => {
            console.error('Error loading class-wise stats:', error);
            document.getElementById('classWiseStats').innerHTML = `
                <div class="text-center text-danger">
                    <i class="fas fa-exclamation-triangle fa-2x mb-2"></i>
                    <p>आकडेवारी लोड करण्यात त्रुटी</p>
                    <small>कृपया पुन्हा प्रयत्न करा</small>
                </div>
            `;
        });
}

// Function to update table-wise collections for today
function updateTableWiseCollections(tableCollections) {
    console.log('Updating table-wise collections:', tableCollections);
    
    const tableDataElement = document.getElementById('tableWiseData');
    const totalCollectionElement = document.getElementById('totalCollection');
    
    if (!tableDataElement || !totalCollectionElement) {
        console.log('Table elements not found');
        return;
    }
    
    const tables = ['Table1', 'Table2', 'Table3', 'Admin'];
    let totalCash = 0;
    let totalOnline = 0;
    let tableRowsHtml = '';
    
    tables.forEach(table => {
        const data = tableCollections[table] || { cash_amount: 0, online_amount: 0, total_receipts: 0 };
        totalCash += data.cash_amount;
        totalOnline += data.online_amount;
        
        tableRowsHtml += `
            <tr>
                <td><strong>${table}</strong></td>
                <td class="text-end">₹${formatCurrency(data.cash_amount)}</td>
                <td class="text-end">₹${formatCurrency(data.online_amount)}</td>
            </tr>
        `;
    });
    
    // Add total row
    tableRowsHtml += `
        <tr class="table-warning fw-bold">
            <td><strong>एकूण</strong></td>
            <td class="text-end"><strong>₹${formatCurrency(totalCash)}</strong></td>
            <td class="text-end"><strong>₹${formatCurrency(totalOnline)}</strong></td>
        </tr>
    `;
    
    // Update table body
    tableDataElement.innerHTML = tableRowsHtml;
    
    // Update total collection
    const grandTotal = totalCash + totalOnline;
    totalCollectionElement.innerHTML = `<strong>आजचे एकूण संकलन: ₹${formatCurrency(grandTotal)}</strong>`;
}

// Initialize table-wise collections on page load
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing table-wise collections...');
    
    // Load table-wise collections data immediately
    fetch('/api/dashboard/stats')
        .then(response => response.json())
        .then(data => {
            console.log('Dashboard data loaded:', data);
            if (data.table_collections) {
                updateTableWiseCollections(data.table_collections);
            }
        })
        .catch(error => {
            console.error('Error loading dashboard data:', error);
        });
});