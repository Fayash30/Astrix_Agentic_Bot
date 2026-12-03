
import {
  Orbit,
  Plus,
  MessageSquare,
  FileUp,
  Building2,
  ShieldCheck,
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

          <button
            className="nav-item"
            onClick={onUpload}
          >
            <FileUp size={18} />
            Add document
          </button>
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
              Web fallback enabled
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
