
const API_BASE = "/api";

async function handleResponse(response) {
  const data = await response.json();

  if (!response.ok) {
    const detail = data.detail;

    throw new Error(
      typeof detail === "string"
        ? detail
        : "Request failed. Please try again."
    );
  }

  return data;
}

export async function sendMessage(question) {
  const response = await fetch(`${API_BASE}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ question }),
  });

  return handleResponse(response);
}

export async function ingestDocument(file, adminKey) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/ingest`, {
    method: "POST",
    headers: {
      "X-Admin-Key": adminKey,
    },
    body: formData,
  });

  return handleResponse(response);
}

export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  return handleResponse(response);
}
