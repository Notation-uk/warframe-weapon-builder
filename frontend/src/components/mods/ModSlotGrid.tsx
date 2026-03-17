import type { ModSummary } from '../../types/api';
import ModSlot from './ModSlot';

interface ModSlotGridProps {
  slots: (ModSummary | null)[];
  onSlotClick: (index: number) => void;
  onSlotClear: (index: number) => void;
}

export default function ModSlotGrid({
  slots,
  onSlotClick,
  onSlotClear,
}: ModSlotGridProps) {
  // Always show exactly 8 slots
  const normalised = Array.from({ length: 8 }, (_, i) => slots[i] ?? null);

  return (
    <div>
      <div className="grid grid-cols-4 grid-rows-2 gap-2">
        {normalised.map((mod, idx) => (
          <ModSlot
            key={idx}
            index={idx + 1}
            mod={mod}
            onClick={() => onSlotClick(idx)}
            onClear={() => onSlotClear(idx)}
          />
        ))}
      </div>
      <p className="mt-2 text-center text-xs text-[#8899aa]">
        Slot order affects elemental combination
      </p>
    </div>
  );
}
