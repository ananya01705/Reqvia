import { useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Store, ArrowRight, Loader2, LogOut } from "lucide-react";
import { supabase } from "../lib/supabase";
import type { Session } from "@supabase/supabase-js";

const API = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export function AuthGate({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);
  const [needsStore, setNeedsStore] = useState(false);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [storeName, setStoreName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function checkStore(accessToken: string) {
    setLoading(true);
    setError("");

    try {
      const res = await fetch(`${API}/api/requests`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      });

      if (res.status === 403) {
        setNeedsStore(true);
      } else if (res.ok) {
        setNeedsStore(false);
      } else {
        setError("Could not verify store access. Please try again.");
      }
    } catch {
      setError("Could not connect to Reqvia API.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let mounted = true;

    supabase.auth.getSession().then(({ data }) => {
      if (!mounted) return;
      setSession(data.session);

      if (data.session) {
        checkStore(data.session.access_token);
      } else {
        setLoading(false);
      }
    });

    const { data: listener } = supabase.auth.onAuthStateChange(
      (_event, newSession) => {
        if (!mounted) return;
        setSession(newSession);

        if (newSession) {
          checkStore(newSession.access_token);
        } else {
          setNeedsStore(false);
          setLoading(false);
        }
      },
    );

    return () => {
      mounted = false;
      listener.subscription.unsubscribe();
    };
  }, []);

  async function handleAuth(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");

    try {
      if (mode === "signup") {
        const { data, error: authError } = await supabase.auth.signUp({
  email,
  password,
  options: {
    emailRedirectTo: window.location.origin,
  },
});

        if (authError) throw authError;

        if (data.session) {
          setSession(data.session);
          await checkStore(data.session.access_token);
        } else {
          setMessage("Account created. Check your email to confirm your account, then log in.");
        }
      } else {
        const { data, error: authError } =
          await supabase.auth.signInWithPassword({
            email,
            password,
          });

        if (authError) throw authError;

        if (data.session) {
          setSession(data.session);
          await checkStore(data.session.access_token);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleStore(e: FormEvent) {
    e.preventDefault();
    if (!session) return;

    setBusy(true);
    setError("");
    setMessage("");

    try {
      const res = await fetch(`${API}/api/onboarding/store`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${session.access_token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ store_name: storeName }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Store creation failed.");
      }

      setNeedsStore(false);
      setMessage(`Store "${data.store_name}" created successfully.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Store creation failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleLogout() {
    await supabase.auth.signOut();
    setSession(null);
    setNeedsStore(false);
    setError("");
    setMessage("");
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F4EE]">
        <Loader2 className="animate-spin" />
      </div>
    );
  }

  if (!session) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F4EE] p-6">
        <div className="w-full max-w-md rounded-3xl bg-white p-8 shadow-xl border border-[#E7E1D7]">
          <div className="flex items-center gap-3 mb-6">
            <div className="bg-[#17231E] text-white p-3 rounded-xl">
              <Store size={24} />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-[#17231E]">Reqvia</h1>
              <p className="text-sm text-gray-500">Retail demand intelligence</p>
            </div>
          </div>

          <div className="flex rounded-xl bg-gray-100 p-1 mb-6">
            <button
              type="button"
              onClick={() => setMode("login")}
              className={`flex-1 rounded-lg py-2 text-sm font-medium ${
                mode === "login" ? "bg-white shadow" : ""
              }`}
            >
              Login
            </button>
            <button
              type="button"
              onClick={() => setMode("signup")}
              className={`flex-1 rounded-lg py-2 text-sm font-medium ${
                mode === "signup" ? "bg-white shadow" : ""
              }`}
            >
              Sign up
            </button>
          </div>

          <form onSubmit={handleAuth} className="space-y-4">
            <input
              type="email"
              required
              placeholder="Email address"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-gray-200 px-4 py-3"
            />
            <input
              type="password"
              required
              minLength={6}
              placeholder="Password (minimum 6 characters)"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-gray-200 px-4 py-3"
            />

            {error && <p className="text-sm text-red-600">{error}</p>}
            {message && <p className="text-sm text-green-700">{message}</p>}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-xl bg-[#17231E] text-white py-3 font-medium flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {busy ? <Loader2 className="animate-spin" size={18} /> : <ArrowRight size={18} />}
              {mode === "login" ? "Login" : "Create account"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  if (needsStore) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F7F4EE] p-6">
        <div className="w-full max-w-md rounded-3xl bg-white p-8 shadow-xl border border-[#E7E1D7]">
          <div className="bg-[#17231E] text-white p-3 rounded-xl w-fit mb-5">
            <Store size={24} />
          </div>
          <h1 className="text-2xl font-bold text-[#17231E]">Set up your store</h1>
          <p className="text-gray-500 mt-2 mb-6">
            Create your store workspace to start using Reqvia.
          </p>

          <form onSubmit={handleStore} className="space-y-4">
            <input
              required
              minLength={2}
              maxLength={120}
              placeholder="Store name"
              value={storeName}
              onChange={(e) => setStoreName(e.target.value)}
              className="w-full rounded-xl border border-gray-200 px-4 py-3"
            />

            {error && <p className="text-sm text-red-600">{error}</p>}
            {message && <p className="text-sm text-green-700">{message}</p>}

            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-xl bg-[#17231E] text-white py-3 font-medium flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {busy ? <Loader2 className="animate-spin" size={18} /> : <ArrowRight size={18} />}
              Create store
            </button>
          </form>

          <button
            type="button"
            onClick={handleLogout}
            className="mt-4 text-sm text-gray-500 hover:text-gray-800"
          >
            Log out
          </button>
        </div>
      </div>
    );
  }

  return (
    <>
      <div className="flex items-center justify-end gap-3 px-4 py-3 bg-white border-b border-gray-200">
        <span className="text-sm text-gray-600">{session.user.email}</span>
        <button
          type="button"
          onClick={handleLogout}
          className="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-gray-50"
        >
          <LogOut size={16} />
          Logout
        </button>
      </div>
      {error && <div className="p-3 text-sm text-red-600 text-center">{error}</div>}
      {children}
    </>
  );
}
