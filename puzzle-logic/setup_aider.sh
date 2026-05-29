#!/bin/bash
# Quick-start script for Aider + Puzzle Logic
# Run this in your project directory

set -e

echo "========================================"
echo "Aider + Puzzle Logic — Quick Setup"
echo "========================================"
echo ""

# 1. Check dependencies
echo "[1/5] Checking dependencies..."

if ! command -v aider &> /dev/null; then
    echo "Installing Aider..."
    pip install aider-install
    aider-install
fi

if ! python -c "import pytest" 2>/dev/null; then
    echo "Installing pytest..."
    pip install pytest
fi

echo "  ✓ Dependencies OK"
echo ""

# 2. Symlink the bridge
echo "[2/5] Linking Puzzle Logic bridge..."

BRIDGE_SOURCE="/mnt/agents/output/puzzle-logic/aider_bridge.py"
if [ ! -f "$BRIDGE_SOURCE" ]; then
    echo "  ✗ Bridge not found at $BRIDGE_SOURCE"
    echo "    Please copy aider_bridge.py to your puzzle-logic directory first."
    exit 1
fi

# Create a local copy or symlink
if [ ! -f "aider_bridge.py" ]; then
    cp "$BRIDGE_SOURCE" ./aider_bridge.py
    echo "  ✓ Copied aider_bridge.py to project root"
else
    echo "  ✓ aider_bridge.py already present"
fi
echo ""

# 3. Create .gitignore
echo "[3/5] Setting up .gitignore..."

if [ ! -f ".gitignore" ]; then
    touch .gitignore
fi

if ! grep -q "\.puzzle_logic" .gitignore 2>/dev/null; then
    cat >> .gitignore << 'EOF'

# Puzzle Logic (auto-generated, per-project)
.puzzle_logic_knowledge.json
.puzzle_logic_failure_log.json
.puzzle_logic_toolbox.md
EOF
    echo "  ✓ Added Puzzle Logic files to .gitignore"
else
    echo "  ✓ .gitignore already configured"
fi
echo ""

# 4. Create sample test
echo "[4/5] Creating sample test scaffold..."

if [ ! -d "tests" ]; then
    mkdir -p tests
fi

if [ ! -f "tests/__init__.py" ]; then
    touch tests/__init__.py
fi

if [ ! -f "tests/test_app.py" ]; then
    cat > tests/test_app.py << 'EOF'
"""
Sample test file for Aider + Puzzle Logic.
Replace this with your actual tests as the agent builds your app.
"""
import pytest


def test_placeholder():
    """This test will fail until the agent writes real code."""
    assert True
EOF
    echo "  ✓ Created tests/test_app.py"
else
    echo "  ✓ tests/test_app.py already exists"
fi
echo ""

# 5. Detect model and print launch command
echo "[5/5] Ready to launch!"
echo ""

MODEL="qwen2.5-coder-14b-instruct"
API_BASE="http://localhost:1234/v1"

echo "========================================"
echo "LAUNCH COMMAND"
echo "========================================"
echo ""
echo "  aider \\"
echo "    --model openai/$MODEL \\"
echo "    --api-key not-needed \\"
echo "    --openai-api-base $API_BASE \\"
echo "    --test-cmd \"python aider_bridge.py --test\" \\"
echo "    --dark-mode"
echo ""
echo "========================================"
echo "IMPORTANT NOTES"
echo "========================================"
echo ""
echo "1. Make sure LM Studio is running with your model loaded."
echo "2. The knowledge graph (.puzzle_logic_knowledge.json) is per-project."
echo "3. Puzzle Logic learns as the agent fails and retries."
echo "4. Start with simple tasks and build up domain knowledge."
echo ""
echo "First task example:"
echo '  > Write a function that reads a CSV file and returns a list of dicts'
echo ""
echo "Happy building!"
