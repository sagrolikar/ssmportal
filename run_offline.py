#!/usr/bin/env python3
# Offline Fee Management System Runner
# पूर्णपणे ऑफलाइन सिस्टम चालवण्यासाठी

import os
import sys
from app import app

if __name__ == '__main__':
    print("Starting offline fee management system...")
    print("ऑफलाइन फी व्यवस्थापन सिस्टम सुरू करत आहे...")
    print("System will run on: http://192.168.31.191:5000")
    print("सिस्टम चालेल: http://192.168.31.191:5000")
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )
