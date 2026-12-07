
import { useEffect, useRef } from "react";

import {
  Orbit,
  ShieldCheck,
  KeyRound,
  Monitor,
  Globe,
  ArrowUpRight,
  AlertCircle,
} from "lucide-react";

import ChatMessage from "./ChatMessage";
import ChatInput from "./ChatInput";

import "../styles/chat.css";

const suggestions = [
  {
    icon: ShieldCheck,
    title: "VPN & connectivity",
    description: "Connect to your company VPN",
    question: "How do I connect to the company VPN?",
  },
  {
    icon: KeyRound,
    title: "Account & access",
    description: "Understand password reset policies",
    question: "What is our password reset policy?",
  },
  {
    icon: Monitor,
    title: "Software support",
    description: "Company software installation",
    question: "What is our software installation policy?",
  },
  {
  icon: Globe,
  title: "Web-assisted support",
  description: "Explore external technical guidance",
  question: "How do I troubleshoot Microsoft Teams error CAA20002?",
  },
];

export default function ChatWindow({
  messages,
  isLoading,
  error,
  onSend,
  onInspectTrace,
  selectedTraceId,
  quotaExhausted = false,
}) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, isLoading, error]);

  return (
    <div className="chat-window">
      <section
        className={`chat-scroll ${
          messages.length === 0 ? "empty-chat" : ""
        }`}
      >
        {messages.length === 0 ? (
          <div className="welcome-screen">
            <div className="welcome-icon">
              <Orbit size={48} strokeWidth={1.5} />
            </div>

            <h1>How can I help you?</h1>

            <p>
              Your enterprise knowledge, intelligently
              connected. Get reliable answers to IT
              support questions with Astrix.
            </p>

            <div className="suggestion-grid">
              {suggestions.map((suggestion) => {
                const Icon = suggestion.icon;

                return (
                  <button
                    key={suggestion.title}
                    className="suggestion-card"
                    onClick={() => onSend(suggestion.question)}
                    disabled={isLoading || quotaExhausted}
                  >
                    <div className="suggestion-top">
                      <Icon size={21} />
                      <ArrowUpRight size={16} />
                    </div>

                    <strong>{suggestion.title}</strong>

                    <span>{suggestion.description}</span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                onInspectTrace={onInspectTrace}
                isSelected={selectedTraceId === message.id}
                isLoading={isLoading}
              />
            ))}

            {isLoading && (
              <div
                className="loading-message"
                role="status"
              >
                <div className="assistant-avatar">
                  <Orbit size={22} />
                </div>

                <div className="loading-content">
                  <strong>Astrix</strong>

                  <div className="loading-status">
                    <div className="thinking-dots">
                      <span />
                      <span />
                      <span />
                    </div>

                    Processing your request...
                  </div>
                </div>
              </div>
            )}

            {error && (
              <div className="chat-error" role="alert">
                <AlertCircle size={19} />

                <div>
                  <strong>Something went wrong</strong>
                  <p>{error}</p>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        )}
      </section>

      
      {quotaExhausted ? (
        <div
          className="demo-limit-notice"
          role="status"
        >
          The available demo question allowance has been
          reached. You can still explore your conversations,
          citations and agent traces.
        </div>
      ) : (
        <ChatInput
          onSend={onSend}
          isLoading={isLoading}
        />
      )}

    </div>
  );
}
