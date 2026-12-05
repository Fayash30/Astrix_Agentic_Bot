from pathlib import Path

# Current working directory
root = Path(".")

# Folders to create
folders = [
    "app/api",
    "app/core",
    "app/rag",
    "app/services",
    "data",
    "templates",
    "static",
    "uploads",
    "tests",
    "frontend/src/components",
    "frontend/src/services",
    "frontend/src/hooks",
    "frontend/src/styles",
    "evaluation",
    "evaluation/reports"
]

# Files to create
files = [
    "app/main.py",
    "ingest_sample_kb.py",
    "requirements.txt",
    ".env",
    "run.py",
    "frontend/src/styles/global.css",
    "frontend/src/hooks/useChat.js",
    "frontend/src/services/api.js",
    "frontend/src/components/Sidebar.jsx",
    "frontend/src/components/ChatWindow.jsx",
    "frontend/src/components/ChatMessage.jsx",
    "frontend/src/components/ChatInput.jsx",
    "frontend/src/components/AgentTrace.jsx",
    "frontend/src/components/SourceCard.jsx",
    "frontend/src/components/UploadModal.jsx",
    "evaluation/init.py",
    "evaluation/dataset.json",
    "evaluation/metrics.py",
    "evaluation/runner.py"
]

# Create Folders
for folder in folders:
    (root / folder).mkdir(parents=True, exist_ok=True)

# Create Files
for file in files:
    (root / file).touch(exist_ok=True)

print("Project Structure created successfully")