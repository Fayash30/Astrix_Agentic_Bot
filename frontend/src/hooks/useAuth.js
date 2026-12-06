
import { useEffect, useState } from "react";

import {
  login,
  logout,
  getSession,
} from "../services/api";


export default function useAuth() {

  const [authenticated, setAuthenticated] =
    useState(false);

  const [checking, setChecking] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);


  useEffect(() => {

    let active = true;

    async function initialize() {
      try {
        const data = await getSession();

        if (active) {
          setAuthenticated(
            data.authenticated === true
          );
        }

      } catch {
        if (active) {
          setError(
            "Unable to connect to Astrix."
          );
        }

      } finally {
        if (active) {
          setChecking(false);
        }
      }
    }

    function handleUnauthorized() {
      setAuthenticated(false);
      setError(
        "Your session has expired. Please sign in again."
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


  async function signIn(password) {

    if (loading) return;

    setLoading(true);
    setError(null);

    try {
      const data = await login(password);

      setAuthenticated(
        data.authenticated === true
      );

    } catch (err) {
      setError(err.message);

    } finally {
      setLoading(false);
    }
  }


  async function signOut() {

    if (loading) return;

    setLoading(true);
    setError(null);

    try {
      await logout();

      setAuthenticated(false);

    } catch (err) {
      setError(err.message);

    } finally {
      setLoading(false);
    }
  }


  return {
    authenticated,
    checking,
    loading,
    error,
    signIn,
    signOut,
  };
}
