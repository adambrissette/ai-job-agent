#!/bin/bash
# Double-click this file to open your job dashboard.
cd "$(dirname "$0")"
echo "Installing or updating what the dashboard needs (first time takes a minute)..."
python3 -m pip install -q -r requirements.txt
python3 -m agent.dashboard
