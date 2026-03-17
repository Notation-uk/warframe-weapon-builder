"""
SQLAlchemy ORM models for all game data entities.

Entities:
    - Weapon: base stats, damage profile, fire rate, crit, etc.
    - Mod: name, effects, polarity
    - Arcane: name, parsed effects
    - Enemy: faction, health layers, resistances
    - HealthLayerModifier: seeded lookup table of damage type modifiers per health type
    - PendingChange: changelog scanner output for human review
    - FlaggedContent: YouTube watcher output for review
"""

from __future__ import annotations

from sqlalchemy import (
    Boolean,
    Column,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import relationship

from .database import Base


# ---------------------------------------------------------------------------
# Weapon
# ---------------------------------------------------------------------------

class WeaponModel(Base):
    __tablename__ = "weapons"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True, index=True)
    weapon_type = Column(
        SAEnum("Primary", "Secondary", "Melee", name="weapon_type_enum"),
        nullable=False,
    )
    # Base damage stored as JSON: {"Impact": 7.5, "Puncture": 7.5, "Slash": 10.0}
    base_damage = Column(JSON, nullable=False, default={})
    fire_rate = Column(Float, nullable=False)
    reload_time = Column(Float, nullable=False)
    magazine_size = Column(Integer, nullable=False)
    crit_chance = Column(Float, nullable=False)       # 0.0–1.0+
    crit_multiplier = Column(Float, nullable=False)    # e.g. 2.0
    status_chance = Column(Float, nullable=False)      # 0.0–1.0
    aoe_radius = Column(Float, nullable=False, default=0.0)
    is_incarnon = Column(Boolean, nullable=False, default=False)
    multishot = Column(Float, nullable=False, default=1.0)
    weapon_subtype = Column(String(50), nullable=True)

    # Optional metadata
    description = Column(Text, nullable=True)
    wiki_url = Column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<Weapon(name='{self.name}', type='{self.weapon_type}')>"


# ---------------------------------------------------------------------------
# Mod
# ---------------------------------------------------------------------------

class ModModel(Base):
    __tablename__ = "mods"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True, index=True)
    max_rank = Column(Integer, nullable=False)
    polarity = Column(String(20), nullable=False, default="")
    tradeable = Column(Boolean, nullable=False, default=True)
    # Compatible weapon types: ["Primary", "Secondary"] etc. Empty = all.
    compatible_weapon_types = Column(JSON, nullable=False, default=[])

    # Effects stored as JSON array:
    # [{"effect_type": "additive_damage", "value": 1.65, "damage_type": null}, ...]
    # Values are at MAX rank.
    effects = Column(JSON, nullable=False, default=[])

    # Raw stat strings from warframe-items at max rank (for display in review UI).
    raw_stats = Column(JSON, nullable=True, default=list)

    # Source: "curated" (hand-verified) or "extracted" (auto-parsed).
    source = Column(String(20), nullable=False, default="extracted")
    weapon_subtype = Column(String(50), nullable=True)
    is_weapon_specific = Column(Boolean, nullable=False, default=False)
    exclusion_group = Column(String(100), nullable=True)

    # Optional metadata
    description = Column(Text, nullable=True)
    wiki_url = Column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<Mod(name='{self.name}')>"


# ---------------------------------------------------------------------------
# Arcane
# ---------------------------------------------------------------------------

class ArcaneModel(Base):
    __tablename__ = "arcanes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    max_rank = Column(Integer, nullable=False, default=5)

    # Parsed effect value where possible — structured JSON.
    # e.g. {"effect_type": "crit_chance", "value": 0.60, "condition": "on_headshot"}
    parsed_effects = Column(JSON, nullable=True)

    wiki_url = Column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<Arcane(name='{self.name}')>"


# ---------------------------------------------------------------------------
# Enemy
# ---------------------------------------------------------------------------

class EnemyModel(Base):
    __tablename__ = "enemies"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, unique=True, index=True)
    faction = Column(
        SAEnum(
            "Grineer", "Corpus", "Infested", "Corrupted",
            "Narmer", "Murmur", "Sentient",
            name="faction_enum",
        ),
        nullable=False,
    )
    base_level = Column(Integer, nullable=False)

    # Health layers as JSON array:
    # [{"health_type": "Cloned Flesh", "base_value": 100.0}, ...]
    health_layers = Column(JSON, nullable=False, default=[])

    # Full damage type resistance table (if overriding the standard table).
    # Normally null — resistances come from health_type lookups.
    damage_resistance_overrides = Column(JSON, nullable=True)

    wiki_url = Column(String(500), nullable=True)

    def __repr__(self) -> str:
        return f"<Enemy(name='{self.name}', faction='{self.faction}')>"


# ---------------------------------------------------------------------------
# HealthLayerModifier — seeded lookup table
# ---------------------------------------------------------------------------

class HealthLayerModifierModel(Base):
    """
    Seeded lookup table: damage type modifier for each (health_type, damage_type) pair.

    This mirrors the data in resistance_tables.py but stored in the DB
    for API access and potential future admin editing.
    """
    __tablename__ = "health_layer_modifiers"
    __table_args__ = (
        UniqueConstraint("health_type", "damage_type", name="uq_health_damage_type"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    health_type = Column(String(50), nullable=False, index=True)
    damage_type = Column(String(50), nullable=False, index=True)
    modifier = Column(Float, nullable=False)  # e.g. +0.75, -0.50


# ---------------------------------------------------------------------------
# Maintenance tables
# ---------------------------------------------------------------------------

class PendingChangeModel(Base):
    """
    Output from the changelog scanner — pending human review.
    Nothing auto-applies to production without manual approval.
    """
    __tablename__ = "pending_changes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(200), nullable=False)  # e.g. "forum_changelog", "youtube"
    affected_entity = Column(String(200), nullable=False)
    change_type = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    raw_text = Column(Text, nullable=True)
    status = Column(
        SAEnum("pending", "approved", "rejected", name="change_status_enum"),
        nullable=False,
        default="pending",
    )
    created_at = Column(String(50), nullable=False)  # ISO timestamp
    reviewed_at = Column(String(50), nullable=True)


class FlaggedContentModel(Base):
    """
    Output from the YouTube watcher — flagged for maintainer review.
    """
    __tablename__ = "flagged_content"

    id = Column(Integer, primary_key=True, autoincrement=True)
    source_type = Column(String(50), nullable=False)  # "youtube", "forum", etc.
    url = Column(String(500), nullable=False)
    title = Column(String(500), nullable=True)
    matched_keywords = Column(JSON, nullable=False, default=[])
    timestamp = Column(String(100), nullable=True)  # relevant timestamp in video
    status = Column(
        SAEnum("new", "reviewed", "dismissed", name="flagged_status_enum"),
        nullable=False,
        default="new",
    )
    created_at = Column(String(50), nullable=False)
    notes = Column(Text, nullable=True)
