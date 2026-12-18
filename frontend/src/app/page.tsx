"use client";

import { useCallback, useEffect, useState } from "react";
import { KanbanBoard } from "@/components/KanbanBoard";
import { LoginForm } from "@/components/LoginForm";
import {
  fetchBoard,
  fetchCurrentUser,
  loginUser,
  logoutUser,
  registerUser,
  saveBoard,
  sendChatMessage,
  type AuthUser,
} from "@/lib/api";
import type { BoardData } from "@/lib/kanban";

export default function Home() {
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [board, setBoard] = useState<BoardData | null>(null);
  const [isInitializing, setIsInitializing] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [syncStatus, setSyncStatus] = useState<"idle" | "saving" | "saved" | "error">(
    "idle"
  );
  const [syncError, setSyncError] = useState<string | null>(null);

  const loadUserBoard = useCallback(async () => {
    setLoadError(null);
    const data = await fetchBoard();
    setBoard(data);
    setSyncStatus("saved");
    setSyncError(null);
  }, []);

  useEffect(() => {
    let active = true;
    const initSession = async () => {
      try {
        const user = await fetchCurrentUser();
        if (!active) {
          return;
        }
        if (user) {
          setCurrentUser(user);
          const data = await fetchBoard();
          if (active) {
            setBoard(data);
            setSyncStatus("saved");
          }
        }
      } catch (err) {
        if (active) {
          setLoadError(err instanceof Error ? err.message : "Failed to initialize session.");
        }
      } finally {
        if (active) {
          setIsInitializing(false);
        }
      }
    };
    void initSession();
    return () => {
      active = false;
    };
  }, []);

  const handleLogin = async (
    username: string,
    password: string
  ): Promise<string | null> => {
    try {
      const user = await loginUser(username, password);
      setCurrentUser(user);
      await loadUserBoard();
      return null;
    } catch (err) {
      return err instanceof Error ? err.message : "Unable to sign in.";
    }
  };

  const handleRegister = async (
    username: string,
    password: string
  ): Promise<string | null> => {
    try {
      const user = await registerUser(username, password);
      setCurrentUser(user);
      await loadUserBoard();
      return null;
    } catch (err) {
      return err instanceof Error ? err.message : "Unable to create account.";
    }
  };

  const handleLogout = async () => {
    await logoutUser();
    setCurrentUser(null);
    setBoard(null);
    setSyncStatus("idle");
    setSyncError(null);
  };

  const handlePersistBoard = useCallback(async (nextBoard: BoardData) => {
    setSyncStatus("saving");
    setSyncError(null);
    try {
      await saveBoard(nextBoard);
      setSyncStatus("saved");
    } catch (err) {
      setSyncStatus("error");
      setSyncError(err instanceof Error ? err.message : "Failed to save changes.");
    }
  }, []);

  const handleAiBoardSync = useCallback((nextBoard: BoardData) => {
    setBoard(nextBoard);
    setSyncStatus("saved");
    setSyncError(null);
  }, []);

  if (isInitializing) {
    return (
      <div className="relative flex min-h-screen items-center justify-center bg-[#140608] bg-damask text-[#f3ead8]">
        <div className="burgundy-panel rounded-[8px] border border-[#c9a55c]/45 px-7 py-5 text-center">
          <p className="font-caps text-[10px] tracking-[0.4em] uppercase text-[#c9a55c]">
            Unlocking Ledger
          </p>
          <p className="mt-2 font-body text-sm text-[#e8dfcf]/80">
            Verifying session...
          </p>
        </div>
      </div>
    );
  }

  if (!currentUser) {
    return <LoginForm onLogin={handleLogin} onRegister={handleRegister} />;
  }

  if (!board) {
    return (
      <div className="relative flex min-h-screen items-center justify-center bg-[#140608] bg-damask text-[#f3ead8]">
        <div className="burgundy-panel rounded-[8px] border border-[#c9a55c]/45 px-7 py-5 text-center">
          <p className="font-caps text-[10px] tracking-[0.4em] uppercase text-[#c9a55c]">
            {loadError ? "Ledger Error" : "Loading Ledger"}
          </p>
          <p className="mt-2 font-body text-sm text-[#e8dfcf]/80">
            {loadError ?? "Retrieving saved board..."}
          </p>
        </div>
      </div>
    );
  }

  return (
    <KanbanBoard
      initialBoard={board}
      username={currentUser.username}
      onPersistBoard={handlePersistBoard}
      onSendChat={sendChatMessage}
      onAiBoardSync={handleAiBoardSync}
      syncStatus={syncStatus}
      syncError={syncError}
      onLogout={handleLogout}
    />
  );
}
