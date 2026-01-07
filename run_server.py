#!/usr/bin/env python
import os
import sys
import subprocess

if __name__ == '__main__':
    # Activate virtual environment and run the server
    venv_python = os.path.join(os.path.dirname(__file__), 'venv', 'Scripts', 'python')
    
    print("Starting Company Chat Messenger...")
    print("=====================================")
    print("Login Credentials:")
    print("Admin: 7007074912 / (your admin password)")
    print("John Doe: 9876543210 / password123")
    print("Jane Smith: 9876543211 / password123")
    print("Bob Wilson: 9876543212 / password123")
    print("Alice Brown: 9876543213 / password123")
    print("Charlie Davis: 9876543214 / password123")
    print("=====================================")
    print("Server will be available at: http://localhost:8000")
    print("Press Ctrl+C to stop the server")
    print()
    
    # Run migrations first
    print("Running migrations...")
    env = os.environ.copy()
    env['DJANGO_SETTINGS_MODULE'] = 'chatmessenger.settings'
    subprocess.run([venv_python, 'manage.py', 'migrate'], env=env)
    
    # Start the server with Daphne for WebSocket support
    print("Starting Daphne server...")
    subprocess.run([venv_python, '-m', 'daphne', 'chatmessenger.asgi:application', '--bind', '0.0.0.0', '--port', '8000'], env=env)
