import type { ModSummary, BuildMod } from '../../types/api';
import { EFFECT_TYPE_LABELS, type ModEffectType } from '../../types/enums';
import { formatModEffect } from '../../utils/format';
import Badge from '../ui/Badge';

interface ModCardProps {
  mod: ModSummary | BuildMod;
  compact?: boolean;
  onClick?: () => void;
  onRemove?: () => void;
}

function isModSummary(mod: ModSummary | BuildMod): mod is ModSummary {
  return 'polarity' in mod;
}

export default function ModCard({
  mod,
  compact = false,
  onClick,
  onRemove,
}: ModCardProps) {
  const effects = mod.effects.map((e) => {
    const label =
      e.damage_type ??
      EFFECT_TYPE_LABELS[e.effect_type as ModEffectType] ??
      e.effect_type;
    return `${formatModEffect(e.value)} ${label}`;
  });

  if (compact) {
    return (
      <div
        className={`relative flex items-center gap-2 rounded border border-[#2a3548] bg-[#131924] px-2 py-1.5 ${
          onClick ? 'cursor-pointer hover:border-[#00bfff]/50' : ''
        }`}
        onClick={onClick}
      >
        <span className="truncate text-xs font-medium text-[#e0e6ed]">
          {mod.name}
        </span>
        {isModSummary(mod) && (
          <Badge label={mod.polarity} variant="accent" />
        )}
        <span className="truncate text-xs text-[#8899aa]">
          {effects.join(', ')}
        </span>
        {onRemove && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onRemove();
            }}
            className="ml-auto shrink-0 rounded p-0.5 text-[#8899aa] transition-colors hover:bg-[#ff4757]/20 hover:text-[#ff4757]"
          >
            <svg
              className="h-3.5 w-3.5"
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
        )}
      </div>
    );
  }

  return (
    <div
      className={`relative rounded border border-[#2a3548] bg-[#131924] p-3 ${
        onClick ? 'cursor-pointer transition-colors hover:border-[#00bfff]/50' : ''
      }`}
      onClick={onClick}
    >
      {onRemove && (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            onRemove();
          }}
          className="absolute right-2 top-2 rounded p-0.5 text-[#8899aa] transition-colors hover:bg-[#ff4757]/20 hover:text-[#ff4757]"
        >
          <svg
            className="h-4 w-4"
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
      )}

      <div className="flex items-center gap-2">
        <span className="text-sm font-bold text-[#e0e6ed]">{mod.name}</span>
        {isModSummary(mod) && (
          <Badge label={mod.polarity} variant="accent" />
        )}
      </div>

      <ul className="mt-1.5 space-y-0.5">
        {effects.map((effect, i) => (
          <li key={i} className="text-xs text-[#8899aa]">
            {effect}
          </li>
        ))}
      </ul>
    </div>
  );
}
