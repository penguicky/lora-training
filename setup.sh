#!/usr/bin/env bash
set -e

ENV_NAME="lora_env"
PYTHON_VERSION="3.11.9"

echo "🚀 Setting up LoRA Training Environment..."

# Ensure pyenv is available
if ! command -v pyenv &> /dev/null; then
    echo "❌ pyenv not found. Please install pyenv first."
    exit 1
fi

# Delete existing env if it exists
if pyenv virtualenvs --bare | grep -q "^${ENV_NAME}$"; then
    echo "⚠️ Virtualenv ${ENV_NAME} already exists. Deleting..."
    pyenv virtualenv-delete -f "$ENV_NAME"
fi

# Create new env
echo "🔍 Creating pyenv virtualenv..."
pyenv install -s "$PYTHON_VERSION"
pyenv virtualenv "$PYTHON_VERSION" "$ENV_NAME"

# Activate env manually
eval "$(pyenv init -)"
eval "$(pyenv virtualenv-init -)"
pyenv activate "$ENV_NAME"

# Ensure pip is found
PIP_CMD="$(pyenv which pip)"

echo "⬆️ Upgrading pip, setuptools, and wheel..."
"$PIP_CMD" install --upgrade pip setuptools wheel

echo "📦 Installing requirements..."
"$PIP_CMD" install -r requirements.txt

echo "📦 Installing DeepDanbooru from GitHub..."
"$PIP_CMD" install git+https://github.com/KichangKim/DeepDanbooru.git

echo "📦 Installing TensorFlow I/O..."
"$PIP_CMD" install tensorflow-io==0.34.0

echo "✅ Setup complete! Environment '${ENV_NAME}' is ready."
echo "👉 To activate: pyenv activate ${ENV_NAME}"
