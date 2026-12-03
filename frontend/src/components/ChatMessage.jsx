
import { useState, useEffect, useRef } from "react";
import {
  Orbit,
  Copy,
  Check,
  Workflow,
  ShieldCheck,
  Globe,
} from "lucide-react";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeSanitize from "rehype-sanitize";

import SourceCard from "./SourceCard";

const sourceLabels = {
  private_kb: "Private Knowledge",
  web: "Web Evidence",
  web_search: "Web Evidence",
  external_web: "Web Evidence",
  no_evidence: "Insufficient Evidence",
};

export default function ChatMessage({
  message,
  onInspectTrace,
  isSelected,
  isLoading,
}) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const copyTimer = useRef(null);

  useEffect(() => {
    return () => clearTimeout(copyTimer.current);
  }, []);

  const isUser = message.role === "user";
  const isPrivate = message.source === "private_kb";

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(message.content);

      setCopied(true);
      setCopyError(false);
    } catch {
      setCopyError(true);
    }

    clearTimeout(copyTimer.current);

    copyTimer.current = setTimeout(() => {
      setCopied(false);
      setCopyError(false);
    }, 1800);
  }

  if (isUser) {
    return (
      <article className="chat-message user-message">
        <div className="user-bubble">
          {message.content}
        </div>
      </article>
    );
  }

  return (
    <article className="chat-message assistant-message">
      <div className="assistant-avatar">
        <Orbit size={22} strokeWidth={1.8} />
      </div>

      <div className="assistant-content">
        <div className="assistant-header">
          <strong>Astrix</strong>

          {message.source && (
            <span
              className={`message-source ${
                isPrivate ? "private" : "external"
              }`}
            >
              {isPrivate ? (
                <ShieldCheck size={13} />
              ) : (
                <Globe size={13} />
              )}

              {sourceLabels[message.source] || message.source}
            </span>
          )}
        </div>

        <div className="markdown-body">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeSanitize]}
            components={{
              a: ({ node, ...props }) => (
                <a
                  {...props}
                  target="_blank"
                  rel="noopener noreferrer"
                />
              ),
              img: ({ alt }) => (
                <span>[Image: {alt || "attachment"}]</span>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        </div>

        {message.citations?.length > 0 && (
          <section className="message-sources">
            <h4>REFERENCED SOURCES</h4>

            <div className="source-grid">
              {message.citations.map((citation, index) => (
                <SourceCard
                  key={`${message.id}-${index}`}
                  citation={citation}
                />
              ))}
            </div>
          </section>
        )}

        <div className="message-actions">
          <button
            className="message-action"
            onClick={handleCopy}
          >
            {copied ? <Check size={15} /> : <Copy size={15} />}

            {copied
              ? "Copied"
              : copyError
                ? "Copy failed"
                : "Copy"}
          </button>

          <button
            className={`message-action ${
              isSelected ? "active" : ""
            }`}
            onClick={() => onInspectTrace(message)}
            disabled={isLoading}
          >
            <Workflow size={15} />
            View trace
          </button>
        </div>
      </div>
    </article>
  );
}
