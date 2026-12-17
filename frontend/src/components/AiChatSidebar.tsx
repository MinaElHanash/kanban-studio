"use client";

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { ChatMessage, ChatResponse } from "@/lib/api";
import type { BoardData } from "@/lib/kanban";

type UiChatEntry = ChatMessage & {
  id: string;
  boardUpdated?: boolean;
};

type AiChatSidebarProps = {
  isOpen: boolean;
  onClose: () => void;
  onSendMessage: (message: string, history: ChatMessage[]) => Promise<ChatResponse>;
  onBoardUpdated: (board: BoardData) => void;
};

export const AiChatSidebar = ({
  isOpen,
  onClose,
  onSendMessage,
  onBoardUpdated,
}: AiChatSidebarProps) => {
  const [messages, setMessages] = useState<UiChatEntry[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (isOpen && endRef.current && typeof endRef.current.scrollIntoView === "function") {
      endRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [isOpen, messages, isSending]);

  if (!isOpen) {
    return null;
  }

  const submitMessage = async () => {
    const trimmed = input.trim();
    if (!trimmed || isSending) {
      return;
    }

    const history: ChatMessage[] = messages.map(({ role, content }) => ({
      role,
      content,
    }));

    const userEntry: UiChatEntry = {
      id: `user-${Date.now()}-${messages.length}`,
      role: "user",
      content: trimmed,
    };

    setMessages((prev) => [...prev, userEntry]);
    setInput("");
    setError(null);
    setIsSending(true);

    try {
      const response = await onSendMessage(trimmed, history);
      const assistantEntry: UiChatEntry = {
        id: `assistant-${Date.now()}-${messages.length + 1}`,
        role: "assistant",
        content: response.reply,
        boardUpdated: response.board_updated,
      };
      setMessages((prev) => [...prev, assistantEntry]);
      if (response.board_updated) {
        onBoardUpdated(response.board);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to reach AI assistant."
      );
    } finally {
      setIsSending(false);
    }
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void submitMessage();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitMessage();
    }
  };

  return (
    <aside
      aria-label="AI Assistant Sidebar"
      data-testid="ai-chat-sidebar"
      className="burgundy-panel fixed inset-y-0 right-0 z-30 flex w-full max-w-md flex-col border-l border-[#c9a55c]/55 text-[#f3ead8] shadow-[-16px_0_48px_rgba(8,2,3,0.75)] backdrop-blur-md"
    >
      {/* Filigree gold corner accents */}
      <span className="pointer-events-none absolute left-0 top-0 h-3.5 w-3.5 border-l-2 border-t-2 border-[#e9d49c]" />
      <span className="pointer-events-none absolute bottom-0 left-0 h-3.5 w-3.5 border-b-2 border-l-2 border-[#c9a55c]" />

      {/* Sidebar Header */}
      <div className="border-b border-[#c9a55c]/45 bg-gradient-to-b from-[#2c0b11] to-[#1e070b] px-5 py-4">
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="font-caps text-[10px] tracking-[0.38em] uppercase text-[#c9a55c]">
              Counsel · AI Ledger Desk
            </p>
            <h2 className="mt-1 font-display text-2xl font-light tracking-wide text-[#f3ead8]">
              Project <span className="text-gilded italic font-normal">Assistant</span>
            </h2>
          </div>
          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setMessages([]);
                  setError(null);
                }}
                disabled={isSending}
                className="rounded-[4px] border border-[#8c7340]/60 bg-[#160508] px-2.5 py-1 font-caps text-[9px] tracking-[0.24em] uppercase text-[#e8dfcf]/80 transition hover:border-[#c9a55c] hover:text-[#e9d49c] disabled:opacity-50"
              >
                Clear
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Close AI Assistant"
              className="rounded-[4px] border border-[#c9a55c]/65 bg-[#3a0b14] px-2.5 py-1 font-caps text-[9px] tracking-[0.24em] uppercase text-[#f3ead8] transition hover:border-[#e9d49c] hover:bg-[#52111d]"
            >
              Close
            </button>
          </div>
        </div>
        <p className="mt-2 font-body text-sm leading-snug text-[#e8dfcf]/75">
          Ask about your board or instruct changes to cards and column titles.
        </p>
      </div>

      {/* Message Thread */}
      <div className="flex-1 space-y-3.5 overflow-y-auto px-5 py-4">
        {messages.length === 0 ? (
          <div className="rounded-[6px] border border-[#c9a55c]/35 bg-[#160508]/80 px-4 py-4">
            <p className="font-caps text-[10px] tracking-[0.32em] uppercase text-[#c9a55c]">
              Ready for Instructions
            </p>
            <p className="mt-2 font-body text-sm leading-6 text-[#e8dfcf]/80">
              Try asking for a status summary, creating new cards, editing details,
              moving cards across stages, deleting completed items, or renaming columns.
            </p>
          </div>
        ) : (
          messages.map((entry) => (
            <div
              key={entry.id}
              data-testid={`chat-message-${entry.role}`}
              className={
                entry.role === "user"
                  ? "ml-6 rounded-[6px] border border-[#c9a55c]/55 bg-[#2c0b11] px-4 py-3 text-[#f3ead8]"
                  : "mr-4 rounded-[6px] border border-[#c9a55c]/70 border-l-2 border-l-[#8c7340] bg-[#eee4d0] px-4 py-3 text-[#141012]"
              }
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={
                    entry.role === "user"
                      ? "font-caps text-[9px] tracking-[0.3em] uppercase text-[#e9d49c]"
                      : "font-caps text-[9px] tracking-[0.3em] uppercase text-[#4a0e19]"
                  }
                >
                  {entry.role === "user" ? "You" : "Assistant"}
                </span>
                {entry.boardUpdated && (
                  <span
                    data-testid="board-updated-badge"
                    className="rounded-[4px] border border-[#c9a55c] bg-[#1e070b] px-2 py-0.5 font-mono-tech text-[9px] tracking-[0.14em] uppercase text-[#e9d49c]"
                  >
                    Board Updated
                  </span>
                )}
              </div>
              <p
                className={
                  entry.role === "user"
                    ? "mt-1.5 whitespace-pre-wrap font-body text-[0.96rem] leading-6 text-[#f3ead8]"
                    : "mt-1.5 whitespace-pre-wrap font-body text-[0.96rem] leading-6 text-[#141012]"
                }
              >
                {entry.content}
              </p>
            </div>
          ))
        )}

        {isSending && (
          <div
            data-testid="ai-chat-loading"
            className="mr-4 rounded-[6px] border border-[#c9a55c]/45 bg-[#160508]/90 px-4 py-3"
          >
            <p className="font-mono-tech text-xs tracking-[0.12em] uppercase text-[#e9d49c]">
              Consulting ledger...
            </p>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-[6px] border border-[#c9a55c]/65 bg-[#3a0b14] px-4 py-3 font-body text-sm text-[#f3ead8]"
          >
            {error}
          </div>
        )}

        <div ref={endRef} />
      </div>

      {/* Prompt Input Form */}
      <form
        onSubmit={handleSubmit}
        className="border-t border-[#c9a55c]/45 bg-[#160508]/95 px-5 py-4"
      >
        <label
          htmlFor="ai-chat-input"
          className="block font-caps text-[10px] tracking-[0.3em] uppercase text-[#c9a55c]"
        >
          Instruction
        </label>
        <textarea
          id="ai-chat-input"
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={handleKeyDown}
          rows={3}
          disabled={isSending}
          placeholder="Ask about the board or request edits..."
          className="mt-2 w-full resize-none rounded-[5px] border border-[#8c7340]/70 bg-[#fcf8f0] px-3 py-2 font-body text-base text-[#141012] placeholder:text-[#5a6472]/70 outline-none transition focus:border-[#c9a55c] disabled:opacity-60"
        />
        <div className="mt-3 flex items-center justify-between gap-3">
          <span className="font-mono-tech text-[10px] text-[#e8dfcf]/60">
            Session history only
          </span>
          <button
            type="submit"
            disabled={isSending || !input.trim()}
            className="rounded-[5px] border border-[#c9a55c] bg-[#4a0e19] px-4 py-2 font-caps text-[10px] tracking-[0.28em] uppercase text-[#f3ead8] transition hover:border-[#e9d49c] hover:bg-[#5e1421] disabled:opacity-50"
          >
            {isSending ? "Sending..." : "Send"}
          </button>
        </div>
      </form>
    </aside>
  );
};
