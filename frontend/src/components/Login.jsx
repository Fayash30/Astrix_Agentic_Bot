
import { useState } from "react";

import {
  Orbit,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  Loader2,
} from "lucide-react";

import "../styles/auth.css";


export default function Login({
  onLogin,
  loading,
  error,
}) {

  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);


  async function handleSubmit(event) {
    event.preventDefault();

    if (!password || loading) return;

    await onLogin(password);

    setPassword("");
  }


  return (
    <main className="auth-screen">

      <div className="auth-container">

        <div className="auth-brand">

          <div className="auth-logo">
            <Orbit size={32} />
          </div>

          <h1>
            Astrix<span>.</span>
          </h1>

          <p>Enterprise IT Support Assistant</p>

        </div>

        <form
          className="auth-card"
          onSubmit={handleSubmit}
        >

          <h2>Welcome back</h2>

          <p className="auth-description">
            Enter your access password to continue
            to your workspace.
          </p>

          <label htmlFor="access-password">
            Access password
          </label>

          <div className="auth-input">

            <Lock size={17} />

            <input
              id="access-password"
              type={visible ? "text" : "password"}
              placeholder="Enter your password"
              value={password}
              onChange={(event) =>
                setPassword(event.target.value)
              }
              autoComplete="current-password"
              disabled={loading}
              required
              autoFocus
            />

            <button
              type="button"
              onClick={() => setVisible(!visible)}
              aria-label={
                visible
                  ? "Hide password"
                  : "Show password"
              }
            >
              {visible
                ? <EyeOff size={17} />
                : <Eye size={17} />}
            </button>

          </div>

          {error && (
            <div className="auth-error" role="alert">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="auth-submit"
            disabled={loading || !password}
          >
            {loading ? (
              <>
                <Loader2
                  size={17}
                  className="auth-spinner"
                />
                Authenticating...
              </>
            ) : (
              <>
                Access workspace
                <ArrowRight size={17} />
              </>
            )}
          </button>

          <div className="auth-security">
            <ShieldCheck size={15} />
            Authorized access only
          </div>

        </form>

        <p className="auth-footer">
          ALTRAIS SOLUTIONS · IT WORKSPACE
        </p>

      </div>

    </main>
  );
}
