import { useEffect, useMemo, useState } from 'react';
import type { ModSummary } from '../../types/api';
import { EFFECT_TYPE_LABELS, type ModEffectType } from '../../types/enums';
import SearchInput from '../ui/SearchInput';
import Badge from '../ui/Badge';
import ModCard from './ModCard';

interface ModPickerProps {
  mods: ModSummary[];
  onSelect: (mod: ModSummary) => void;
  excludeIds?: Set<number>;
  onClose: () => void;
}

const EFFECT_TYPES = Object.keys(EFFECT_TYPE_LABELS) as ModEffectType[];

export default function ModPicker({
  mods,
  onSelect,
  excludeIds,
  onClose,
}: ModPickerProps) {
  const [search, setSearch] = useState('');
  const [filterType, setFilterType] = useState<ModEffectType | null>(null);

  // Close on Escape key
  useEffect(() => {
    function handleKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    document.addEventListener('keydown', handleKey);
    return () => document.removeEventListener('keydown', handleKey);
  }, [onClose]);

  const filtered = useMemo(() => {
    return mods.filter((mod) => {
      // Exclude already-selected mods
      if (excludeIds?.has(mod.id)) return false;
      // Search filter
      if (
        search &&
        !mod.name.toLowerCase().includes(search.toLowerCase())
      ) {
        return false;
      }
      // Effect type filter
      if (
        filterType &&
        !mod.effects.some((e) => e.effect_type === filterType)
      ) {
        return false;
      }
      return true;
    });
  }, [mods, excludeIds, search, filterType]);

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 pt-20">
      <div className="w-full max-w-lg rounded border border-[#2a3548] bg-[#131924] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#2a3548] px-4 py-3">
          <h3 className="text-sm font-bold uppercase tracking-wider text-[#00bfff]">
            Select Mod
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-[#8899aa] transition-colors hover:bg-[#ff4757]/20 hover:text-[#ff4757]"
          >
            <svg
              className="h-5 w-5"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
              strokeWidth={2}
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>

        {/* Search */}
        <div className="border-b border-[#2a3548] p-3">
          <SearchInput
            value={search}
            onChange={setSearch}
            placeholder="Search mods..."
          />
        </div>

        {/* Effect type filter chips */}
        <div className="flex flex-wrap gap-1.5 border-b border-[#2a3548] p-3">
          <button
            type="button"
            onClick={() => setFilterType(null)}
            className={`rounded px-2 py-1 text-xs font-medium transition-colors ${
              filterType === null
                ? 'bg-[#00bfff]/20 text-[#00bfff]'
                : 'bg-[#2a3548] text-[#8899aa] hover:text-[#e0e6ed]'
            }`}
          >
            All
          </button>
          {EFFECT_TYPES.map((et) => (
            <button
              key={et}
              type="button"
              onClick={() => setFilterType(et === filterType ? null : et)}
              className={`rounded px-2 py-1 text-xs font-medium transition-colors ${
                filterType === et
                  ? 'bg-[#00bfff]/20 text-[#00bfff]'
                  : 'bg-[#2a3548] text-[#8899aa] hover:text-[#e0e6ed]'
              }`}
            >
              {EFFECT_TYPE_LABELS[et]}
            </button>
          ))}
        </div>

        {/* Mod list */}
        <div className="max-h-80 overflow-y-auto p-3">
          {filtered.length === 0 ? (
            <p className="py-6 text-center text-sm text-[#8899aa]">
              No mods match the current filter
            </p>
          ) : (
            <div className="space-y-2">
              {filtered.map((mod) => (
                <ModCard
                  key={mod.id}
                  mod={mod}
                  onClick={() => onSelect(mod)}
                />
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="border-t border-[#2a3548] px-4 py-2">
          <p className="text-xs text-[#8899aa]">
            {filtered.length} mod{filtered.length !== 1 ? 's' : ''} available
          </p>
        </div>
      </div>
    </div>
  );
}
