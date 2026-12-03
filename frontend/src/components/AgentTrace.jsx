
import {
  Workflow,
  CheckCircle2,
  LoaderCircle,
  AlertCircle,
  ShieldCheck,
  Globe,
  CircleHelp,
} from "lucide-react";

import "../styles/trace.css";
function getStepAppearance(item) {
  const text = String(item).toLowerCase();

  if (/\bweak\b/.test(text)) {
    return {
      className: "warning",
      Icon: AlertCircle,
    };
  }

  if (
    text.includes("web fallback") ||
    text.includes("tavily search")
  ) {
    return {
      className: "web",
      Icon: Globe,
    };
  }

  return {
    className: "success",
    Icon: CheckCircle2,
  };
}
const sourceLabels = {
  private_kb: "Private Knowledge Base",
  web: "External Web Evidence",
  web_search: "External Web Evidence",
  external_web: "External Web Evidence",
  no_evidence: "Insufficient Evidence",
};

export default function AgentTrace({
  trace = [],
  sourceUsed,
  isLoading,
  error,
  isOpen,
}) {
  const isPrivate = sourceUsed === "private_kb";

  const isWeb = [
  "web",
  "web_search",
  "external_web",
    ].includes(
        sourceUsed
    );

  const SourceIcon = isPrivate
    ? ShieldCheck
    : isWeb
      ? Globe
      : CircleHelp;

  return (
    <aside className={`trace-panel ${!isOpen ? "closed" : ""}`}>
      <div className="trace-header">
        <h2>Agent Trace</h2>
        <Workflow size={20} />
      </div>

      <p>
        Explore how Astrix retrieves knowledge,
        evaluates evidence and generates answers.
      </p>

      {isLoading ? (
        <div className="trace-loading" role="status">
          <LoaderCircle size={30} className="spin" />

          <strong>Executing workflow</strong>

          <span>Waiting for LangGraph response...</span>
        </div>
      ) : error ? (
        <div className="trace-error">
          <AlertCircle size={24} />
          <strong>Execution failed</strong>
          <span>{error}</span>
        </div>
      ) : trace.length > 0 ? (
        <>
          <div className="trace-complete">
            <CheckCircle2 size={15} />
            Execution completed
          </div>

          <div className="trace-section-label">
            EXECUTION PIPELINE
          </div>

          <div className="trace-timeline">
                      
          {trace.map((item, index) => {
            const { className, Icon } = getStepAppearance(item);

            return (
              <div
                className={`trace-step ${className}`}
                key={`${index}-${item}`}
                style={{
                  animationDelay: `${Math.min(index, 10) * 80}ms`,
                }}
              >
                <div className="trace-step-icon">
                  <Icon size={19} />
                </div>

                <div className="trace-step-content">
                  <span>
                    STEP {String(index + 1).padStart(2, "0")}
                  </span>

                  <strong>{item}</strong>
                </div>
              </div>
            );
          })}

          </div>
        </>
      ) : (
        <div className="trace-placeholder">
          <Workflow size={28} strokeWidth={1.5} />
          <p>Awaiting your first request.</p>
        </div>
      )}

      {!isLoading && sourceUsed && (
        <div className="final-source-card">
          <span>FINAL SOURCE</span>

          <div
            className={`final-source-value ${
              isPrivate ? "private" : isWeb ? "web" : ""
            }`}
          >
            <SourceIcon size={21} />

            <strong>
              {sourceLabels[sourceUsed] || sourceUsed}
            </strong>
          </div>
        </div>
      )}
    </aside>
  );
}
