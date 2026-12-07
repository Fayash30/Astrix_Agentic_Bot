
import { useEffect, useState } from "react";

import {
  login,
  loginAsGuest,
  logout,
  getSession,
} from "../services/api";

export default function useAuth() {
  const [session, setSession] = useState(null);
  const [checking, setChecking] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const authenticated = session?.authenticated === true;
  const role = session?.role ?? null;
  const remainingQuestions =
    session?.remaining_questions ?? null;

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        const data = await getSession();

        if (active) {
          setSession(data);
        }
      } catch {
        if (active) {
          setError("Unable to connect to Astrix.");
        }
      } finally {
        if (active) {
          setChecking(false);
        }
      }
    }

    function handleUnauthorized() {
      setSession(null);
      setError(
        "Your session has expired. Please enter again."
      );
    }

    window.addEventListener(
      "astrix:unauthorized",
      handleUnauthorized
    );

    initialize();

    return () => {
      active = false;

      window.removeEventListener(
        "astrix:unauthorized",
        handleUnauthorized
      );
    };
  }, []);

  async function authenticate(action) {
    if (loading) return;

    setLoading(true);
    setError(null);

    try {
      const data = await action();
      setSession(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function signIn(password) {
    await authenticate(() => login(password));
  }

  async function signInAsGuest() {
    await authenticate(loginAsGuest);
  }

  async function refreshSession() {
    try {
      const data = await getSession();
      setSession(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function signOut() {
    if (loading) return;

    setLoading(true);
    setError(null);

    try {
      await logout();
      setSession(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return {
    authenticated,
    role,
    remainingQuestions,
    checking,
    loading,
    error,
    signIn,
    signInAsGuest,
    signOut,
    refreshSession,
  };
}
