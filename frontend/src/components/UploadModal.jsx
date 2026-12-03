
import { useState, useRef, useEffect } from "react";

import {
  FileUp,
  CloudUpload,
  FileText,
  Trash2,
  X,
  LockKeyhole,
  Eye,
  EyeOff,
  Database,
  LoaderCircle,
  CheckCircle2,
  AlertCircle,
  ShieldCheck,
} from "lucide-react";

import { ingestDocument } from "../services/api";

import "../styles/upload.css";

const SUPPORTED_EXTENSIONS = [
  ".pdf",
  ".txt",
  ".md",
  ".docx",
];

const MAX_FILE_SIZE = 10 * 1024 * 1024;

function formatFileSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function UploadModal({ onClose }) {
  const [file, setFile] = useState(null);
  const [adminKey, setAdminKey] = useState("");
  const [showKey, setShowKey] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const fileInputRef = useRef(null);
  const dialogRef = useRef(null);
  const uploadingRef = useRef(false);

  // Open native modal and restore focus on cleanup.
  useEffect(() => {
    const dialog = dialogRef.current;

    dialog.showModal();

    return () => {
      dialog.close();
    };
  }, []);

  function handleClose() {
    if (!uploadingRef.current) {
      onClose();
    }
  }

  function handleCancel(event) {
    event.preventDefault();
    handleClose();
  }

  function selectFile(selectedFile) {
    if (uploadingRef.current || !selectedFile) return;

    setError(null);
    setResult(null);
    setFile(null);

    const extension = `.${selectedFile.name
      .split(".")
      .pop()
      .toLowerCase()}`;

    if (!SUPPORTED_EXTENSIONS.includes(extension)) {
      setError(
        "Unsupported file format. Please upload a PDF, TXT, MD or DOCX document."
      );
      return;
    }

    if (selectedFile.size === 0) {
      setError("The selected document is empty.");
      return;
    }

    if (selectedFile.size > MAX_FILE_SIZE) {
      setError("File size exceeds the 10 MB limit.");
      return;
    }

    setFile(selectedFile);
  }

  function handleFileChange(event) {
    selectFile(event.target.files?.[0]);

    // Allow the same file to be selected again.
    event.target.value = "";
  }

  function handleDragOver(event) {
    event.preventDefault();

    if (!uploadingRef.current) {
      setIsDragging(true);
    }
  }

  function handleDragLeave(event) {
    event.preventDefault();

    if (!event.currentTarget.contains(event.relatedTarget)) {
      setIsDragging(false);
    }
  }

  function handleDrop(event) {
    event.preventDefault();
    setIsDragging(false);

    if (uploadingRef.current) return;

    const files = event.dataTransfer.files;

    if (files.length !== 1) {
      setError("Please upload one document at a time.");
      return;
    }

    selectFile(files[0]);
  }

  function removeFile() {
    if (uploadingRef.current) return;

    setFile(null);
    setError(null);
  }

  async function handleUpload(event) {
    event.preventDefault();

    if (uploadingRef.current) return;

    if (!file) {
      setError("Please select a document.");
      return;
    }

    if (!adminKey.trim()) {
      setError("Please enter your admin access key.");
      return;
    }

    uploadingRef.current = true;

    setIsUploading(true);
    setError(null);
    setResult(null);

    try {
      const data = await ingestDocument(
        file,
        adminKey.trim()
      );

      setResult(data);

      // Remove credentials after successful ingestion.
      setAdminKey("");
      setShowKey(false);
    } catch (err) {
      setError(
        err.message || "Document ingestion failed."
      );
    } finally {
      uploadingRef.current = false;
      setIsUploading(false);
    }
  }

  function resetUpload() {
    setFile(null);
    setResult(null);
    setError(null);
    setAdminKey("");
    setShowKey(false);
  }

  return (
    <dialog
      ref={dialogRef}
      className="upload-modal"
      aria-labelledby="upload-title"
      onCancel={handleCancel}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          handleClose();
        }
      }}
    >
      <div className="upload-modal-inner">
        {/* Modal header */}

        <header className="upload-header">
          <div className="upload-header-icon">
            <FileUp size={24} />
          </div>

          <div className="upload-heading">
            <h2 id="upload-title">
              Add knowledge document
            </h2>

            <p>
              Expand Astrix's private knowledge base.
            </p>
          </div>

          <button
            type="button"
            className="icon-button"
            onClick={handleClose}
            disabled={isUploading}
            aria-label="Close upload modal"
          >
            <X size={21} />
          </button>
        </header>

        {result ? (
          /* Success state */

          <div className="upload-success" role="status">
            <div className="upload-success-icon">
              <CheckCircle2 size={42} />
            </div>

            <h3>Document indexed successfully</h3>

            <p>{result.file}</p>

            <div className="ingestion-stats">
              <div className="ingestion-stat">
                <strong>{result.chunks}</strong>
                <span>Chunks created</span>
              </div>

              <div className="ingestion-stat">
                <strong>{result.ids_created}</strong>
                <span>IDs created</span>
              </div>
            </div>

            <div className="upload-notice">
              <ShieldCheck size={19} />

              <span>
                The backend has completed document
                indexing. Your document is ready
                for retrieval once the index updates.
              </span>
            </div>

            <footer className="upload-footer">
              <button
                type="button"
                className="upload-secondary-button"
                onClick={resetUpload}
              >
                Upload another
              </button>

              <button
                type="button"
                className="upload-primary-button"
                onClick={handleClose}
              >
                <CheckCircle2 size={17} />
                Done
              </button>
            </footer>
          </div>
        ) : (
          <form onSubmit={handleUpload}>
            {/* File selection */}

            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.txt,.md,.docx"
              onChange={handleFileChange}
              disabled={isUploading}
              hidden
            />

            <div
              className={`upload-dropzone ${
                isDragging ? "dragging" : ""
              } ${isUploading ? "disabled" : ""}`}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
            >
              <div className="dropzone-icon">
                <CloudUpload size={32} />
              </div>

              <strong>
                Drag and drop your document here
              </strong>

              <span>or click to browse files</span>

              <button
                type="button"
                className="browse-button"
                onClick={() =>
                  fileInputRef.current?.click()
                }
                disabled={isUploading}
              >
                Browse files
              </button>

              <small>
                PDF, TXT, MD, DOCX · Max 10 MB
              </small>
            </div>

            {/* Selected file */}

            {file && (
              <div className="selected-file">
                <div className="selected-file-icon">
                  <FileText size={24} />
                </div>

                <div className="selected-file-details">
                  <strong title={file.name}>
                    {file.name}
                  </strong>

                  <span>
                    {formatFileSize(file.size)}
                    {" · "}
                    Ready for ingestion
                  </span>
                </div>

                <button
                  type="button"
                  className="icon-button remove-file"
                  onClick={removeFile}
                  disabled={isUploading}
                  aria-label="Remove selected document"
                >
                  <Trash2 size={18} />
                </button>
              </div>
            )}

            {/* Admin authentication */}

            <div className="admin-key-field">
              <label htmlFor="admin-key">
                Admin access key
              </label>

              <div className="admin-key-input">
                <LockKeyhole size={18} />

                <input
                  id="admin-key"
                  type={showKey ? "text" : "password"}
                  value={adminKey}
                  onChange={(event) =>
                    setAdminKey(event.target.value)
                  }
                  placeholder="Enter your admin access key"
                  autoComplete="off"
                  spellCheck={false}
                  disabled={isUploading}
                />

                <button
                  type="button"
                  className="icon-button"
                  onClick={() =>
                    setShowKey((prev) => !prev)
                  }
                  disabled={isUploading}
                  aria-label={
                    showKey ? "Hide key" : "Show key"
                  }
                >
                  {showKey ? (
                    <EyeOff size={18} />
                  ) : (
                    <Eye size={18} />
                  )}
                </button>
              </div>

              <small>
                Only authorized staff can add documents.
              </small>
            </div>

            {/* Security notice */}

            <div className="upload-notice">
              <ShieldCheck size={19} />

              <span>
                Documents are processed and indexed
                into Altrais Solutions' private
                knowledge base for future retrieval.
              </span>
            </div>

            {/* Error feedback */}

            {error && (
              <div className="upload-error" role="alert">
                <AlertCircle size={19} />
                <span>{error}</span>
              </div>
            )}

            {/* Loading state */}

            {isUploading && (
              <div className="ingestion-loading" role="status">
                <div className="ingestion-loading-title">
                  <LoaderCircle
                    size={18}
                    className="spin"
                  />

                  Processing and indexing document...
                </div>

                <div className="ingestion-progress">
                  <div />
                </div>

                <small>
                  Waiting for backend confirmation.
                  Please keep this window open.
                </small>
              </div>
            )}

            {/* Modal actions */}

            <footer className="upload-footer">
              <button
                type="button"
                className="upload-secondary-button"
                onClick={handleClose}
                disabled={isUploading}
              >
                Cancel
              </button>

              <button
                type="submit"
                className="upload-primary-button"
                disabled={
                  !file ||
                  !adminKey.trim() ||
                  isUploading
                }
              >
                {isUploading ? (
                  <LoaderCircle
                    size={18}
                    className="spin"
                  />
                ) : (
                  <Database size={18} />
                )}

                {isUploading
                  ? "Indexing..."
                  : "Ingest document"}
              </button>
            </footer>
          </form>
        )}
      </div>
    </dialog>
  );
}
