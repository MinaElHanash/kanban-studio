import { useState, type FormEvent } from "react";

const initialFormState = { title: "", details: "" };

type NewCardFormProps = {
  onAdd: (title: string, details: string) => void;
};

export const NewCardForm = ({ onAdd }: NewCardFormProps) => {
  const [isOpen, setIsOpen] = useState(false);
  const [formState, setFormState] = useState(initialFormState);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!formState.title.trim()) {
      return;
    }
    onAdd(formState.title.trim(), formState.details.trim());
    setFormState(initialFormState);
    setIsOpen(false);
  };

  return (
    <div className="mt-4 border-t border-[#8c7340]/30 pt-3">
      {isOpen ? (
        <form onSubmit={handleSubmit} className="space-y-2.5">
          <input
            value={formState.title}
            onChange={(event) =>
              setFormState((prev) => ({ ...prev, title: event.target.value }))
            }
            placeholder="Card title"
            className="w-full rounded-[5px] border border-[#8c7340]/55 bg-[#fffdf7] px-3 py-2 font-display text-base font-medium text-[#141012] placeholder:text-[#5a6472]/70 outline-none transition focus:border-[#4a0e19]"
            required
          />
          <textarea
            value={formState.details}
            onChange={(event) =>
              setFormState((prev) => ({ ...prev, details: event.target.value }))
            }
            placeholder="Details"
            rows={3}
            className="w-full resize-none rounded-[5px] border border-[#8c7340]/55 bg-[#fffdf7] px-3 py-2 font-body text-sm text-[#3a3638] placeholder:text-[#5a6472]/70 outline-none transition focus:border-[#4a0e19]"
          />
          <div className="flex items-center gap-2">
            <button
              type="submit"
              className="rounded-[5px] border border-[#c9a55c] bg-[#4a0e19] px-3.5 py-1.5 font-caps text-[10px] tracking-[0.26em] uppercase text-[#f3ead8] transition hover:bg-[#300c12]"
            >
              Add card
            </button>
            <button
              type="button"
              onClick={() => {
                setIsOpen(false);
                setFormState(initialFormState);
              }}
              className="rounded-[5px] border border-[#8c7340]/50 px-3 py-1.5 font-caps text-[10px] tracking-[0.22em] uppercase text-[#5a6472] transition hover:border-[#141012] hover:text-[#141012]"
            >
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setIsOpen(true)}
          className="w-full rounded-[5px] border border-[#8c7340]/55 bg-[#f3ead8]/70 px-3 py-2 font-caps text-[10px] tracking-[0.3em] uppercase text-[#2c0b11] transition hover:border-[#c9a55c] hover:bg-[#2c0b11] hover:text-[#e9d49c]"
        >
          Add a card
        </button>
      )}
    </div>
  );
};
