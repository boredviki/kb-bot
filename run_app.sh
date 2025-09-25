#!/bin/zsh
# Setup and run KB_Bot Flask app

# Install dependencies using Poetry
echo "Installing dependencies..."
poetry install

# Run the Flask app
echo "Starting Flask app..."
export FLASK_APP=chat.py
flask run
