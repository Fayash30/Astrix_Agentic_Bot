
import {
  Orbit,
  Plus,
  MessageSquare,
  FileUp,
  Building2,
  ShieldCheck,
  Trash2,
  RefreshCw,
  Globe2,
  X,
} from "lucide-react";

import "../styles/sidebar.css";

export default function Sidebar({
  onNewChat,
  onUpload,
  isLoading,
  backendStatus,
  isOpen,
  onClose,

  conversations = [],
  activeConversationId,
  isRestoring,
  historyError,
  onOpenConversation,
  onDeleteConversation,
  onReloadHistory,
  isOwner = false,
}) {
  const statusLabels = {
    checking: "Connecting...",
    online: "Backend connected",
    offline: "Backend unavailable",
  };

  return (
    <aside className={`sidebar ${isOpen ? "sidebar-open" : ""}`}>
      <div className="sidebar-top">

        {/* Brand */}
        <div className="brand">
          <div className="brand-icon">
            <Orbit size={28} strokeWidth={1.8} />
          </div>

          <div className="brand-text">
            <h1>Astrix<span>.</span></h1>
            <p>ENTERPRISE AI</p>
          </div>

          <button
            className="sidebar-close icon-button"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        {/* New conversation */}
        <button
          className="new-chat-button"
          onClick={onNewChat}
          disabled={isLoading}
        >
          <Plus size={19} />
          New conversation
        </button>

        {/* Workspace navigation */}
        <div className="sidebar-section">
          <p className="section-label">WORKSPACE</p>

          <button
            className="nav-item active"
            onClick={onClose}
            aria-current="page"
          >
            <MessageSquare size={18} />
            AI Assistant
          </button>

          {isOwner && (
            <button
              className="nav-item"
              onClick={onUpload}
            >
              <FileUp size={18} />
              Add document
            </button>
          )}
        </div>

        {/* Persistent conversation history */}
        <div className="sidebar-section history-section">

          <div className="history-heading">

            <p className="section-label">
              RECENT CONVERSATIONS
            </p>

            <button
              type="button"
              className="history-refresh"
              onClick={onReloadHistory}
              disabled={isLoading || isRestoring}
              title="Refresh conversations"
              aria-label="Refresh conversations"
            >
              <RefreshCw size={14} />
            </button>

          </div>

          {historyError && (
            <p className="history-error" role="alert">
              {historyError}
            </p>
          )}

          {isRestoring && conversations.length === 0 && (
            <p className="history-empty">
              Loading conversations...
            </p>
          )}

          {!isRestoring &&
            !historyError &&
            conversations.length === 0 && (
              <p className="history-empty">
                Your conversations will appear here.
              </p>
            )}

          <div className="conversation-list">

            {conversations.map((conversation) => {

              const id = conversation.conversation_id;

              const active = id === activeConversationId;

              return (
                <div
                  key={id}
                  className={`conversation-item ${
                    active ? "conversation-active" : ""
                  }`}
                >

                  <button
                    type="button"
                    className="conversation-open"
                    disabled={isLoading || isRestoring}
                    onClick={() => onOpenConversation(id)}
                    title={conversation.title}
                    aria-current={active ? "true" : undefined}
                  >

                    <MessageSquare size={15} />

                    <span>
                      {conversation.title}
                    </span>

                  </button>

                  <button
                    type="button"
                    className="conversation-delete"
                    disabled={isLoading || isRestoring}
                    onClick={() => onDeleteConversation(id)}
                    title="Delete conversation"
                    aria-label={`Delete ${conversation.title}`}
                  >
                    <Trash2 size={14} />
                  </button>

                </div>
              );
            })}

          </div>

        </div>

        {/* System information */}
        <div className="sidebar-section">
          <p className="section-label">SYSTEM</p>

          <div className="system-card">
            <div className="system-status">
              <span
                className={`status-indicator ${backendStatus}`}
              />
              {statusLabels[backendStatus] || "Unknown"}
            </div>

            <div className="system-feature">
              <ShieldCheck size={15} />
              Private knowledge first
            </div>

            <div className="system-feature">
              <Globe2 size={15} />
              Web fallback supported
            </div>
          </div>
        </div>
      </div>

      {/* Company identity */}
      <div className="sidebar-footer">
        <div className="company-icon">
          <Building2 size={20} />
        </div>

        <div className="company-info">
          <strong>Altrais Solutions</strong>
          <span>Enterprise workspace</span>
        </div>
      </div>
    </aside>
  );
}
