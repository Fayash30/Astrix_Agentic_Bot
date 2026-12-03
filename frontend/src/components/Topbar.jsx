
import {
  Menu,
  Workflow,
  PanelRight,
} from "lucide-react";

export default function Topbar({
  onToggleSidebar,
  onToggleTrace,
  traceOpen,
}) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button
          className="icon-button mobile-menu"
          onClick={onToggleSidebar}
          aria-label="Open sidebar"
        >
          <Menu size={21} />
        </button>

        <div className="topbar-title">
          <h2>IT Support Assistant</h2>
          <p>Enterprise Knowledge Intelligence</p>
        </div>
      </div>

      <div className="topbar-right">
        <div className="rag-badge">
          <Workflow size={15} />
          <span>Agentic RAG</span>
        </div>

        <button
          className={`icon-button trace-toggle ${
            traceOpen ? "selected" : ""
          }`}
          onClick={onToggleTrace}
          aria-label="Toggle agent trace"
          aria-expanded={traceOpen}
        >
          <PanelRight size={20} />
        </button>
      </div>
    </header>
  );
}
