// dashboard.js - Charts and statistics for the dashboard

document.addEventListener('DOMContentLoaded', function() {
    // Fetch dashboard data
    fetchDashboardData();
    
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