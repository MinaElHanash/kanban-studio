"use client";

import { useState } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";

const DEMO_USERNAME = "user";
const DEMO_PASSWORD = "password";

export default function Home() {
  const [signedInUser, setSignedInUser] = useState<string | null>(null);

  const handleLogin = (username: string, password: string): string | null => {
    if (username === DEMO_USERNAME && password === DEMO_PASSWORD) {
      setSignedInUser(username);
      return null;
    }
    return "Invalid credentials. Use username 'user' and password 'password'.";
  };

  const handleLogout = () => {
    setSignedInUser(null);
  };

  if (!signedInUser) {
    return <LoginForm onLogin={handleLogin} />;
  }

  return <KanbanBoard username={signedInUser} onLogout={handleLogout} />;
}
