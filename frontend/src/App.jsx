
import { useEffect, useState } from "react";
import { Orbit, Workflow } from "lucide-react";

import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";

import useChat from "./hooks/useChat";
import { checkHealth } from "./services/api";

import "./styles/layout.css";

export default function App() {
  const {
    messages,
    trace,
    sourceUsed,
    isLoading,
    clearChat,
  } = useChat();

  const [sidebarOpen, setSidebarOpen] = useState(false);

  const [traceOpen, setTraceOpen] = useState(
    () => window.innerWidth > 1200
  );

  const [backendStatus, setBackendStatus] =
    useState("checking");

  // Check backend connectivity
  useEffect(() => {
    let active = true;

    async function verifyBackend() {
      try {
        await checkHealth();

        if (active) {
          setBackendStatus("online");
        }
      } catch {
        if (active) {
          setBackendStatus("offline");
        }
      }
    }

    verifyBackend();

    const interval = setInterval(
      verifyBackend,
      30000
    );

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  function handleNewChat() {
    clearChat();
    setSidebarOpen(false);
  }

  function handleUpload() {
    setSidebarOpen(false);

    // Temporary until UploadModal is implemented.
    alert("Document upload will be available in the next stage.");
  }

  return (
    <div
      className={`app-shell ${
        !traceOpen ? "trace-hidden" : ""
      }`}
    >
      {/* Mobile overlay */}
      {sidebarOpen && (
        <button
          className="panel-overlay"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        />
      )}

      {/* Left sidebar */}
      <Sidebar
        onNewChat={handleNewChat}
        onUpload={handleUpload}
        isLoading={isLoading}
        backendStatus={backendStatus}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      {/* Main workspace */}
      <main className="main-workspace">
        <Topbar
          onToggleSidebar={() => setSidebarOpen(true)}
          onToggleTrace={() => setTraceOpen(
            (prev) => !prev
          )}
          traceOpen={traceOpen}
        />

        {/* Temporary welcome screen */}
        <section className="workspace-content">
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
          </div>
        </section>
      </main>

      {/* Temporary agent trace */}
      <aside
        className={`trace-panel ${
          !traceOpen ? "closed" : ""
        }`}
      >
        <h2>Agent Trace</h2>

        <p>
          Explore how Astrix retrieves knowledge,
          evaluates evidence and generates answers.
        </p>

        <div className="trace-placeholder">
          <Workflow size={28} strokeWidth={1.5} />

          <p>Awaiting your first request.</p>
        </div>
      </aside>
    </div>
  );
}
