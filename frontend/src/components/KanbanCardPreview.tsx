import type { Card } from "@/lib/kanban";

type KanbanCardPreviewProps = {
  card: Card;
};

export const KanbanCardPreview = ({ card }: KanbanCardPreviewProps) => (
  <article className="gold-sheen-card rounded-[6px] border border-[#e9d49c] border-l-2 border-l-[#4a0e19] px-3.5 py-3 text-[#141012] shadow-[0_18px_36px_rgba(0,0,0,0.45)]">
    <h4 className="font-display text-[1.12rem] leading-snug font-semibold text-[#141012]">
      {card.title}
    </h4>
    <p className="mt-1.5 font-body text-[0.94rem] leading-[1.45] text-[#5a6472]">
      {card.details}
    </p>
  </article>
);
