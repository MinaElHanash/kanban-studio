"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  DndContext,
  DragOverlay,
  PointerSensor,
  useSensor,
  useSensors,
  closestCorners,
  pointerWithin,
  type CollisionDetection,
  type DragEndEvent,
  type DragOverEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { AiChatSidebar } from "@/components/AiChatSidebar";
import { KanbanColumn } from "@/components/KanbanColumn";
import { KanbanCardPreview } from "@/components/KanbanCardPreview";
import { sendChatMessage, type ChatMessage, type ChatResponse } from "@/lib/api";
import { createId, initialData, moveCard, type BoardData } from "@/lib/kanban";

const ROMAN_NUMERALS = ["I", "II", "III", "IV", "V"];

type KanbanBoardProps = {
  initialBoard?: BoardData;
  username?: string;
  onPersistBoard?: (board: BoardData) => Promise<void> | void;
  onSendChat?: (message: string, history: ChatMessage[]) => Promise<ChatResponse>;
  onAiBoardSync?: (board: BoardData) => void;
  syncStatus?: "idle" | "saving" | "saved" | "error";
  syncError?: string | null;
  onLogout?: () => void;
};

export const KanbanBoard = ({
  initialBoard,
  username,
  onPersistBoard,
  onSendChat,
  onAiBoardSync,
  syncStatus = "idle",
  syncError = null,
  onLogout,
}: KanbanBoardProps) => {
  const [board, setBoard] = useState<BoardData>(() => initialBoard ?? initialData);
  const [activeCardId, setActiveCardId] = useState<string | null>(null);
  const [isChatOpen, setIsChatOpen] = useState(false);
  const boardRef = useRef<BoardData>(board);
  const dragMovedRef = useRef(false);
  const renameTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    boardRef.current = board;
  }, [board]);

  useEffect(() => {
    return () => {
      if (renameTimerRef.current) {
        clearTimeout(renameTimerRef.current);
      }
    };
  }, []);

  const persistNow = useCallback(
    (nextBoard: BoardData) => {
      if (renameTimerRef.current) {
        clearTimeout(renameTimerRef.current);
        renameTimerRef.current = null;
      }
      if (onPersistBoard) {
        void onPersistBoard(nextBoard);
      }
    },
    [onPersistBoard]
  );

  const persistDebounced = useCallback(
    (nextBoard: BoardData) => {
      if (!onPersistBoard) {
        return;
      }
      if (renameTimerRef.current) {
        clearTimeout(renameTimerRef.current);
      }
      renameTimerRef.current = setTimeout(() => {
        renameTimerRef.current = null;
        void onPersistBoard(nextBoard);
      }, 300);
    },
    [onPersistBoard]
  );

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: { distance: 6 },
    })
  );

  const cardsById = useMemo(() => board.cards, [board.cards]);
  const totalCards = useMemo(() => Object.keys(board.cards).length, [board.cards]);
  const columnIdSet = useMemo(
    () => new Set(board.columns.map((column) => column.id)),
    [board.columns]
  );

  const collisionDetection: CollisionDetection = useCallback(
    (args) => {
      const pointerCollisions = pointerWithin(args);
      if (pointerCollisions.length > 0) {
        const cardHit = pointerCollisions.find(
          (collision) => !columnIdSet.has(String(collision.id))
        );
        return cardHit ? [cardHit] : [pointerCollisions[0]];
      }
      return closestCorners(args);
    },
    [columnIdSet]
  );

  const isBelowOverMidpoint = (event: DragOverEvent | DragEndEvent): boolean => {
    const { active, over } = event;
    if (!over) {
      return false;
    }
    const activeRect = active.rect.current.translated ?? active.rect.current.initial;
    if (!activeRect) {
      return false;
    }
    const activeCenterY = activeRect.top + activeRect.height / 2;
    const overMidY = over.rect.top + over.rect.height / 2;
    return activeCenterY > overMidY;
  };

  const handleDragStart = (event: DragStartEvent) => {
    setActiveCardId(event.active.id as string);
    dragMovedRef.current = false;
  };

  const handleDragOver = (event: DragOverEvent) => {
    const { active, over } = event;
    if (!over || active.id === over.id) {
      return;
    }

    const activeId = String(active.id);
    const overId = String(over.id);

    const prev = boardRef.current;
    const activeCol = prev.columns.find((col) => col.cardIds.includes(activeId));
    const overCol = prev.columns.find(
      (col) => col.id === overId || col.cardIds.includes(overId)
    );

    if (!activeCol || !overCol || activeCol.id === overCol.id) {
      return;
    }

    const insertAfter = !columnIdSet.has(overId) && isBelowOverMidpoint(event);
    const nextColumns = moveCard(prev.columns, activeId, overId, insertAfter);
    if (nextColumns !== prev.columns) {
      const nextBoard: BoardData = { ...prev, columns: nextColumns };
      dragMovedRef.current = true;
      boardRef.current = nextBoard;
      setBoard(nextBoard);
    }
  };

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveCardId(null);

    const prev = boardRef.current;
    let nextBoard = prev;
    let changed = dragMovedRef.current;
    dragMovedRef.current = false;

    if (over && active.id !== over.id) {
      const activeId = String(active.id);
      const overId = String(over.id);
      const insertAfter = !columnIdSet.has(overId) && isBelowOverMidpoint(event);
      const nextColumns = moveCard(prev.columns, activeId, overId, insertAfter);
      if (nextColumns !== prev.columns) {
        nextBoard = { ...prev, columns: nextColumns };
        boardRef.current = nextBoard;
        setBoard(nextBoard);
        changed = true;
      }
    }

    if (changed) {
      persistNow(nextBoard);
    }
  };

  const handleRenameColumn = (columnId: string, title: string) => {
    const prev = boardRef.current;
    const nextBoard: BoardData = {
      ...prev,
      columns: prev.columns.map((column) =>
        column.id === columnId ? { ...column, title } : column
      ),
    };
    boardRef.current = nextBoard;
    setBoard(nextBoard);
    persistDebounced(nextBoard);
  };

  const handleAddCard = (columnId: string, title: string, details: string) => {
    const id = createId("card");
    const prev = boardRef.current;
    const nextBoard: BoardData = {
      ...prev,
      cards: {
        ...prev.cards,
        [id]: { id, title, details: details || "No details yet." },
      },
      columns: prev.columns.map((column) =>
        column.id === columnId
          ? { ...column, cardIds: [...column.cardIds, id] }
          : column
      ),
    };
    boardRef.current = nextBoard;
    setBoard(nextBoard);
    persistNow(nextBoard);
  };

  const handleEditCard = (cardId: string, title: string, details: string) => {
    const prev = boardRef.current;
    const existing = prev.cards[cardId];
    if (!existing) {
      return;
    }
    const nextBoard: BoardData = {
      ...prev,
      cards: {
        ...prev.cards,
        [cardId]: {
          ...existing,
          title,
          details: details || "No details yet.",
        },
      },
    };
    boardRef.current = nextBoard;
    setBoard(nextBoard);
    persistNow(nextBoard);
  };

  const handleDeleteCard = (columnId: string, cardId: string) => {
    const prev = boardRef.current;
    const nextBoard: BoardData = {
      ...prev,
      cards: Object.fromEntries(
        Object.entries(prev.cards).filter(([id]) => id !== cardId)
      ),
      columns: prev.columns.map((column) =>
        column.id === columnId
          ? {
              ...column,
              cardIds: column.cardIds.filter((id) => id !== cardId),
            }
          : column
      ),
    };
    boardRef.current = nextBoard;
    setBoard(nextBoard);
    persistNow(nextBoard);
  };

  const handleAiBoardUpdated = useCallback(
    (updatedBoard: BoardData) => {
      if (renameTimerRef.current) {
        clearTimeout(renameTimerRef.current);
        renameTimerRef.current = null;
      }
      boardRef.current = updatedBoard;
      setBoard(updatedBoard);
      onAiBoardSync?.(updatedBoard);
    },
    [onAiBoardSync]
  );

  const activeCard = activeCardId ? cardsById[activeCardId] : null;
  const syncLabel =
    syncStatus === "saving"
      ? "SAVING"
      : syncStatus === "saved"
        ? "SAVED"
        : syncStatus === "error"
          ? "SYNC ERROR"
          : null;

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-[#140608] bg-damask text-[#f3ead8]">
      <div className="film-grain-overlay" aria-hidden="true" />

      <main className="relative z-10 mx-auto flex min-h-screen max-w-[1540px] flex-col gap-7 px-6 pb-16 pt-7">
        {/* Modern Neo-Victorian Masthead */}
        <header className="burgundy-panel relative rounded-[10px] border border-[#c9a55c]/50 px-7 py-6 backdrop-blur-md">
          <span className="pointer-events-none absolute left-0 top-0 h-3.5 w-3.5 rounded-tl-[10px] border-l-2 border-t-2 border-[#e9d49c]" />
          <span className="pointer-events-none absolute right-0 top-0 h-3.5 w-3.5 rounded-tr-[10px] border-r-2 border-t-2 border-[#e9d49c]" />
          <span className="pointer-events-none absolute bottom-0 left-0 h-3.5 w-3.5 rounded-bl-[10px] border-b-2 border-l-2 border-[#e9d49c]" />
          <span className="pointer-events-none absolute bottom-0 right-0 h-3.5 w-3.5 rounded-br-[10px] border-b-2 border-r-2 border-[#e9d49c]" />

          <div className="flex flex-wrap items-center justify-between gap-6">
            <div className="flex items-center gap-5">
              {/* Rotating circular monogram crest */}
              <div
                className="relative hidden h-16 w-16 shrink-0 items-center justify-center sm:flex"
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

              <div>
                <p className="font-caps text-[10px] tracking-[0.42em] uppercase text-[#c9a55c]">
                  Folio I · Victorian Silicon Ledger
                </p>
                <h1 className="mt-1 font-display text-4xl font-light tracking-wide text-[#f3ead8] sm:text-5xl">
                  Kanban <span className="text-gilded italic font-normal">Studio</span>
                </h1>
                <p className="mt-1.5 max-w-2xl font-body text-[0.98rem] leading-6 text-[#e8dfcf]/75">
                  Precision work across five engraved stages. Rename columns, glide
                  cards between ledgers, and refine entries in place.
                </p>
              </div>
            </div>

            {/* Silicon-datasheet telemetry block and session controls */}
            <div className="flex flex-wrap items-center gap-3">
              <div className="rounded-[6px] border border-[#c9a55c]/45 bg-[#160508]/90 px-5 py-3.5 shadow-[inset_0_1px_0_rgba(233,212,156,0.12)]">
                <div className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#c9a55c] shadow-[0_0_8px_#e9d49c]" />
                  <p className="font-caps text-[10px] tracking-[0.35em] uppercase text-[#c9a55c]">
                    Ledger Telemetry
                  </p>
                </div>
                <div className="mt-1.5 flex items-baseline gap-4 font-mono-tech text-xs text-[#e8dfcf]">
                  <span>STAGES // {String(board.columns.length).padStart(2, "0")}</span>
                  <span className="text-[#8c7340]">|</span>
                  <span>CARDS // {String(totalCards).padStart(2, "0")}</span>
                  {syncLabel && (
                    <>
                      <span className="text-[#8c7340]">|</span>
                      <span
                        data-testid="sync-status"
                        className={
                          syncStatus === "error"
                            ? "text-[#f2a6b3]"
                            : "text-[#e9d49c]"
                        }
                      >
                        {syncLabel}
                      </span>
                    </>
                  )}
                </div>
              </div>
              <button
                type="button"
                onClick={() => setIsChatOpen((prev) => !prev)}
                aria-expanded={isChatOpen}
                data-testid="toggle-ai-sidebar"
                className="flex items-center gap-2 rounded-[6px] border border-[#e9d49c] bg-[#4a0e19] px-4 py-3.5 font-caps text-[10px] tracking-[0.28em] uppercase text-[#f3ead8] shadow-[inset_0_1px_0_rgba(233,212,156,0.25)] transition hover:bg-[#5e1421]"
              >
                <span className="h-1.5 w-1.5 rounded-full bg-[#e9d49c] shadow-[0_0_8px_#e9d49c]" />
                {isChatOpen ? "Close AI" : "AI Assistant"}
              </button>
              {onLogout && (
                <div className="flex items-center gap-3 rounded-[6px] border border-[#c9a55c]/45 bg-[#160508]/90 px-4 py-3.5">
                  {username && (
                    <span className="font-mono-tech text-xs text-[#c9a55c]">
                      {username}
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={onLogout}
                    className="rounded-[4px] border border-[#c9a55c]/70 bg-[#3a0b14] px-3 py-1.5 font-caps text-[10px] tracking-[0.26em] uppercase text-[#f3ead8] transition hover:border-[#e9d49c] hover:bg-[#52111d]"
                  >
                    Log out
                  </button>
                </div>
              )}
            </div>
          </div>

          {syncError && (
            <p
              role="status"
              className="mt-4 rounded-[5px] border border-[#c9a55c]/60 bg-[#3a0b14] px-3.5 py-2 font-body text-sm text-[#f3ead8]"
            >
              {syncError}
            </p>
          )}

          {/* Animated golden PCB circuit trace divider */}
          <div className="my-4 overflow-hidden" aria-hidden="true">
            <svg viewBox="0 0 1200 18" className="h-4 w-full">
              <path
                d="M0 9 H360 L374 3 H640 L654 15 H890 L904 9 H1200"
                fill="none"
                stroke="#8c7340"
                strokeOpacity="0.4"
                strokeWidth="1"
              />
              <path
                d="M0 9 H360 L374 3 H640 L654 15 H890 L904 9 H1200"
                fill="none"
                stroke="#e9d49c"
                strokeWidth="1.5"
                className="pcb-pulse-line"
              />
              <circle cx="360" cy="9" r="2.2" fill="#c9a55c" />
              <circle cx="640" cy="3" r="2.2" fill="#c9a55c" />
              <circle cx="890" cy="15" r="2.2" fill="#c9a55c" />
            </svg>
          </div>

          {/* Engraved column index bar */}
          <div className="flex flex-wrap items-center gap-2">
            {board.columns.map((column, idx) => (
              <div
                key={column.id}
                className="flex items-center gap-2 rounded-[4px] border border-[#c9a55c]/40 bg-[#160508]/85 px-3 py-1.5 font-caps text-[10px] tracking-[0.26em] uppercase text-[#e8dfcf]/95 transition hover:border-[#e9d49c]"
              >
                <span className="text-[#c9a55c]">
                  § {ROMAN_NUMERALS[idx] ?? idx + 1}
                </span>
                <span>{column.title}</span>
              </div>
            ))}
          </div>
        </header>

        {/* Five-Column Folio Spread */}
        <DndContext
          sensors={sensors}
          collisionDetection={collisionDetection}
          onDragStart={handleDragStart}
          onDragOver={handleDragOver}
          onDragEnd={handleDragEnd}
        >
          <section className="grid gap-4 lg:grid-cols-5">
            {board.columns.map((column, idx) => (
              <KanbanColumn
                key={column.id}
                column={column}
                index={idx}
                cards={column.cardIds
                  .map((cardId) => board.cards[cardId])
                  .filter(Boolean)}
                onRename={handleRenameColumn}
                onAddCard={handleAddCard}
                onEditCard={handleEditCard}
                onDeleteCard={handleDeleteCard}
              />
            ))}
          </section>
          <DragOverlay>
            {activeCard ? (
              <div className="w-[260px]">
                <KanbanCardPreview card={activeCard} />
              </div>
            ) : null}
          </DragOverlay>
        </DndContext>
      </main>

      {!isChatOpen && (
        <button
          type="button"
          onClick={() => setIsChatOpen(true)}
          data-testid="floating-ai-toggle"
          aria-label="Open AI Chat"
          className="fixed bottom-6 right-6 z-40 flex items-center gap-2.5 rounded-[7px] border border-[#e9d49c] bg-gradient-to-b from-[#4a0e19] to-[#2c0b11] px-4 py-3 font-caps text-[10px] tracking-[0.3em] uppercase text-[#f3ead8] shadow-[0_12px_32px_rgba(8,2,3,0.75)] transition hover:from-[#5e1421] hover:to-[#3a0b14]"
        >
          <span className="h-2 w-2 rounded-full bg-[#e9d49c] shadow-[0_0_8px_#e9d49c]" />
          AI Chat
        </button>
      )}

      <AiChatSidebar
        isOpen={isChatOpen}
        onClose={() => setIsChatOpen(false)}
        onSendMessage={onSendChat ?? sendChatMessage}
        onBoardUpdated={handleAiBoardUpdated}
      />
    </div>
  );
};
