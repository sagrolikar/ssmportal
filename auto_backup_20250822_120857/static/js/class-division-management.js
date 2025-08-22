// Class and Division Management Functions

function loadClassesAndDivisions() {
    loadClasses();
    loadDivisions();
}

function loadClasses() {
    fetch('/get_classes')
    .then(response => response.json())
    .then(data => {
        const classList = document.getElementById('classList');
        if (data.classes && data.classes.length > 0) {
            classList.innerHTML = data.classes.map(className => 
                '<div class="d-flex justify-content-between align-items-center mb-2 p-2 border rounded">' +
                '<span class="fw-bold">' + className + '</span>' +
                '<button class="btn btn-sm btn-danger" onclick="removeClass(\'' + className + '\')">' +
                '<i class="fas fa-trash"></i>' +
                '</button>' +
                '</div>'
            ).join('');
        } else {
            classList.innerHTML = '<div class="text-center text-muted p-3"><i class="fas fa-graduation-cap fa-2x mb-2"></i><p>कोणतेही वर्ग उपलब्ध नाहीत</p></div>';
        }
    })
    .catch(error => {
        console.error('Error loading classes:', error);
        document.getElementById('classList').innerHTML = '<div class="text-center text-danger p-3"><i class="fas fa-exclamation-triangle fa-2x mb-2"></i><p>वर्ग लोड करताना त्रुटी झाली</p></div>';
    });
}

function loadDivisions() {
    fetch('/get_divisions')
    .then(response => response.json())
    .then(data => {
        const divisionList = document.getElementById('divisionList');
        if (data.divisions && data.divisions.length > 0) {
            divisionList.innerHTML = data.divisions.map(divisionName => 
                '<div class="d-flex justify-content-between align-items-center mb-2 p-2 border rounded">' +
                '<span class="fw-bold">' + divisionName + '</span>' +
                '<button class="btn btn-sm btn-danger" onclick="removeDivision(\'' + divisionName + '\')">' +
                '<i class="fas fa-trash"></i>' +
                '</button>' +
                '</div>'
            ).join('');
        } else {
            divisionList.innerHTML = '<div class="text-center text-muted p-3"><i class="fas fa-list fa-2x mb-2"></i><p>कोणत्याही तुकड्या उपलब्ध नाहीत</p></div>';
        }
    })
    .catch(error => {
        console.error('Error loading divisions:', error);
        document.getElementById('divisionList').innerHTML = '<div class="text-center text-danger p-3"><i class="fas fa-exclamation-triangle fa-2x mb-2"></i><p>तुकड्या लोड करताना त्रुटी झाली</p></div>';
    });
}

function addClass() {
    const classInput = document.getElementById('newClass');
    const className = classInput.value.trim();
    
    if (!className) {
        showAlert('कृपया वर्गाचे नाव टाका', 'error');
        return;
    }
    
    fetch('/add_class', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ class_name: className })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('वर्ग यशस्वीरित्या जोडला!', 'success');
            classInput.value = '';
            loadClasses();
        } else {
            showAlert('त्रुटी: ' + data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error adding class:', error);
        showAlert('वर्ग जोडताना त्रुटी झाली', 'error');
    });
}

function removeClass(className) {
    if (!confirm(className + ' हा वर्ग काढायचा का?')) {
        return;
    }
    
    fetch('/remove_class', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ class_name: className })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('वर्ग यशस्वीरित्या काढला!', 'success');
            loadClasses();
        } else {
            showAlert('त्रुटी: ' + data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error removing class:', error);
        showAlert('वर्ग काढताना त्रुटी झाली', 'error');
    });
}

function addDivision() {
    const divisionInput = document.getElementById('newDivision');
    const divisionName = divisionInput.value.trim();
    
    if (!divisionName) {
        showAlert('कृपया तुकडीचे नाव टाका', 'error');
        return;
    }
    
    fetch('/add_division', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ division_name: divisionName })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('तुकडी यशस्वीरित्या जोडली!', 'success');
            divisionInput.value = '';
            loadDivisions();
        } else {
            showAlert('त्रुटी: ' + data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error adding division:', error);
        showAlert('तुकडी जोडताना त्रुटी झाली', 'error');
    });
}

function removeDivision(divisionName) {
    if (!confirm(divisionName + ' ही तुकडी काढायची का?')) {
        return;
    }
    
    fetch('/remove_division', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ division_name: divisionName })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert('तुकडी यशस्वीरित्या काढली!', 'success');
            loadDivisions();
        } else {
            showAlert('त्रुटी: ' + data.message, 'error');
        }
    })
    .catch(error => {
        console.error('Error removing division:', error);
        showAlert('तुकडी काढताना त्रुटी झाली', 'error');
    });
}

// Load classes and divisions when the tab is shown
document.addEventListener('DOMContentLoaded', function() {
    const classDivisionTab = document.getElementById('class-division-tab');
    if (classDivisionTab) {
        classDivisionTab.addEventListener('shown.bs.tab', function() {
            loadClassesAndDivisions();
        });
    }
});

// Enable Enter key for adding class and division
document.addEventListener('DOMContentLoaded', function() {
    const newClassInput = document.getElementById('newClass');
    const newDivisionInput = document.getElementById('newDivision');
    
    if (newClassInput) {
        newClassInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                addClass();
            }
        });
    }
    
    if (newDivisionInput) {
        newDivisionInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                addDivision();
            }
        });
    }
});