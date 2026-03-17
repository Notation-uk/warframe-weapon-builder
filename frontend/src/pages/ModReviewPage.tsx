import { useCallback, useEffect, useMemo, useState } from 'react';
import PageContainer from '../components/layout/PageContainer';
import SearchInput from '../components/ui/SearchInput';
import {
  getModsForReview,
  updateModEffects,
  type ModEffect,
  type ModReviewEntry,
} from '../api/modReview';

// ── Colour mapping for effect types ─────────────────────────────────────────

const EFFECT_COLOURS: Record<string, string> = {
  additive_damage:  'bg-[#ff6b35]/20 text-[#ff6b35] border border-[#ff6b35]/30',
  multishot:        'bg-[#ffd700]/20 text-[#ffd700] border border-[#ffd700]/30',
  elemental:        'bg-[#00cc88]/20 text-[#00cc88] border border-[#00cc88]/30',
  faction:          'bg-[#cc44ff]/20 text-[#cc44ff] border border-[#cc44ff]/30',
  crit_chance:      'bg-[#ff4444]/20 text-[#ff4444] border border-[#ff4444]/30',
  crit_multiplier:  'bg-[#ff8844]/20 text-[#ff8844] border border-[#ff8844]/30',
  status_chance:    'bg-[#44aaff]/20 text-[#44aaff] border border-[#44aaff]/30',
  fire_rate:        'bg-[#44ffaa]/20 text-[#44ffaa] border border-[#44ffaa]/30',
  other:            'bg-[#8899aa]/20 text-[#8899aa] border border-[#8899aa]/30',
};

const EFFECT_TYPE_LABELS: Record<string, string> = {
  additive_damage: 'Damage',
  multishot:       'Multishot',
  elemental:       'Elemental',
  faction:         'Faction',
  crit_chance:     'Crit Chance',
  crit_multiplier: 'Crit Multiplier',
  status_chance:   'Status Chance',
  fire_rate:       'Fire Rate',
  other:           'Other',
};

const EFFECT_TYPES = Object.keys(EFFECT_TYPE_LABELS);

const DAMAGE_TYPES = ['Heat', 'Cold', 'Electricity', 'Toxin'];

const WEAPON_TYPE_FILTERS = ['All', 'Primary', 'Secondary', 'Melee'];
const SOURCE_FILTERS = ['all', 'curated', 'extracted'];

function formatValue(v: number): string {
  const pct = Math.round(v * 10000) / 100;
  return (pct >= 0 ? '+' : '') + pct + '%';
}

function effectLabel(e: ModEffect): string {
  const base = `${formatValue(e.value)} ${EFFECT_TYPE_LABELS[e.effect_type] ?? e.effect_type}`;
  return e.damage_type ? `${base} (${e.damage_type})` : base;
}

// ── Effect editor row ────────────────────────────────────────────────────────

interface EffectRowProps {
  effect: ModEffect;
  onChange: (e: ModEffect) => void;
  onRemove: () => void;
}

function EffectRow({ effect, onChange, onRemove }: EffectRowProps) {
  return (
    <div className="flex items-center gap-2">
      <select
        value={effect.effect_type}
        onChange={(ev) => onChange({ ...effect, effect_type: ev.target.value, damage_type: ev.target.value === 'elemental' ? (effect.damage_type ?? 'Heat') : null })}
        className="rounded border border-[#2a3548] bg-[#0d1117] px-2 py-1 text-xs text-[#e0e6ed]"
      >
        {EFFECT_TYPES.map((t) => (
          <option key={t} value={t}>{EFFECT_TYPE_LABELS[t]}</option>
        ))}
      </select>

      <input
        type="number"
        step="0.01"
        value={effect.value}
        onChange={(ev) => onChange({ ...effect, value: parseFloat(ev.target.value) || 0 })}
        className="w-20 rounded border border-[#2a3548] bg-[#0d1117] px-2 py-1 text-xs text-[#e0e6ed]"
        placeholder="value"
      />

      {effect.effect_type === 'elemental' && (
        <select
          value={effect.damage_type ?? 'Heat'}
          onChange={(ev) => onChange({ ...effect, damage_type: ev.target.value })}
          className="rounded border border-[#2a3548] bg-[#0d1117] px-2 py-1 text-xs text-[#e0e6ed]"
        >
          {DAMAGE_TYPES.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>
      )}

      <span className="text-xs text-[#556677]">
        ({formatValue(effect.value)})
      </span>

      <button
        type="button"
        onClick={onRemove}
        className="ml-auto rounded px-1.5 py-0.5 text-xs text-[#ff4757] hover:bg-[#ff4757]/10"
      >
        ✕
      </button>
    </div>
  );
}

// ── Single mod row ───────────────────────────────────────────────────────────

interface ModRowProps {
  mod: ModReviewEntry;
  onSaved: (updated: ModReviewEntry) => void;
}

function ModRow({ mod, onSaved }: ModRowProps) {
  const [editing, setEditing] = useState(false);
  const [draftEffects, setDraftEffects] = useState<ModEffect[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function startEdit() {
    setDraftEffects(mod.effects.map((e) => ({ ...e })));
    setEditing(true);
    setError(null);
  }

  function cancelEdit() {
    setEditing(false);
    setError(null);
  }

  function updateEffect(index: number, updated: ModEffect) {
    setDraftEffects((prev) => prev.map((e, i) => (i === index ? updated : e)));
  }

  function removeEffect(index: number) {
    setDraftEffects((prev) => prev.filter((_, i) => i !== index));
  }

  function addEffect() {
    setDraftEffects((prev) => [
      ...prev,
      { effect_type: 'additive_damage', value: 0, damage_type: null },
    ]);
  }

  async function save() {
    setSaving(true);
    setError(null);
    try {
      const updated = await updateModEffects(mod.id, draftEffects);
      onSaved(updated);
      setEditing(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Save failed');
    } finally {
      setSaving(false);
    }
  }

  const skippedStats = useMemo(() => {
    if (!mod.raw_stats.length) return [];
    // A stat is "skipped" if no parsed effect maps to it. We approximate
    // by checking if raw_stats.length > effects.length.
    return mod.raw_stats;
  }, [mod.raw_stats, mod.effects]);

  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-3">
      {/* Header row */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="font-medium text-[#e0e6ed]">{mod.name}</span>
            <span className="text-xs text-[#556677]">rank {mod.max_rank}</span>
            {mod.polarity && (
              <span className="text-xs text-[#556677]">{mod.polarity}</span>
            )}
            {/* Weapon type badges */}
            {mod.compatible_weapon_types.map((t) => (
              <span key={t} className="rounded bg-[#1e2d3d] px-1.5 py-0.5 text-xs text-[#8899aa]">
                {t}
              </span>
            ))}
            {mod.compatible_weapon_types.length === 0 && (
              <span className="rounded bg-[#1e2d3d] px-1.5 py-0.5 text-xs text-[#556677]">
                no type
              </span>
            )}
            {/* Source badge */}
            <span className={`rounded px-1.5 py-0.5 text-xs ${
              mod.source === 'curated'
                ? 'bg-[#00bfff]/10 text-[#00bfff]'
                : 'bg-[#556677]/20 text-[#556677]'
            }`}>
              {mod.source}
            </span>
            {/* Wiki link */}
            {mod.wiki_url && (
              <a
                href={mod.wiki_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-xs text-[#556677] hover:text-[#8899aa] underline"
              >
                wiki
              </a>
            )}
          </div>

          {/* Parsed effects */}
          {!editing && (
            <div className="mt-2 flex flex-wrap gap-1">
              {mod.effects.length === 0 ? (
                <span className="text-xs text-[#556677] italic">no parsed effects</span>
              ) : (
                mod.effects.map((e, i) => (
                  <span
                    key={i}
                    className={`rounded px-1.5 py-0.5 text-xs ${EFFECT_COLOURS[e.effect_type] ?? EFFECT_COLOURS.other}`}
                  >
                    {effectLabel(e)}
                  </span>
                ))
              )}
            </div>
          )}

          {/* Raw stats (always shown) */}
          {skippedStats.length > 0 && (
            <div className="mt-1.5 flex flex-wrap gap-1">
              {skippedStats.map((s, i) => (
                <span key={i} className="rounded bg-[#1a2030] px-1.5 py-0.5 text-xs text-[#445566] font-mono">
                  {s}
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Edit button */}
        {!editing && (
          <button
            type="button"
            onClick={startEdit}
            className="flex-shrink-0 rounded border border-[#2a3548] px-2 py-1 text-xs text-[#8899aa] hover:border-[#00bfff]/50 hover:text-[#00bfff] transition-colors"
          >
            Edit
          </button>
        )}
      </div>

      {/* Inline editor */}
      {editing && (
        <div className="mt-3 space-y-2 border-t border-[#2a3548] pt-3">
          {draftEffects.map((e, i) => (
            <EffectRow
              key={i}
              effect={e}
              onChange={(updated) => updateEffect(i, updated)}
              onRemove={() => removeEffect(i)}
            />
          ))}

          <button
            type="button"
            onClick={addEffect}
            className="text-xs text-[#00bfff] hover:underline"
          >
            + Add effect
          </button>

          {error && (
            <p className="text-xs text-[#ff4757]">{error}</p>
          )}

          <div className="flex gap-2">
            <button
              type="button"
              onClick={save}
              disabled={saving}
              className="rounded bg-[#00bfff]/20 px-3 py-1 text-xs font-medium text-[#00bfff] hover:bg-[#00bfff]/30 disabled:opacity-50"
            >
              {saving ? 'Saving…' : 'Save'}
            </button>
            <button
              type="button"
              onClick={cancelEdit}
              disabled={saving}
              className="rounded border border-[#2a3548] px-3 py-1 text-xs text-[#8899aa] hover:text-[#e0e6ed]"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// ── Main page ────────────────────────────────────────────────────────────────

export default function ModReviewPage() {
  const [mods, setMods] = useState<ModReviewEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState('');
  const [weaponType, setWeaponType] = useState('All');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [extraFilter, setExtraFilter] = useState('');

  const [page, setPage] = useState(0);
  const PAGE_SIZE = 100;

  const fetchMods = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string | number> = { limit: PAGE_SIZE, offset: page * PAGE_SIZE };
      if (search)                      params.search      = search;
      if (weaponType !== 'All')        params.weapon_type = weaponType;
      if (sourceFilter !== 'all')      params.filter_by   = sourceFilter;
      if (extraFilter)                 params.filter_by   = extraFilter;
      const data = await getModsForReview(params as Parameters<typeof getModsForReview>[0]);
      setMods(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load mods');
    } finally {
      setLoading(false);
    }
  }, [search, weaponType, sourceFilter, extraFilter, page]);

  useEffect(() => {
    setPage(0);
  }, [search, weaponType, sourceFilter, extraFilter]);

  useEffect(() => {
    fetchMods();
  }, [fetchMods]);

  function handleSaved(updated: ModReviewEntry) {
    setMods((prev) => prev.map((m) => (m.id === updated.id ? updated : m)));
  }

  const filterChip = (label: string, active: boolean, onClick: () => void) => (
    <button
      key={label}
      type="button"
      onClick={onClick}
      className={`rounded px-2.5 py-1 text-xs font-medium transition-colors ${
        active
          ? 'bg-[#00bfff]/20 text-[#00bfff]'
          : 'bg-[#1e2d3d] text-[#8899aa] hover:text-[#e0e6ed]'
      }`}
    >
      {label}
    </button>
  );

  return (
    <PageContainer>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#e0e6ed]">Mod Review</h1>
          <p className="mt-1 text-sm text-[#556677]">
            Review how each mod is interpreted by the formula engine. Edit effects and save — changes persist across reseeds via overrides.json.
          </p>
        </div>
        <span className="rounded border border-[#2a3548] px-3 py-1 text-sm text-[#8899aa]">
          {mods.length} mods
        </span>
      </div>

      {/* Filters */}
      <div className="mb-4 space-y-2">
        <SearchInput value={search} onChange={setSearch} placeholder="Search mods…" />

        <div className="flex flex-wrap gap-2">
          <span className="self-center text-xs text-[#556677]">Weapon:</span>
          {WEAPON_TYPE_FILTERS.map((wt) =>
            filterChip(wt, weaponType === wt, () => setWeaponType(wt))
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <span className="self-center text-xs text-[#556677]">Source:</span>
          {SOURCE_FILTERS.map((s) =>
            filterChip(s, sourceFilter === s && !extraFilter, () => { setSourceFilter(s); setExtraFilter(''); })
          )}
          <span className="self-center text-xs text-[#556677] ml-2">Quick:</span>
          {filterChip('No Effects', extraFilter === 'no_effects', () => setExtraFilter(extraFilter === 'no_effects' ? '' : 'no_effects'))}
          {filterChip('Has Skipped Stats', extraFilter === 'has_skipped', () => setExtraFilter(extraFilter === 'has_skipped' ? '' : 'has_skipped'))}
        </div>
      </div>

      {/* Error */}
      {error && (
        <p className="mb-4 rounded border border-[#ff4757]/30 bg-[#ff4757]/10 px-3 py-2 text-sm text-[#ff4757]">
          {error}
        </p>
      )}

      {/* Loading */}
      {loading && (
        <p className="py-8 text-center text-sm text-[#556677]">Loading…</p>
      )}

      {/* Mod list */}
      {!loading && (
        <div className="space-y-2">
          {mods.length === 0 ? (
            <p className="py-8 text-center text-sm text-[#556677]">No mods match the current filter.</p>
          ) : (
            mods.map((mod) => (
              <ModRow key={mod.id} mod={mod} onSaved={handleSaved} />
            ))
          )}
        </div>
      )}

      {/* Pagination */}
      {!loading && mods.length === PAGE_SIZE && (
        <div className="mt-4 flex justify-center gap-2">
          <button
            type="button"
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            disabled={page === 0}
            className="rounded border border-[#2a3548] px-3 py-1 text-xs text-[#8899aa] hover:text-[#e0e6ed] disabled:opacity-40"
          >
            ← Prev
          </button>
          <span className="self-center text-xs text-[#556677]">Page {page + 1}</span>
          <button
            type="button"
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-[#2a3548] px-3 py-1 text-xs text-[#8899aa] hover:text-[#e0e6ed]"
          >
            Next →
          </button>
        </div>
      )}
    </PageContainer>
  );
}
