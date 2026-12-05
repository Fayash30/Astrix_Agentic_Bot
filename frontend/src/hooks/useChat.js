
import { useState, useRef } from "react";
import { sendMessage } from "../services/api";

export default function useChat() {
  const [messages, setMessages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [sourceUsed, setSourceUsed] = useState(null);
  const [selectedTraceId, setSelectedTraceId] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const requestInProgress = useRef(false);
  const conversationId = useRef(null);

  if (conversationId.current === null) {
    conversationId.current = crypto.randomUUID();
  }

  async function askAgent(question) {
    const query = question.trim();

    if (!query || requestInProgress.current) return;

    requestInProgress.current = true;

    setMessages((prev) => [
      ...prev,
      {
        id: crypto.randomUUID(),
        role: "user",
        content: query,
      },
    ]);

    setIsLoading(true);
    setError(null);
    setTrace([]);
    setSourceUsed(null);
    setSelectedTraceId(null);

    try {
      const data = await sendMessage(
        query,
      conversationId.current
    );

    if (data.conversation_id !== conversationId.current) {
    throw new Error(
      "Conversation synchronization failed. Please start a new conversation."
    );
}

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        source: data.source_used,
        contextualizedQuestion: data.contextualized_question || query,
        rewrittenQuery: data.rewritten_query || query,
        citations: data.citations || [],
        trace: data.trace || [],
      };

      setMessages((prev) => [...prev, assistantMessage]);

      setTrace(assistantMessage.trace);
      setSourceUsed(assistantMessage.source);
      setSelectedTraceId(assistantMessage.id);

    } catch (err) {
      setError(err.message);
      setTrace(["Request failed"]);
    } finally {
      setIsLoading(false);
      requestInProgress.current = false;
    }
  }

  function inspectTrace(message) {
    if (requestInProgress.current) return;

    setTrace(message.trace || []);
    setSourceUsed(message.source || null);
    setSelectedTraceId(message.id);
  }

  function clearChat() {
    if (requestInProgress.current) return;

    conversationId.current = crypto.randomUUID();

    setMessages([]);
    setTrace([]);
    setSourceUsed(null);
    setSelectedTraceId(null);
    setError(null);
  }

  return {
    messages,
    trace,
    sourceUsed,
    selectedTraceId,
    isLoading,
    error,
    askAgent,
    inspectTrace,
    clearChat,
  };
}
