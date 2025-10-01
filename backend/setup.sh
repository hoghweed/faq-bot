#!/bin/bash
set -e

echo "🔧 Setting up Backend..."

# Install Python version from .python-version
PYTHON_VERSION=$(cat .python-version)
echo "📦 Ensuring Python $PYTHON_VERSION is installed..."

if ! pyenv versions | grep -q "$PYTHON_VERSION"; then
    echo "Installing Python $PYTHON_VERSION..."
    pyenv install $PYTHON_VERSION
fi

python --version

pyenv local $PYTHON_VERSION
echo "✓ Using Python $PYTHON_VERSION"

python --version

# pip install --user poetry

# Install Poetry if needed
if ! command -v poetry &> /dev/null; then
    echo "📦 Installing Poetry..."
    curl -sSL https://install.python-poetry.org | python3 -
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "✓ Poetry found"

# Install dependencies
echo "📦 Installing dependencies..."
poetry config virtualenvs.in-project true
poetry env use $PYTHON_VERSION
poetry install --no-root

# Setup .env
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "✓ Created .env file"
    echo ""
    echo "⚠️  IMPORTANT: Add your OpenAI API key to backend/.env"
else
    echo "✓ .env file exists"
fi

echo ""
echo "✅ Backend setup complete!"
echo "   Start with: poetry run poe dev"