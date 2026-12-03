
import { useState, useRef, useEffect } from "react";
import { ArrowUp, LoaderCircle } from "lucide-react";

export default function ChatInput({
  onSend,
  isLoading,
}) {
  const [question, setQuestion] = useState("");
  const textareaRef = useRef(null);

  useEffect(() => {
    const textarea = textareaRef.current;

    if (!textarea) return;

    textarea.style.height = "auto";
    textarea.style.height = `${Math.min(
      textarea.scrollHeight,
      160
    )}px`;
  }, [question]);

  function handleSubmit(event) {
    event.preventDefault();

    const query = question.trim();

    if (!query || isLoading) return;

    onSend(query);
    setQuestion("");
  }

  function handleKeyDown(event) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      handleSubmit(event);
    }
  }

  return (
    <section className="composer-container">
      <form
        className="chat-composer"
        onSubmit={handleSubmit}
      >
        <textarea
          ref={textareaRef}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask Astrix about IT support..."
          aria-label="Your question"
          rows={1}
        />

        <button
          type="submit"
          className="send-button"
          disabled={!question.trim() || isLoading}
          aria-label="Send message"
        >
          {isLoading ? (
            <LoaderCircle
              size={21}
              className="spin"
            />
          ) : (
            <ArrowUp size={23} />
          )}
        </button>
      </form>

      <p className="composer-disclaimer">
        Astrix can make mistakes. Verify critical IT decisions.
      </p>
    </section>
  );
}
