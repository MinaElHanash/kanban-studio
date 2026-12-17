import clsx from "clsx";
import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Card, Column } from "@/lib/kanban";
import { KanbanCard } from "@/components/KanbanCard";
import { NewCardForm } from "@/components/NewCardForm";

const ROMAN_NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"];

type KanbanColumnProps = {
  column: Column;
  index: number;
  cards: Card[];
  onRename: (columnId: string, title: string) => void;
  onAddCard: (columnId: string, title: string, details: string) => void;
  onEditCard: (cardId: string, title: string, details: string) => void;
  onDeleteCard: (columnId: string, cardId: string) => void;
};

export const KanbanColumn = ({
  column,
  index,
  cards,
  onRename,
  onAddCard,
  onEditCard,
  onDeleteCard,
}: KanbanColumnProps) => {
  const { setNodeRef, isOver } = useDroppable({ id: column.id });
  const roman = ROMAN_NUMERALS[index] ?? String(index + 1);

  return (
    <section
      ref={setNodeRef}
      className={clsx(
        "bg-damask-parchment relative flex min-h-[540px] flex-col rounded-[8px] border border-[#c9a55c]/65 shadow-[0_16px_38px_rgba(0,0,0,0.42)] transition-all duration-200",
        isOver
          ? "border-[#e9d49c] ring-2 ring-[#c9a55c]/80"
          : "hover:border-[#e9d49c]/85"
      )}
      data-testid={`column-${column.id}`}
    >
      {/* Crisp filigree gold corner ticks */}
      <span className="pointer-events-none absolute left-0 top-0 h-2.5 w-2.5 rounded-tl-[8px] border-l-2 border-t-2 border-[#e9d49c]" />
      <span className="pointer-events-none absolute right-0 top-0 h-2.5 w-2.5 rounded-tr-[8px] border-r-2 border-t-2 border-[#e9d49c]" />
      <span className="pointer-events-none absolute bottom-0 left-0 h-2.5 w-2.5 rounded-bl-[8px] border-b-2 border-l-2 border-[#8c7340]" />
      <span className="pointer-events-none absolute bottom-0 right-0 h-2.5 w-2.5 rounded-br-[8px] border-b-2 border-r-2 border-[#8c7340]" />

      {/* Deep oxblood engraved column header */}
      <div className="rounded-t-[7px] border-b border-[#c9a55c]/50 bg-gradient-to-b from-[#300c12] to-[#1e070b] px-4 py-3.5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="h-1.5 w-1.5 rotate-45 bg-[#e9d49c]" />
            <span className="font-caps text-[10px] tracking-[0.38em] uppercase text-[#e9d49c]">
              § {roman}
            </span>
          </div>
          <span
            className="inline-flex h-6 min-w-6 items-center justify-center rounded-full border border-[#c9a55c]/70 bg-[#140507] px-2 font-mono-tech text-[10px] text-[#e9d49c]"
            aria-label={`${cards.length} cards`}
          >
            {cards.length}
          </span>
        </div>
        <input
          value={column.title}
          onChange={(event) => onRename(column.id, event.target.value)}
          className="mt-2 w-full border-b border-transparent bg-transparent font-display text-[1.48rem] leading-tight font-medium tracking-wide text-[#f3ead8] outline-none transition focus:border-[#c9a55c]"
          aria-label="Column title"
        />
      </div>

      {/* Aged-parchment folio card stack */}
      <div className="flex flex-1 flex-col p-3.5">
        <div className="flex flex-1 flex-col gap-3">
          <SortableContext items={column.cardIds} strategy={verticalListSortingStrategy}>
            {cards.map((card) => (
              <KanbanCard
                key={card.id}
                card={card}
                onEdit={onEditCard}
                onDelete={(cardId) => onDeleteCard(column.id, cardId)}
              />
            ))}
          </SortableContext>
          {cards.length === 0 && (
            <div className="flex flex-1 items-center justify-center rounded-[6px] border border-dashed border-[#8c7340]/55 bg-[#f3ead8]/55 px-3 py-8 text-center font-caps text-[10px] tracking-[0.3em] uppercase text-[#5a6472]">
              Drop a card here
            </div>
          )}
        </div>
        <NewCardForm
          onAdd={(title, details) => onAddCard(column.id, title, details)}
        />
      </div>
    </section>
  );
};
