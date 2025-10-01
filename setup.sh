#!/bin/bash
set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║        🚀 FAQ Assistant - Complete Setup                  ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check pyenv
if ! command -v pyenv &> /dev/null; then
    echo "❌ pyenv is required but not installed"
    echo ""
    echo "Install it with:"
    echo "  macOS:  brew install pyenv"
    echo "  Linux:  curl https://pyenv.run | bash"
    echo ""
    echo "Then restart your terminal and run this script again."
    exit 1
fi

echo "✓ pyenv found"
echo ""

# Setup backend
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Setting up Backend..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cd backend
./setup.sh
cd ..

echo ""

# Setup frontend
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Setting up Frontend..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cd frontend
./setup.sh
cd ..

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║                  ✅ Setup Complete!                        ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "📝 Next Steps:"
echo ""
echo "1. Add your OpenAI API key to backend/.env"
echo ""
echo "2. Start the services:"
echo "   Terminal 1: cd backend && poetry run poe dev"
echo "   Terminal 2: cd frontend && poetry run poe dev"
echo ""
echo "3. Open http://localhost:8501"
echo ""