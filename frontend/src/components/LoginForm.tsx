"use client";

import { useState, type FormEvent } from "react";

type AuthMode = "signin" | "register";

type LoginFormProps = {
  onLogin: (username: string, password: string) => Promise<string | null> | string | null;
  onRegister?: (
    username: string,
    password: string
  ) => Promise<string | null> | string | null;
};

export const LoginForm = ({ onLogin, onRegister }: LoginFormProps) => {
  const [mode, setMode] = useState<AuthMode>("signin");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const isRegister = mode === "register";

  const switchMode = (nextMode: AuthMode) => {
    setMode(nextMode);
    setError(null);
    setConfirmPassword("");
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);

    const trimmedUsername = username.trim();
    if (isRegister) {
      if (password.length < 6) {
        setError("Password must be at least 6 characters.");
        return;
      }
      if (password !== confirmPassword) {
        setError("Passwords do not match.");
        return;
      }
      if (!onRegister) {
        return;
      }
    }

    setIsSubmitting(true);
    try {
      const errorMessage = isRegister
        ? await onRegister!(trimmedUsername, password)
        : await onLogin(trimmedUsername, password);
      if (errorMessage) {
        setError(errorMessage);
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-[#140608] bg-damask px-6 py-12 text-[#f3ead8]">
      <div className="film-grain-overlay" aria-hidden="true" />

      <section className="burgundy-panel relative z-10 w-full max-w-md rounded-[10px] border border-[#c9a55c]/55 p-8 backdrop-blur-md">
        <span className="pointer-events-none absolute left-0 top-0 h-3.5 w-3.5 rounded-tl-[10px] border-l-2 border-t-2 border-[#e9d49c]" />
        <span className="pointer-events-none absolute right-0 top-0 h-3.5 w-3.5 rounded-tr-[10px] border-r-2 border-t-2 border-[#e9d49c]" />
        <span className="pointer-events-none absolute bottom-0 left-0 h-3.5 w-3.5 rounded-bl-[10px] border-b-2 border-l-2 border-[#e9d49c]" />
        <span className="pointer-events-none absolute bottom-0 right-0 h-3.5 w-3.5 rounded-br-[10px] border-b-2 border-r-2 border-[#e9d49c]" />

        <div className="flex flex-col items-center text-center">
          <div
            className="relative flex h-16 w-16 items-center justify-center"
            aria-hidden="true"
          >
            <svg
              viewBox="0 0 80 80"
              className="animate-crest-spin absolute inset-0 h-full w-full text-[#c9a55c]"
            >
              <circle
                cx="40"
                cy="40"
                r="36"
                fill="none"
                stroke="currentColor"
                strokeWidth="0.9"
                strokeDasharray="3 3"
              />
              <circle
                cx="40"
                cy="40"
                r="29"
                fill="none"
                stroke="currentColor"
                strokeWidth="0.6"
              />
              <polygon points="40,6 43,12 37,12" fill="#e9d49c" />
              <polygon points="40,74 43,68 37,68" fill="#e9d49c" />
            </svg>
            <span className="font-caps text-xs tracking-[0.2em] text-[#e9d49c]">
              KS
            </span>
          </div>

          <p className="mt-4 font-caps text-[10px] tracking-[0.42em] uppercase text-[#c9a55c]">
            {isRegister ? "New Ledger Registry" : "Private Folio Access"}
          </p>
          <h1 className="mt-1.5 font-display text-4xl font-light tracking-wide text-[#f3ead8]">
            Kanban <span className="text-gilded italic font-normal">Studio</span>
          </h1>
          <p className="mt-2 font-body text-sm leading-6 text-[#e8dfcf]/75">
            {isRegister
              ? "Register your account to open a private project ledger."
              : "Present your credentials to unlock your project ledger."}
          </p>
        </div>

        {onRegister && (
          <div
            role="tablist"
            aria-label="Authentication mode"
            className="mt-6 grid grid-cols-2 gap-1.5 rounded-[6px] border border-[#c9a55c]/45 bg-[#160508] p-1"
          >
            <button
              type="button"
              role="tab"
              aria-selected={!isRegister}
              onClick={() => switchMode("signin")}
              className={
                !isRegister
                  ? "rounded-[4px] border border-[#c9a55c]/80 bg-[#4a0e19] py-2 font-caps text-[10px] tracking-[0.26em] uppercase text-[#f3ead8] transition"
                  : "rounded-[4px] border border-transparent py-2 font-caps text-[10px] tracking-[0.26em] uppercase text-[#e8dfcf]/70 transition hover:text-[#e9d49c]"
              }
            >
              Sign In
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={isRegister}
              onClick={() => switchMode("register")}
              className={
                isRegister
                  ? "rounded-[4px] border border-[#c9a55c]/80 bg-[#4a0e19] py-2 font-caps text-[10px] tracking-[0.26em] uppercase text-[#f3ead8] transition"
                  : "rounded-[4px] border border-transparent py-2 font-caps text-[10px] tracking-[0.26em] uppercase text-[#e8dfcf]/70 transition hover:text-[#e9d49c]"
              }
            >
              Create Account
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div className="rounded-[7px] border border-[#c9a55c]/55 bg-[#eee4d0] p-5 text-[#141012]">
            <div className="space-y-4">
              <div>
                <label
                  htmlFor="login-username"
                  className="block font-caps text-[10px] tracking-[0.3em] uppercase text-[#4a0e19]"
                >
                  Username
                </label>
                <input
                  id="login-username"
                  name="username"
                  type="text"
                  autoComplete="username"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  placeholder={isRegister ? "Choose a username (3-32 chars)" : "user"}
                  className="mt-1.5 w-full rounded-[5px] border border-[#8c7340]/60 bg-[#fffdf7] px-3 py-2 font-body text-base text-[#141012] placeholder:text-[#5a6472]/60 outline-none transition focus:border-[#4a0e19]"
                  required
                />
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block font-caps text-[10px] tracking-[0.3em] uppercase text-[#4a0e19]"
                >
                  Password
                </label>
                <input
                  id="login-password"
                  name="password"
                  type="password"
                  autoComplete={isRegister ? "new-password" : "current-password"}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder={isRegister ? "At least 6 characters" : "password"}
                  className="mt-1.5 w-full rounded-[5px] border border-[#8c7340]/60 bg-[#fffdf7] px-3 py-2 font-body text-base text-[#141012] placeholder:text-[#5a6472]/60 outline-none transition focus:border-[#4a0e19]"
                  required
                />
              </div>

              {isRegister && (
                <div>
                  <label
                    htmlFor="register-confirm-password"
                    className="block font-caps text-[10px] tracking-[0.3em] uppercase text-[#4a0e19]"
                  >
                    Confirm Password
                  </label>
                  <input
                    id="register-confirm-password"
                    name="confirmPassword"
                    type="password"
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                    placeholder="Re-enter password"
                    className="mt-1.5 w-full rounded-[5px] border border-[#8c7340]/60 bg-[#fffdf7] px-3 py-2 font-body text-base text-[#141012] placeholder:text-[#5a6472]/60 outline-none transition focus:border-[#4a0e19]"
                    required
                  />
                </div>
              )}
            </div>

            {error && (
              <p
                role="alert"
                className="mt-4 rounded-[5px] border border-[#4a0e19]/50 bg-[#4a0e19]/10 px-3 py-2 font-body text-sm text-[#4a0e19]"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="mt-5 w-full rounded-[5px] border border-[#c9a55c] bg-[#4a0e19] px-4 py-2.5 font-caps text-[11px] tracking-[0.32em] uppercase text-[#f3ead8] transition hover:bg-[#300c12] disabled:opacity-60"
            >
              {isSubmitting
                ? isRegister
                  ? "Creating Account..."
                  : "Verifying..."
                : isRegister
                  ? "Create Account"
                  : "Sign In"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
};
