#!/usr/bin/env bash
set -e

# Ensure we're in project root
cd "$(dirname "$0")"

# Initialize pyenv if available
if command -v pyenv 1>/dev/null 2>&1; then
    export PYENV_ROOT="$HOME/.pyenv"
    export PATH="$PYENV_ROOT/bin:$PATH"
    eval "$(pyenv init -)"
    eval "$(pyenv virtualenv-init -)"
fi

# Check if venv exists
if [ ! -d "lora_env" ] && ! pyenv virtualenvs | grep -q "lora_env"; then
    echo "❌ No virtual environment found. Run ./setup.sh first."
    exit 1
fi

# Activate environment
if command -v pyenv &> /dev/null && pyenv virtualenvs | grep -q "lora_env"; then
    echo "🔑 Activating pyenv virtualenv..."
    if ! pyenv activate lora_env; then
        echo "⚠️ pyenv activation failed. Falling back to built-in venv."
        source lora_env/bin/activate
    fi
else
    echo "🔑 Activating venv..."
    source lora_env/bin/activate
fi

# Run the script with any arguments passed
echo "🚀 Running lora_dataset_prep.py..."
python scripts/lora_dataset_prep.py "$@"
