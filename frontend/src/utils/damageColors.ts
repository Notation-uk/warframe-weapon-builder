export const DAMAGE_COLORS: Record<string, string> = {
  Impact: '#8b9dc3',
  Puncture: '#a0a0a0',
  Slash: '#cc8844',
  Heat: '#ff6622',
  Cold: '#66ccff',
  Electricity: '#99ccff',
  Toxin: '#22cc44',
  Blast: '#ffaa00',
  Radiation: '#ccaa33',
  Gas: '#88cc66',
  Magnetic: '#6666ff',
  Viral: '#66cccc',
  Corrosive: '#cccc22',
  Void: '#ccccee',
  Tau: '#ff88ff',
  True: '#ffffff',
};

export function getDamageColor(type: string): string {
  return DAMAGE_COLORS[type] ?? '#888888';
}
