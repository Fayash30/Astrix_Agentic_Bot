
import { useState, useRef } from "react";
import { sendMessage } from "../services/api";

export default function useChat() {
  const [messages, setMessages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [sourceUsed, setSourceUsed] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
    
  const requestInProgress = useRef(false);

  async function askAgent(question) {
    const query = question.trim();

    if (!query || requestInProgress.current) return;

    requestInProgress.current = true;

    const userMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: query,
    };

    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);
    setError(null);
    setTrace([]);
    setSourceUsed(null);

    try {
      const data = await sendMessage(query);

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        source: data.source_used,
        citations: data.citations || [],
        trace: data.trace || [],
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setTrace(data.trace || []);
      setSourceUsed(data.source_used);
    } catch (err) {
      setError(err.message);
      setTrace(["Request failed"]);
    } finally {
      setIsLoading(false);
      requestInProgress.current = false;
    }
  }

  function clearChat() {
    if (requestInProgress.current) return;

    setMessages([]);
    setTrace([]);
    setSourceUsed(null);
    setError(null);
  }

  return {
    messages,
    trace,
    sourceUsed,
    isLoading,
    error,
    askAgent,
    clearChat,
  };
}
