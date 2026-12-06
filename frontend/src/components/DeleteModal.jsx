
import { useEffect, useRef, useState } from "react";
import {
  Trash2,
  X,
  MessageSquare,
  AlertTriangle,
  Loader2,
} from "lucide-react";

import "../styles/delete-modal.css";

export default function DeleteModal({
  conversation,
  onClose,
  onConfirm,
}) {
  const dialogRef = useRef(null);
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    dialog.showModal();

    return () => {
      if (dialog.open) dialog.close();
    };
  }, []);

  async function handleDelete() {
    if (deleting) return;

    setDeleting(true);
    setError(null);

    try {
      await onConfirm(conversation.conversation_id);
      onClose();
    } catch (err) {
      setError(err.message || "Unable to delete conversation.");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="delete-modal"
      aria-labelledby="delete-title"
      aria-describedby="delete-description"
      onCancel={(event) => {
        event.preventDefault();
        if (!deleting) onClose();
      }}
    >
      <div className="delete-modal-header">
        <div className="delete-modal-icon">
          <Trash2 size={24} />
        </div>

        <button
          type="button"
          className="delete-modal-close"
          onClick={onClose}
          disabled={deleting}
          aria-label="Close dialog"
        >
          <X size={20} />
        </button>
      </div>

      <h2 id="delete-title">Delete conversation?</h2>

      <p id="delete-description">
        Are you sure you want to delete this conversation?
      </p>

      <div className="delete-conversation-preview">
        <MessageSquare size={17} />
        <span>{conversation.title}</span>
      </div>

      <div className="delete-warning">
        <AlertTriangle size={16} />
        <span>
          This action is permanent and cannot be undone.
        </span>
      </div>

      {error && (
        <p className="delete-error" role="alert">
          {error}
        </p>
      )}

      <div className="delete-modal-actions">
        <button
          type="button"
          className="delete-cancel-button"
          onClick={onClose}
          disabled={deleting}
          autoFocus
        >
          Cancel
        </button>

        <button
          type="button"
          className="delete-confirm-button"
          onClick={handleDelete}
          disabled={deleting}
        >
          {deleting ? (
            <Loader2 size={16} className="delete-spinner" />
          ) : (
            <Trash2 size={16} />
          )}

          {deleting ? "Deleting..." : "Delete chat"}
        </button>
      </div>
    </dialog>
  );
}
