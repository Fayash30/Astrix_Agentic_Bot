
import { useEffect, useState, useRef } from "react";

import {
  sendMessage,
  getConversations,
  getConversation,
  deleteConversation,
} from "../services/api";


const STORAGE_KEY = "astrix_active_conversation";


function normalizeMessage(message) {
  return {
    id: message.id || crypto.randomUUID(),
    role: message.role,
    content: message.content,
    source: message.source_used || null,
    citations: message.citations || [],
    trace: message.trace || [],
    contextualizedQuestion:
      message.contextualized_question || "",
    rewrittenQuery:
      message.rewritten_query || "",
  };
}


export default function useChat() {

  const [messages, setMessages] = useState([]);
  const [trace, setTrace] = useState([]);
  const [sourceUsed, setSourceUsed] = useState(null);
  const [selectedTraceId, setSelectedTraceId] = useState(null);

  const [isLoading, setIsLoading] = useState(false);
  const [isRestoring, setIsRestoring] = useState(true);

  const [error, setError] = useState(null);
  const [historyError, setHistoryError] = useState(null);

  const [conversations, setConversations] = useState([]);

  const [activeConversationId, setActiveConversationId] =
    useState(() => crypto.randomUUID());

  const conversationId = useRef(activeConversationId);

  const requestInProgress = useRef(false);
  const historyInProgress = useRef(true);
  const historyRefreshVersion = useRef(0);

  function activateConversation(id) {
    conversationId.current = id;
    setActiveConversationId(id);

    localStorage.setItem(STORAGE_KEY, id);
  }


  function resetChatState() {
    setMessages([]);
    setTrace([]);
    setSourceUsed(null);
    setSelectedTraceId(null);
    setError(null);
  }


  function restoreMessages(savedMessages) {

    const restored = savedMessages.map(normalizeMessage);

    setMessages(restored);

    const lastAssistant = [...restored]
      .reverse()
      .find((message) => message.role === "assistant");

    setTrace(lastAssistant?.trace || []);
    setSourceUsed(lastAssistant?.source || null);
    setSelectedTraceId(lastAssistant?.id || null);
    setError(null);
  }



  async function refreshConversations() {
    const version = ++historyRefreshVersion.current;

    try {
      const data = await getConversations();

      if (version !== historyRefreshVersion.current) {
        return null;
      }

      const items = data.conversations || [];

      setConversations(items);
      setHistoryError(null);

      return items;

    } catch (err) {
      if (version === historyRefreshVersion.current) {
        setHistoryError(err.message);
      }

      return null;
    }
  }



  // Restore the previously active conversation
  // when the application first opens.
  useEffect(() => {

    let cancelled = false;

    async function initializeHistory() {

      historyInProgress.current = true;
      setIsRestoring(true);

      try {
        const data = await getConversations();

        if (cancelled) return;

        const items = data.conversations || [];

        setConversations(items);
        setHistoryError(null);

        const savedId = localStorage.getItem(STORAGE_KEY);

        const existing = items.find(
          (item) => item.conversation_id === savedId
        );

        if (existing) {
          const detail = await getConversation(savedId);

          if (cancelled) return;

          activateConversation(savedId);
          restoreMessages(detail.messages || []);

        } else {
          localStorage.removeItem(STORAGE_KEY);
        }

      } catch (err) {
        if (!cancelled) {
          setHistoryError(err.message);
        }

      } finally {
        if (!cancelled) {
          historyInProgress.current = false;
          setIsRestoring(false);
        }
      }
    }

    initializeHistory();

    return () => {
      cancelled = true;
    };

  }, []);


  async function askAgent(question) {

    const query = question.trim();

    if (
      !query ||
      requestInProgress.current ||
      historyInProgress.current
    ) {
      return;
    }

    requestInProgress.current = true;

    const currentId = conversationId.current;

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
      const data = await sendMessage(query, currentId);

      if (data.conversation_id !== currentId) {
        throw new Error(
          "Conversation synchronization failed."
        );
      }

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: data.answer,
        source: data.source_used,
        citations: data.citations || [],
        trace: data.trace || [],
        contextualizedQuestion:
          data.contextualized_question || query,
        rewrittenQuery:
          data.rewritten_query || query,
      };

      setMessages((prev) => [
        ...prev,
        assistantMessage,
      ]);

      setTrace(assistantMessage.trace);
      setSourceUsed(assistantMessage.source);
      setSelectedTraceId(assistantMessage.id);

      localStorage.setItem(STORAGE_KEY, currentId);

      // Refresh sidebar history without blocking chat.
      void refreshConversations();

    } catch (err) {
      setError(err.message);
      setTrace(["Request failed"]);

    } finally {
      setIsLoading(false);
      requestInProgress.current = false;
    }
  }


  async function openConversation(id) {

    if (
      requestInProgress.current ||
      historyInProgress.current ||
      id === conversationId.current
    ) {
      return;
    }

    historyInProgress.current = true;

    setIsRestoring(true);
    setHistoryError(null);

    try {
      const data = await getConversation(id);

      activateConversation(id);
      restoreMessages(data.messages || []);

    } catch (err) {
      setHistoryError(err.message);

    } finally {
      historyInProgress.current = false;
      setIsRestoring(false);
    }
  }


  function clearChat() {

    if (
      requestInProgress.current ||
      historyInProgress.current
    ) {
      return;
    }

    activateConversation(crypto.randomUUID());

    resetChatState();
  }


  
  async function removeConversation(id) {

      if (
        requestInProgress.current ||
        historyInProgress.current
      ) {
        throw new Error("Please wait for the current operation.");
      }

      historyInProgress.current = true;

      setIsRestoring(true);
      setHistoryError(null);

      try {
        await deleteConversation(id);
        historyRefreshVersion.current += 1;
        setConversations((prev) =>
          prev.filter(
            (item) => item.conversation_id !== id
          )
        );

        if (id === conversationId.current) {
          activateConversation(crypto.randomUUID());
          resetChatState();
        }

        await refreshConversations();

      } catch (err) {
        setHistoryError(err.message);
        throw err;

      } finally {
        historyInProgress.current = false;
        setIsRestoring(false);
      }
    }



  async function reloadHistory() {

    if (
      requestInProgress.current ||
      historyInProgress.current
    ) {
      return;
    }

    historyInProgress.current = true;
    setIsRestoring(true);

    try {
      await refreshConversations();

    } finally {
      historyInProgress.current = false;
      setIsRestoring(false);
    }
  }


  function inspectTrace(message) {

    if (
      requestInProgress.current ||
      historyInProgress.current
    ) {
      return;
    }

    setTrace(message.trace || []);
    setSourceUsed(message.source || null);
    setSelectedTraceId(message.id);
  }


  return {
    messages,
    trace,
    sourceUsed,
    selectedTraceId,

    isLoading,
    isRestoring,

    error,
    historyError,

    conversations,
    activeConversationId,

    askAgent,
    inspectTrace,
    clearChat,
    openConversation,
    removeConversation,
    reloadHistory,
  };
}
