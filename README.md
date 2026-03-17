# Warframe Weapon Build Optimiser

A damage build optimiser for Warframe weapons. Given a weapon, a target enemy, and a scoring objective, it finds the highest-scoring 8-mod loadout using a beam search over the full damage formula pipeline.

## Features

- **Accurate damage model** — implements the full Warframe pipeline: base → additive mods → multishot → elemental combination → Condition Overload → faction mods → crits (yellow/orange/red tiers) → enemy resistances
- **Status proc DPS** — models Slash (true damage) and Heat procs alongside direct damage
- **Viral multiplier** — detects Viral and applies the max-stacks 3.25× multiplier to flesh targets
- **Three scoring modes** — Single Shot Max, AoE Clear, Average TTK
- **540 weapons, 43 mods, 22 enemies** — seeded from the [warframe-items](https://github.com/WFCD/warframe-items) dataset with hand-curated overrides
- **Maintenance pipeline** — freshness checker, override manager, changelog scanner, and CLI for keeping game data up to date
- **OpenAPI schema** — auto-generated spec for the REST API

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite 6, Tailwind CSS v4 |
| Backend | FastAPI, SQLAlchemy, Alembic |
| Database | PostgreSQL |
| Cache | Redis |
| Data extraction | Node.js (warframe-items) |
| Tests | pytest (276 tests, 100% coverage on formula engine) |

## Project Structure

```
backend/
  formula/        # Pure damage pipeline — no DB coupling
  data/           # Models, seed scripts, extraction tooling
  optimiser/      # Beam search + scoring
  api/            # FastAPI routes + OpenAPI schema
  maintenance/    # Freshness checker, overrides, changelog scanner
frontend/
  src/
    pages/        # Builder, Results, Mod Review
    components/
    api/
scripts/          # Dev utilities
docs/             # OpenAPI spec
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL
- Redis

### Backend

```bash
# Install dependencies
pip install -e .

# Set database URL
export DATABASE_URL=postgresql://user:password@localhost/warframe

# Run migrations
alembic upgrade head

# Seed game data
python -m backend.data.seed

# Start API server
uvicorn backend.api.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Re-extract game data

Game data is extracted from the `warframe-items` npm package:

```bash
# Install warframe-items
npm install

# Extract weapons and mods
node backend/data/extract_warframe_items.mjs

# Re-seed the database
python -m backend.data.seed
```

### Tests

```bash
# Run all tests
pytest

# Run with coverage (formula engine only)
pytest --cov
```

## Damage Formula

The pipeline mirrors Warframe's in-game damage calculation:

1. **Base damage** — weapon's raw damage table
2. **Additive mods** — Serration, Pressure Point, etc. (stack additively)
3. **Multishot** — Split Chamber, Hell's Chamber, etc.
4. **Elemental mods** — added as % of pre-elemental total; combined left-to-right by slot order
5. **Condition Overload** — `(1 + value)^N` where N = unique damage types on the weapon
6. **Faction mod** — Bane of Grineer, etc. (own multiplicative bucket, applied last so it "double dips")
7. **Crits** — general tier formula handles yellow (<100%), orange (100–200%), and red (>200%) crits
8. **Enemy resistances** — per-layer armour DR + health type modifiers
9. **DPS** — accounts for fire rate, reload time, and magazine size
10. **Proc DPS** — Slash (true damage) and Heat procs modelled separately; Viral multiplier applied to total

## Mod Compatibility

The optimiser only considers mods that are valid for the selected weapon:

- Correct weapon type (Primary/Secondary/Melee)
- Correct weapon subtype (Rifle vs Shotgun)
- Non-weapon-specific (weapon-specific augments excluded from the general pool)
- Mutual exclusion groups — Serration / Primed Serration / Amalgam Serration cannot coexist; Galvanized variants replace their base counterparts

## License

MIT
