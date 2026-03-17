import type { ModSummary } from '../../types/api';
import ModCard from './ModCard';

interface ModSlotProps {
  index: number;
  mod: ModSummary | null;
  onClear: () => void;
  onClick: () => void;
}

export default function ModSlot({ index, mod, onClear, onClick }: ModSlotProps) {
  if (mod) {
    return (
      <ModCard
        mod={mod}
        compact
        onClick={onClick}
        onRemove={onClear}
      />
    );
  }

  return (
    <button
      type="button"
      onClick={onClick}
      className="flex h-full min-h-[3rem] w-full flex-col items-center justify-center gap-1 rounded border-2 border-dashed border-[#2a3548] bg-[#0a0e14]/50 transition-colors hover:border-[#00bfff]/40 hover:bg-[#131924]/50"
    >
      <svg
        className="h-5 w-5 text-[#8899aa]"
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        strokeWidth={2}
        stroke="currentColor"
      >
        <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
      </svg>
      <span className="text-[10px] text-[#8899aa]">Slot {index}</span>
    </button>
  );
}
