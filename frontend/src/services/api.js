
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


export async function sendMessage(question, conversationId) {
  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question,
        conversation_id: conversationId,
      }),
    });

    return await parseResponse(response);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Unable to connect to Astrix. Please check the backend connection."
      );
    }

    throw error;
  }
}



export async function ingestDocument(file, adminKey) {
  const formData = new FormData();

  formData.append("file", file);

  try {
    const response = await fetch(`${API_BASE}/ingest`, {
      method: "POST",
      headers: {
        "X-Admin-Key": adminKey,
      },
      body: formData,
    });

    return await parseResponse(response);
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(
        "Unable to connect to Astrix. Please check the backend connection."
      );
    }

    throw error;
  }
}


export async function checkHealth() {
  const response = await fetch(`${API_BASE}/health`);
  return handleResponse(response);
}

async function parseResponse(response) {
  const contentType =
    response.headers.get("content-type") || "";

  if (
    response.status === 401 &&
    !response.url.includes("/auth/login") &&
    !response.url.includes("/ingest")
  ) {
    window.dispatchEvent(
      new Event("astrix:unauthorized")
    );
  }
  
  if (!response.ok) {
    if ([502, 503, 504].includes(response.status)) {
      throw new Error(
        "The backend service is currently unavailable. Please try again later."
      );
    }

    if (contentType.includes("application/json")) {
      const data = await response.json().catch(() => null);

      const detail =
        typeof data?.detail === "string"
          ? data.detail
          : null;

      throw new Error(
        detail || `Request failed (${response.status}).`
      );
    }

    throw new Error(
      `Unable to complete the request (${response.status}).`
    );
  }

  if (!contentType.includes("application/json")) {
    throw new Error(
      "The server returned an invalid response."
    );
  }

  try {
    return await response.json();
  } catch {
    throw new Error(
      "The server returned an unreadable response."
    );
  }
}

export async function getConversations() {
  const response = await fetch(
    `${API_BASE}/conversations`
  );

  return parseResponse(response);
}


export async function getConversation(conversationId) {
  const response = await fetch(
    `${API_BASE}/conversations/${encodeURIComponent(conversationId)}`
  );

  return parseResponse(response);
}


export async function deleteConversation(conversationId) {
  const response = await fetch(
    `${API_BASE}/conversations/${encodeURIComponent(conversationId)}`,
    {
      method: "DELETE",
    }
  );

  return parseResponse(response);
}


export async function login(password) {
  const response = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    credentials: "same-origin",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ password }),
  });

  return parseResponse(response);
}


export async function getSession() {
  const response = await fetch(`${API_BASE}/auth/session`, {
    credentials: "same-origin",
    cache: "no-store",
  });

  return parseResponse(response);
}


export async function logout() {
  const response = await fetch(`${API_BASE}/auth/logout`, {
    method: "POST",
    credentials: "same-origin",
  });

  return parseResponse(response);
}

export async function loginAsGuest() {
  const response = await fetch(`${API_BASE}/auth/guest`, {
    method: "POST",
    credentials: "same-origin",
  });

  return parseResponse(response);
}
