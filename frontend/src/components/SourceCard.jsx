
import {
  FileText,
  Globe,
  ExternalLink,
} from "lucide-react";

function getSafeUrl(value) {
  try {
    const url = new URL(value);

    if (["https:", "http:"].includes(url.protocol)) {
      return url.href;
    }
  } catch {
    return null;
  }

  return null;
}

export default function SourceCard({ citation }) {
  const safeUrl = getSafeUrl(citation.url);
  const title = citation.title || "Referenced document";

  const content = (
    <>
      <div className={`source-icon ${safeUrl ? "web" : ""}`}>
        {safeUrl ? <Globe size={18} /> : <FileText size={18} />}
      </div>

      <div className="source-details">
        <strong title={title}>{title}</strong>

        <span>
          {safeUrl ? "External web source" : "Internal document"}
        </span>
      </div>

      {safeUrl && (
        <ExternalLink
          size={14}
          className="source-external"
        />
      )}
    </>
  );

  if (safeUrl) {
    return (
      <a
        className="source-card"
        href={safeUrl}
        target="_blank"
        rel="noopener noreferrer"
      >
        {content}
      </a>
    );
  }

  return <div className="source-card">{content}</div>;
}
