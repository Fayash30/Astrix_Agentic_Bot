
import { useEffect, useState } from "react";
import DeleteModal from "./components/DeleteModal";
import UploadModal from "./components/UploadModal";
import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";
import ChatWindow from "./components/ChatWindow";
import AgentTrace from "./components/AgentTrace";
import { LogOut, Loader2 } from "lucide-react";
import Login from "./components/Login";
import useAuth from "./hooks/useAuth";
import "./styles/auth.css";
import useChat from "./hooks/useChat";
import { checkHealth } from "./services/api";
import "./styles/layout.css";

function Workspace({
  onLogout,
  authLoading,
  authError,
}) {
  const {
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
  } = useChat();

  async function handleOpenConversation(id) {
    await openConversation(id);
    setSidebarOpen(false);
  }

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [traceOpen, setTraceOpen] = useState(
    () => window.innerWidth > 1200
  );

  const [backendStatus, setBackendStatus] =
    useState("checking");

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

  function handleDeleteRequest(id) {
    const target = conversations.find(
      (item) => item.conversation_id === id
    );

    if (target) {
      setDeleteTarget(target);
    }
  }
  function handleUpload() {
    setSidebarOpen(false);
    setUploadOpen(true);
  }

  function handleInspectTrace(message) {
    inspectTrace(message);
    setTraceOpen(true);
  }

  return (
    <div
      className={`app-shell ${
        !traceOpen ? "trace-hidden" : ""
      }`}
    >
      {sidebarOpen && (
        <button
          className="panel-overlay"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        />
      )}

        <Sidebar
          onNewChat={handleNewChat}
          onUpload={handleUpload}
          isLoading={isLoading || isRestoring}
          backendStatus={backendStatus}
          isOpen={sidebarOpen}
          onClose={() => setSidebarOpen(false)}

          conversations={conversations}
          activeConversationId={activeConversationId}
          isRestoring={isRestoring}
          historyError={historyError}
          onOpenConversation={handleOpenConversation}
          onDeleteConversation={handleDeleteRequest}
          onReloadHistory={reloadHistory}
        />


      <main className="main-workspace">
        <Topbar
          onToggleSidebar={() => setSidebarOpen(true)}
          onToggleTrace={() => setTraceOpen((prev) => !prev)}
          traceOpen={traceOpen}
        />
        <div style={{
          display: "flex",
          justifyContent: "flex-end",
          padding: "8px 16px",
          gap: "12px",
          alignItems: "center",
        }}>

          {authError && (
            <span className="auth-error" role="alert">
              {authError}
            </span>
          )}

          <button
            type="button"
            className="auth-logout"
            onClick={onLogout}
            disabled={
              authLoading || isLoading || isRestoring
            }
          >
            <LogOut size={15} />
            Sign out
          </button>

        </div>

        <ChatWindow
          messages={messages}
          isLoading={isLoading || isRestoring}
          error={error}
          onSend={askAgent}
          onInspectTrace={handleInspectTrace}
          selectedTraceId={selectedTraceId}
        />
      </main>

      <AgentTrace
        trace={trace}
        sourceUsed={sourceUsed}
        isLoading={isLoading}
        error={error && !selectedTraceId ? error : null}
        isOpen={traceOpen}
      />

      {uploadOpen && (
        <UploadModal
          onClose={() => setUploadOpen(false)}
        />
        
      )}
      {deleteTarget && (
        <DeleteModal
          conversation={deleteTarget}
          onClose={() => setDeleteTarget(null)}
          onConfirm={removeConversation}
        />
      )}
    </div>
  );
}

export default function App() {

  const {
    authenticated,
    checking,
    loading,
    error,
    signIn,
    signOut,
  } = useAuth();


  if (checking) {
    return (
      <main className="auth-screen">
        <div className="auth-checking">
          <Loader2
            size={20}
            className="auth-spinner"
          />
          Initializing secure workspace...
        </div>
      </main>
    );
  }


  if (!authenticated) {
    return (
      <Login
        onLogin={signIn}
        loading={loading}
        error={error}
      />
    );
  }


  return (
    <Workspace
      onLogout={signOut}
      authLoading={loading}
      authError={error}
    />
  );
}
