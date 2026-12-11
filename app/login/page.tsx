"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";

/** Password gate for the wine cellar. One shared password (WINE_APP_PASSWORD);
 *  no accounts. On success the server sets the auth cookie and the app opens. */
function LoginForm() {
  const params = useSearchParams();
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const next = params.get("next") || "/";
  const setup = params.get("setup");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const r = await fetch("/api/auth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password }),
    });
    setBusy(false);
    if (r.ok) {
      window.location.href = next;
    } else if (r.status === 503) {
      setError("The app is not set up yet — the password has not been set on the server.");
    } else {
      setError("Wrong password — try again.");
    }
  }

  return (
    <main
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "#171014",
        color: "#f3e9d2",
        fontFamily: "Georgia, 'Times New Roman', serif",
        padding: 20,
      }}
    >
      <form
        onSubmit={submit}
        style={{
          width: "100%",
          maxWidth: 360,
          background: "#241a20",
          border: "1px solid #4a3530",
          borderRadius: 16,
          padding: 28,
          boxSizing: "border-box",
        }}
      >
        <div style={{ fontSize: 40, textAlign: "center" }}>🍷</div>
        <h1 style={{ textAlign: "center", margin: "8px 0 4px", fontSize: 26 }}>
          Wine Cellar
        </h1>
        <p style={{ textAlign: "center", color: "#c9b8a3", margin: "0 0 20px" }}>
          Enter the cellar password to open your wines.
        </p>
        {setup && (
          <p style={{ color: "#e8b34b", fontSize: 14 }}>
            The server has no password set yet. Add WINE_APP_PASSWORD in the
            Vercel dashboard, redeploy, and come back here.
          </p>
        )}
        <label style={{ display: "block", fontSize: 14, marginBottom: 6 }}>Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoFocus
          autoComplete="current-password"
          style={{
            width: "100%",
            boxSizing: "border-box",
            padding: "12px 14px",
            fontSize: 16,
            borderRadius: 10,
            border: "1px solid #6b4f3a",
            background: "#171014",
            color: "#f3e9d2",
            marginBottom: 12,
          }}
        />
        {error && <p style={{ color: "#e88", margin: "0 0 12px" }}>{error}</p>}
        <button
          type="submit"
          disabled={busy || !password}
          style={{
            width: "100%",
            padding: "12px",
            fontSize: 16,
            borderRadius: 10,
            border: "none",
            background: "#c9a227",
            color: "#171014",
            fontWeight: 700,
            cursor: busy || !password ? "default" : "pointer",
            opacity: busy || !password ? 0.6 : 1,
          }}
        >
          {busy ? "Opening…" : "Open the cellar"}
        </button>
      </form>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense>
      <LoginForm />
    </Suspense>
  );
}
