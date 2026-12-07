import os

os.environ["DATABASE_BACKEND"] = "sqlite"

from app.rag.workflow import ask

result = ask("Hello, this is a live integration test. Please reply as a greeting😁.")

answer = result.get("answer", "")
if isinstance(answer, list):  # Gemini may return content blocks
    answer = "".join(
        block.get("text", "")
        for block in answer
        if isinstance(block, dict) and block.get("type") == "text"
    )

print("Answer:", answer)
print("Source:", result.get("source_used"))
print("Trace:", result.get("trace"))

if not answer:
    raise RuntimeError("The workflow returned an empty answer")