#!/bin/bash

# Alex Agent - Setup Script
# This script helps you set up Alex Agent quickly

echo "🤖 Alex Agent Setup"
echo "==================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "❌ Python 3 is required but not found. Please install Python 3.8 or higher."
    exit 1
fi

echo "✓ Python 3 found"
echo ""

# Create virtual environment (optional but recommended)
echo "Do you want to create a virtual environment? (recommended) [y/N]"
read -r create_venv

if [[ "$create_venv" =~ ^[Yy]$ ]]; then
    echo "Creating virtual environment..."
    python3 -m venv venv

    echo "Activating virtual environment..."
    source venv/bin/activate

    echo "✓ Virtual environment created and activated"
else
    echo "Skipping virtual environment creation"
fi

echo ""

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies"
    exit 1
fi

echo "✓ Dependencies installed"
echo ""

# Create directories
echo "Creating necessary directories..."
mkdir -p data/plans data/generated_content data/preview_content logs

echo "✓ Directories created"
echo ""

# Copy .env template
if [ ! -f "alex_agent/config/.env" ]; then
    echo "Creating .env file from template..."
    cp alex_agent/config/.env.template alex_agent/config/.env
    echo "✓ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit alex_agent/config/.env and add your API keys!"
    echo ""
else
    echo "✓ .env file already exists"
    echo ""
fi

# Make alex_agent.py executable
chmod +x alex_agent.py

echo "✓ Made alex_agent.py executable"
echo ""

# Initial setup complete
echo "======================================"
echo "✅ Setup complete!"
echo "======================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Edit alex_agent/config/.env and add your API keys:"
echo "   nano alex_agent/config/.env"
echo ""
echo "2. Feed information about yourself:"
echo "   python alex_agent.py feed \"Your bio and expertise here\""
echo ""
echo "3. Test content generation:"
echo "   python alex_agent.py generate"
echo ""
echo "4. Run a test workflow:"
echo "   python alex_agent.py test"
echo ""
echo "5. Start the automated scheduler:"
echo "   python alex_agent.py run"
echo ""
echo "For help:"
echo "   python alex_agent.py --help"
echo ""
echo "Check system status:"
echo "   python alex_agent.py status"
echo ""
echo "Happy content creating! 🚀"
