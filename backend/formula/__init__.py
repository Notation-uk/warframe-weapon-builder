"""
Warframe damage formula engine.

Pure functions, fully tested. No database or framework coupling.
"""

from .types import *  # noqa: F401,F403
from .pipeline import (  # noqa: F401
    apply_base_damage,
    apply_additive_damage_mods,
    apply_multishot,
    apply_elemental_mods,
    apply_faction_mod,
    apply_critical_path,
    compute_avg_crit_multiplier,
    apply_enemy_resistances,
    compute_dps,
    run_full_pipeline,
)
from .modes import (  # noqa: F401
    mode_single_shot_max,
    mode_aoe_clear,
    mode_average_ttk,
    SingleShotResult,
    AoEClearResult,
    TTKResult,
)
from .elemental_combination import (  # noqa: F401
    combine_elements,
    COMBINATION_TABLE,
    COMBINED_COMPONENTS,
)
from .resistance_tables import (  # noqa: F401
    get_damage_modifier,
    DAMAGE_MODIFIERS,
)
