
#!/usr/bin/env bash

set -euo pipefail

echo "Installing Python dependencies..."

uv sync --locked --no-dev --no-install-project

echo "Installing frontend dependencies..."

cd frontend

npm ci --include=dev

echo "Building React frontend..."

npm run build

cd ..

echo "Verifying production frontend..."

test -f frontend/dist/index.html

echo "Astrix build completed successfully."
