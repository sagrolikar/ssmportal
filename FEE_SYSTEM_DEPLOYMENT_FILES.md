# Fee Management System - Deployment Files

## Create New Replit App: "Fee-Management-System"

### Files to Upload:

1. **main.py** (Create this file):
```python
from standalone_fee_app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
```

2. **standalone_fee_app.py** (Copy from this project)
3. **templates/fee_login.html** (Copy from this project)
4. **templates/fee_dashboard.html** (Copy from this project)
5. **templates/fee_students.html** (Copy from this project)
6. **templates/fee_collection.html** (Copy from this project)
7. **templates/fee_reports.html** (Copy from this project)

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
- **table1**: table123 (Fee collection)
- **table2**: table123 (Fee collection) 
- **table3**: table123 (Fee collection)

### After Deployment:
1. Test login with above credentials
2. Copy the Replit URL (example: https://fee-management-system.username.replit.dev)
3. Update organizational website links