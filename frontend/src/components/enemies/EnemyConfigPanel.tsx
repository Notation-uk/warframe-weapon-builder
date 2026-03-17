import type { EnemySummary } from '../../types/api';
import { type DPSMode, DPS_MODE_LABELS } from '../../types/enums';
import SearchableSelect from '../ui/SearchableSelect';

interface EnemyConfigPanelProps {
  enemies: EnemySummary[];
  selectedEnemyId: number | null;
  level: number;
  steelPath: boolean;
  dpsMode: DPSMode;
  onEnemyChange: (id: number) => void;
  onLevelChange: (level: number) => void;
  onSteelPathChange: (sp: boolean) => void;
  onDpsModeChange: (mode: DPSMode) => void;
}

const DPS_MODES: DPSMode[] = ['single_shot_max', 'aoe_clear', 'average_ttk'];

export default function EnemyConfigPanel({
  enemies,
  selectedEnemyId,
  level,
  steelPath,
  dpsMode,
  onEnemyChange,
  onLevelChange,
  onSteelPathChange,
  onDpsModeChange,
}: EnemyConfigPanelProps) {
  const selectedEnemy = enemies.find((e) => e.id === selectedEnemyId);

  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-4 space-y-4">
      <h3 className="text-sm font-bold uppercase tracking-wider text-[#00bfff]">
        Enemy Configuration
      </h3>

      {/* Enemy selector */}
      <div>
        <label className="mb-1 block text-xs text-[#8899aa]">Target Enemy</label>
        <SearchableSelect<EnemySummary>
          items={enemies}
          onSelect={(e) => onEnemyChange(e.id)}
          renderItem={(e) => (
            <div className="flex items-center justify-between">
              <span>{e.name}</span>
              <span className="text-xs text-[#8899aa]">{e.faction}</span>
            </div>
          )}
          filterFn={(e, q) =>
            e.name.toLowerCase().includes(q.toLowerCase()) ||
            e.faction.toLowerCase().includes(q.toLowerCase())
          }
          placeholder="Select an enemy..."
          selectedLabel={selectedEnemy?.name}
        />
      </div>

      {/* Level input */}
      <div>
        <label className="mb-1 block text-xs text-[#8899aa]">Enemy Level</label>
        <input
          type="number"
          min={1}
          max={9999}
          value={level}
          onChange={(e) => {
            const v = parseInt(e.target.value, 10);
            if (!isNaN(v) && v >= 1 && v <= 9999) {
              onLevelChange(v);
            }
          }}
          className="w-full rounded border border-[#2a3548] bg-[#0a0e14] px-3 py-2 text-sm text-[#e0e6ed] outline-none transition-colors focus:border-[#00bfff]"
        />
      </div>

      {/* Steel Path toggle */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          role="checkbox"
          aria-checked={steelPath}
          onClick={() => onSteelPathChange(!steelPath)}
          className={`relative h-5 w-9 rounded-full transition-colors ${
            steelPath ? 'bg-[#00bfff]' : 'bg-[#2a3548]'
          }`}
        >
          <span
            className={`absolute top-0.5 left-0.5 h-4 w-4 rounded-full bg-white transition-transform ${
              steelPath ? 'translate-x-4' : 'translate-x-0'
            }`}
          />
        </button>
        <span className="text-sm text-[#e0e6ed]">Steel Path</span>
        {steelPath && (
          <span className="text-xs text-[#d4a843]">Armour x2.5</span>
        )}
      </div>

      {/* DPS Mode selector */}
      <div>
        <label className="mb-2 block text-xs text-[#8899aa]">DPS Mode</label>
        <div className="flex gap-1">
          {DPS_MODES.map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => onDpsModeChange(mode)}
              className={`flex-1 rounded px-2 py-1.5 text-xs font-medium transition-colors ${
                dpsMode === mode
                  ? 'bg-[#00bfff]/20 text-[#00bfff] border border-[#00bfff]/40'
                  : 'bg-[#0a0e14] text-[#8899aa] border border-[#2a3548] hover:text-[#e0e6ed]'
              }`}
            >
              {DPS_MODE_LABELS[mode]}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
