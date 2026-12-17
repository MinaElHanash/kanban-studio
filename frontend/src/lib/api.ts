import type { BoardData } from "@/lib/kanban";

export type AuthUser = {
  id: number;
  username: string;
};

export type ChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type ChatResponse = {
  reply: string;
  board: BoardData;
  board_updated: boolean;
};

const parseError = async (response: Response, fallback: string): Promise<string> => {
  try {
    const data = (await response.json()) as { detail?: string };
    if (typeof data.detail === "string" && data.detail) {
      return data.detail;
    }
  } catch {
    // Ignore JSON parse errors and use fallback message
  }
  return fallback;
};

export const fetchCurrentUser = async (): Promise<AuthUser | null> => {
  const response = await fetch("/api/auth/me", {
    method: "GET",
    credentials: "same-origin",
  });
  if (response.status === 401) {
    return null;
  }
  if (!response.ok) {
    throw new Error(await parseError(response, "Unable to verify session."));
  }
  return (await response.json()) as AuthUser;
};

export const loginUser = async (
  username: string,
  password: string
): Promise<AuthUser> => {
  const response = await fetch("/api/auth/login", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) {
    throw new Error(
      await parseError(
        response,
        "Invalid credentials. Use username 'user' and password 'password'."
      )
    );
  }
  return (await response.json()) as AuthUser;
};

export const logoutUser = async (): Promise<void> => {
  await fetch("/api/auth/logout", {
    method: "POST",
    credentials: "same-origin",
  });
};

export const fetchBoard = async (): Promise<BoardData> => {
  const response = await fetch("/api/board", {
    method: "GET",
    credentials: "same-origin",
  });
  if (!response.ok) {
    throw new Error(await parseError(response, "Failed to load board."));
  }
  return (await response.json()) as BoardData;
};

export const saveBoard = async (board: BoardData): Promise<BoardData> => {
  const response = await fetch("/api/board", {
    method: "PUT",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(board),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, "Failed to save board."));
  }
  return (await response.json()) as BoardData;
};

export const sendChatMessage = async (
  message: string,
  history: ChatMessage[]
): Promise<ChatResponse> => {
  const response = await fetch("/api/chat", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history }),
  });
  if (!response.ok) {
    throw new Error(await parseError(response, "Unable to reach AI assistant."));
  }
  return (await response.json()) as ChatResponse;
};
