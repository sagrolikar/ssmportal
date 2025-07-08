#!/usr/bin/env python3
"""
Simple test version of School Report System to verify it works
"""

from flask import Flask, render_template_string

app = Flask(__name__)
app.secret_key = "test_key"

# Simple HTML template for testing
LOGIN_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>School Report System - Test</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body class="bg-light">
    <div class="container mt-5">
        <div class="row justify-content-center">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-body">
                        <h2 class="text-center">✅ School Report System Working!</h2>
                        <p class="text-center text-success">स्कूल रिपोर्ट सिस्टम सफलतापूर्वक चालू आहे</p>
                        <div class="text-center">
                            <h5>Test Credentials:</h5>
                            <ul class="list-unstyled">
                                <li><strong>Admin:</strong> admin / admin123</li>
                                <li><strong>Principal:</strong> principal / principal123</li>
                                <li><strong>Teacher1:</strong> teacher1 / teacher123</li>
                                <li><strong>Teacher2:</strong> teacher2 / teacher123</li>
                            </ul>
                        </div>
                        <div class="text-center mt-3">
                            <button class="btn btn-primary">Login System Ready</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(LOGIN_TEMPLATE)

@app.route('/test')
def test():
    return {"status": "working", "message": "School Report System is running successfully!"}

if __name__ == '__main__':
    print("🚀 Starting Simple School Report Test on port 5004...")
    app.run(host='0.0.0.0', port=5004, debug=True)