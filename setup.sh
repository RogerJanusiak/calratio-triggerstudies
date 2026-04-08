#!/bin/bash
# Sets up a Python virtual environment and installs all dependencies for calratioemulation.
# Usage: bash setup.sh
set -e

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$REPO_DIR/.venv"
REQUIREMENTS="$REPO_DIR/requirements.txt"

echo "=== calratioemulation Python environment setup ==="
echo ""

# Check for Python 3.12
if command -v python3.12 &>/dev/null; then
    PYTHON=python3.12
elif command -v python3 &>/dev/null; then
    PYTHON=python3
    PY_VERSION=$($PYTHON --version 2>&1 | awk '{print $2}')
    echo "Warning: python3.12 not found, using $PYTHON ($PY_VERSION)"
else
    echo "ERROR: No Python 3 interpreter found." >&2
    exit 1
fi

# Create virtual environment
if [[ -d "$VENV_DIR" ]]; then
    echo "Virtual environment already exists at $VENV_DIR"
    echo "To recreate it, remove the directory first: rm -rf $VENV_DIR"
else
    echo "Creating virtual environment at $VENV_DIR ..."
    $PYTHON -m venv "$VENV_DIR"
    echo "Done."
fi

echo ""

# Activate and upgrade pip
source "$VENV_DIR/bin/activate"
echo "Upgrading pip ..."
pip install --upgrade pip --quiet

# Install pinned requirements
echo "Installing packages from requirements.txt ..."
pip install -r "$REQUIREMENTS"

echo ""
echo "=== Setup complete ==="
echo "Activate the environment with:"
echo "  source .venv/bin/activate"
