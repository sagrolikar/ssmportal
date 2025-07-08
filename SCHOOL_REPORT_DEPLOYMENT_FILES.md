# School Report System - Deployment Files

## Create New Replit App: "School-Report-System"

### Files to Upload:

1. **main.py** (Create this file):
```python
from standalone_school_report_app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

2. **standalone_school_report_app.py** (Copy from this project)
3. **templates/report_login.html** (Copy from this project)
4. **templates/report_dashboard.html** (Copy from this project)
5. **templates/report_students.html** (Copy from this project)
6. **templates/report_subjects.html** (Copy from this project)
7. **templates/report_analytics.html** (Copy from this project)

### Dependencies (pyproject.toml):
```toml
[tool.poetry.dependencies]
python = "^3.11"
flask = "^3.0.0"
flask-sqlalchemy = "^3.1.1"
flask-login = "^0.6.3"
werkzeug = "^3.0.0"
```

### Test Credentials:
- **admin**: admin123 (Full access)
- **principal**: principal123 (Reports & Analytics)
- **teacher1**: teacher123 (मराठी Subject)
- **teacher2**: teacher123 (गणित Subject)

### After Deployment:
1. Test login with above credentials
2. Copy the Replit URL (example: https://school-report-system.username.replit.dev)
3. Update organizational website links