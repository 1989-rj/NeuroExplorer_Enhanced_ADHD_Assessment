#!/usr/bin/env python3
"""
NeuroExplorer Enhanced ADHD Assessment Platform
Professional-grade cognitive assessment tool for children aged 8-12

Run this file to start the application
"""

import os
import sys
import webbrowser
from threading import Timer

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def open_browser():
    """Open browser after a delay to allow server startup"""
    webbrowser.open('http://localhost:5000')

try:
    from app import app

    if __name__ == '__main__':
        print("=" * 80)
        print("🧠 NeuroExplorer Enhanced ADHD Assessment Platform v2.0")
        print("=" * 80)
        print("🔬 Professional cognitive assessment tool for children aged 8-12")
        print("📊 Features: Advanced testing, timers, professional reports")
        print("🌐 Starting application server...")
        print(f"🚀 Access URL: http://localhost:5000")
        print("⏹️  Press Ctrl+C to stop the server")
        print("=" * 80)

        # Open browser automatically after 2 seconds
        Timer(2.0, open_browser).start()

        # Run the Flask application
        app.run(
            debug=False,  # Set to False for production
            host='0.0.0.0',
            port=5000,
            threaded=True
        )

except ImportError as e:
    print(f"❌ Error importing application: {e}")
    print("📦 Please install required packages:")
    print("   pip install -r requirements.txt")
    print("
📋 Required packages:")
    print("   - Flask")
    print("   - matplotlib")
    print("   - reportlab")
    print("   - werkzeug")
    sys.exit(1)

except Exception as e:
    print(f"❌ Error starting application: {e}")
    print("📞 Please check the error message above and try again")
    sys.exit(1)
