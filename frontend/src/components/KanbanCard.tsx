import { useState, type FormEvent } from "react";
import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import clsx from "clsx";
import type { Card } from "@/lib/kanban";

type KanbanCardProps = {
  card: Card;
  onEdit: (cardId: string, title: string, details: string) => void;
  onDelete: (cardId: string) => void;
};

export const KanbanCard = ({ card, onEdit, onDelete }: KanbanCardProps) => {
  const [isEditing, setIsEditing] = useState(false);
  const [draftTitle, setDraftTitle] = useState(card.title);
  const [draftDetails, setDraftDetails] = useState(card.details);

  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id: card.id, disabled: isEditing });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  const handleOpenEdit = () => {
    setDraftTitle(card.title);
    setDraftDetails(card.details);
    setIsEditing(true);
  };

  const handleSave = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedTitle = draftTitle.trim();
    if (!trimmedTitle) {
      return;
    }
    onEdit(card.id, trimmedTitle, draftDetails.trim());
    setIsEditing(false);
  };

  const handleCancel = () => {
    setDraftTitle(card.title);
    setDraftDetails(card.details);
    setIsEditing(false);
  };

  return (
    <article
      ref={setNodeRef}
      style={style}
      className={clsx(
        "gold-sheen-card group rounded-[6px] border border-[#c9a55c]/70 border-l-2 border-l-[#8c7340] px-3.5 py-3 text-[#141012]",
        "transition-all duration-200 hover:-translate-y-0.5 hover:border-[#8c7340] hover:border-l-[#4a0e19] hover:shadow-[0_10px_24px_rgba(20,6,8,0.18)]",
        !isEditing && "cursor-grab active:cursor-grabbing",
        isDragging && "opacity-55 ring-1 ring-[#c9a55c]"
      )}
      {...(isEditing ? {} : attributes)}
      {...(isEditing ? {} : listeners)}
      data-testid={`card-${card.id}`}
    >
      {isEditing ? (
        <form
          onSubmit={handleSave}
          className="space-y-2.5"
          onPointerDown={(event) => event.stopPropagation()}
        >
          <input
            value={draftTitle}
            onChange={(event) => setDraftTitle(event.target.value)}
            aria-label="Edit card title"
            placeholder="Card title"
            className="w-full rounded-[5px] border border-[#8c7340]/55 bg-[#fffdf7] px-2.5 py-1.5 font-display text-base font-medium text-[#141012] outline-none transition focus:border-[#4a0e19]"
            required
          />
          <textarea
            value={draftDetails}
            onChange={(event) => setDraftDetails(event.target.value)}
            aria-label="Edit card details"
            placeholder="Details"
            rows={3}
            className="w-full resize-none rounded-[5px] border border-[#8c7340]/55 bg-[#fffdf7] px-2.5 py-1.5 font-body text-sm leading-snug text-[#3a3638] outline-none transition focus:border-[#4a0e19]"
          />
          <div className="flex items-center gap-2 pt-0.5">
            <button
              type="submit"
              className="rounded-[5px] border border-[#c9a55c] bg-[#4a0e19] px-3 py-1 font-caps text-[10px] tracking-[0.24em] uppercase text-[#f3ead8] transition hover:bg-[#300c12]"
            >
              Save
            </button>
            <button
              type="button"
              onClick={handleCancel}
              className="rounded-[5px] border border-[#8c7340]/50 bg-transparent px-3 py-1 font-caps text-[10px] tracking-[0.22em] uppercase text-[#5a6472] transition hover:border-[#141012] hover:text-[#141012]"
            >
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <div className="flex flex-col gap-1.5">
          <div className="flex items-start justify-between gap-2">
            <h4 className="font-display text-[1.12rem] leading-snug font-semibold tracking-[0.01em] text-[#141012]">
              {card.title}
            </h4>
            <div
              className="flex shrink-0 items-center gap-1"
              onPointerDown={(event) => event.stopPropagation()}
            >
              <button
                type="button"
                onClick={handleOpenEdit}
                className="rounded-[4px] border border-transparent px-1.5 py-0.5 font-mono-tech text-[10px] tracking-[0.1em] uppercase text-[#8c7340] transition hover:border-[#c9a55c] hover:bg-[#2c0b11] hover:text-[#e9d49c]"
                aria-label={`Edit ${card.title}`}
              >
                Edit
              </button>
              <button
                type="button"
                onClick={() => onDelete(card.id)}
                className="rounded-[4px] border border-transparent px-1.5 py-0.5 font-mono-tech text-[10px] tracking-[0.1em] uppercase text-[#5a6472] transition hover:border-[#4a0e19]/60 hover:bg-[#4a0e19] hover:text-[#f3ead8]"
                aria-label={`Delete ${card.title}`}
              >
                Remove
              </button>
            </div>
          </div>
          <p className="font-body text-[0.94rem] leading-[1.45] text-[#5a6472]">
            {card.details}
          </p>
        </div>
      )}
    </article>
  );
};
