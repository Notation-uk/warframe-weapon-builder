"""
Changelog scanner.

Parses Warframe forum patch notes to detect weapon/mod/enemy stat changes.
Creates PendingChange and FlaggedContent records for human review.

Design: conservative parsing — better to miss changes than create false positives.
Uses only stdlib (urllib + html.parser) — no external dependencies.
"""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

from sqlalchemy.orm import Session

from backend.data.models import FlaggedContentModel, PendingChangeModel

FORUM_URL = "https://forums.warframe.com/forum/3-pc-update-notes/"


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ParsedChange:
    """A change detected in patch notes."""

    entity_name: str
    change_type: str  # "stat_change", "new_weapon", "rework", "fix", "unknown"
    field: str | None
    old_value: str | None
    new_value: str | None
    raw_text: str
    confidence: float  # 0.0–1.0


# ---------------------------------------------------------------------------
# HTML parsing helpers
# ---------------------------------------------------------------------------

class _LinkExtractor(HTMLParser):
    """Extract hrefs from anchor tags."""

    def __init__(self):
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        if tag == "a":
            for name, value in attrs:
                if name == "href" and value:
                    self.links.append(value)


class _TextExtractor(HTMLParser):
    """Extract visible text from HTML, collapsing whitespace."""

    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self._skip = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        if tag in ("script", "style", "nav", "header", "footer"):
            self._skip = True

    def handle_endtag(self, tag: str):
        if tag in ("script", "style", "nav", "header", "footer"):
            self._skip = False
        if tag in ("p", "br", "li", "div", "h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append("\n")

    def handle_data(self, data: str):
        if not self._skip:
            self.parts.append(data)


def extract_text_from_html(html: str) -> str:
    """Extract visible text from HTML."""
    parser = _TextExtractor()
    parser.feed(html)
    return "".join(parser.parts)


def extract_links_from_html(html: str) -> list[str]:
    """Extract all href values from HTML."""
    parser = _LinkExtractor()
    parser.feed(html)
    return parser.links


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def fetch_page(url: str, timeout: int = 15) -> str:
    """GET a URL and return its HTML content. Returns empty string on error."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "WF-Build-Optimiser/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return ""


def find_latest_patch_urls(forum_url: str = FORUM_URL, limit: int = 5) -> list[str]:
    """Parse the forum listing page to find recent patch note thread URLs."""
    html = fetch_page(forum_url)
    if not html:
        return []

    links = extract_links_from_html(html)

    # DE patch note URLs typically contain "/topic/" and the forum domain
    patch_urls = []
    seen = set()
    for link in links:
        if "/topic/" in link and "forums.warframe.com" in link:
            # Normalise URL (remove query params)
            clean = link.split("?")[0].rstrip("/")
            if clean not in seen:
                seen.add(clean)
                patch_urls.append(clean)

    return patch_urls[:limit]


# ---------------------------------------------------------------------------
# Patch note parsing
# ---------------------------------------------------------------------------

# Regex patterns for common DE patch note formats
STAT_PATTERNS = [
    # "Weapon Name: Critical Chance increased from 12% to 16%"
    re.compile(
        r"(?P<name>[A-Z][A-Za-z\s']+?):\s*"
        r"(?P<stat>(?:Base )?(?:Damage|Critical Chance|Critical Multiplier|Status Chance|Fire Rate|"
        r"Magazine Size|Reload Time|Multishot))\s+"
        r"(?:increased|decreased|changed)\s+"
        r"(?:from\s+)?(?P<old>[\d.]+%?)\s*"
        r"(?:to|→)\s*(?P<new>[\d.]+%?)",
        re.IGNORECASE,
    ),
    # "Increased Weapon Name Critical Chance from 12% to 16%"
    re.compile(
        r"(?:Increased|Decreased|Changed)\s+"
        r"(?P<name>[A-Z][A-Za-z\s']+?)\s+"
        r"(?P<stat>(?:Base )?(?:Damage|Critical Chance|Critical Multiplier|Status Chance|Fire Rate|"
        r"Magazine Size|Reload Time|Multishot))\s+"
        r"(?:from\s+)?(?P<old>[\d.]+%?)\s*"
        r"(?:to|→)\s*(?P<new>[\d.]+%?)",
        re.IGNORECASE,
    ),
]

# Map stat names from patch notes to our field names
STAT_FIELD_MAP = {
    "damage": "base_damage",
    "base damage": "base_damage",
    "critical chance": "crit_chance",
    "critical multiplier": "crit_multiplier",
    "status chance": "status_chance",
    "fire rate": "fire_rate",
    "magazine size": "magazine_size",
    "reload time": "reload_time",
    "multishot": "multishot",
}


def parse_patch_notes(
    text: str,
    known_weapons: set[str],
    known_mods: set[str],
) -> list[ParsedChange]:
    """
    Parse patch note text into structured changes.

    Strategy:
    1. Try regex patterns for specific stat changes
    2. For lines mentioning known entities but not matching patterns, flag as unknown
    """
    changes: list[ParsedChange] = []
    seen = set()  # Avoid duplicates

    for line in text.split("\n"):
        line = line.strip()
        if not line or len(line) < 5:
            continue

        # Try structured patterns
        for pattern in STAT_PATTERNS:
            match = pattern.search(line)
            if match:
                name = match.group("name").strip()
                stat = match.group("stat").lower()
                old = match.group("old")
                new = match.group("new")
                field = STAT_FIELD_MAP.get(stat)

                # Check if it's a known entity
                is_known = name in known_weapons or name in known_mods
                confidence = 0.9 if is_known else 0.4

                key = (name, field, old, new)
                if key not in seen:
                    seen.add(key)
                    changes.append(ParsedChange(
                        entity_name=name,
                        change_type="stat_change",
                        field=field,
                        old_value=old,
                        new_value=new,
                        raw_text=line,
                        confidence=confidence,
                    ))

        # Check for known entity mentions without pattern match
        if not any((name, None, None, None) in seen or
                   any(c.entity_name == name and c.raw_text == line for c in changes)
                   for name in known_weapons | known_mods):
            for name in known_weapons | known_mods:
                if name in line and len(name) > 3:
                    # Check if this line was already captured by a pattern
                    already_found = any(c.raw_text == line for c in changes)
                    if not already_found:
                        key = (name, None, None, None)
                        if key not in seen:
                            seen.add(key)
                            changes.append(ParsedChange(
                                entity_name=name,
                                change_type="unknown",
                                field=None,
                                old_value=None,
                                new_value=None,
                                raw_text=line,
                                confidence=0.3,
                            ))

    return changes


# ---------------------------------------------------------------------------
# Full workflow
# ---------------------------------------------------------------------------

def _load_known_names(data_dir: Path) -> tuple[set[str], set[str]]:
    """Load known weapon and mod names from extracted/curated JSON."""
    weapons: set[str] = set()
    mods: set[str] = set()

    weapons_path = data_dir / "extracted_weapons.json"
    if weapons_path.exists():
        with open(weapons_path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                weapons.add(item["name"])

    mods_path = data_dir / "curated_mods.json"
    if mods_path.exists():
        with open(mods_path, "r", encoding="utf-8") as f:
            for item in json.load(f):
                mods.add(item["name"])

    return weapons, mods


def scan_latest_patches(
    session: Session,
    data_dir: Path,
    limit: int = 3,
) -> list[PendingChangeModel]:
    """
    Full workflow:
    1. Find latest patch note URLs
    2. Fetch and parse each
    3. Create PendingChangeModel rows
    4. Create FlaggedContentModel for each patch URL
    Returns created PendingChange records.
    """
    known_weapons, known_mods = _load_known_names(data_dir)
    if not known_weapons and not known_mods:
        return []

    urls = find_latest_patch_urls(limit=limit)
    now = datetime.now(timezone.utc).isoformat()
    created: list[PendingChangeModel] = []

    for url in urls:
        html = fetch_page(url)
        if not html:
            continue

        text = extract_text_from_html(html)
        changes = parse_patch_notes(text, known_weapons, known_mods)

        # Flag the patch note URL itself
        session.add(FlaggedContentModel(
            source_type="forum",
            url=url,
            title=url.split("/")[-1].replace("-", " ") if "/" in url else url,
            matched_keywords=[c.entity_name for c in changes[:10]],
            status="new",
            created_at=now,
        ))

        # Create pending changes
        for change in changes:
            pc = PendingChangeModel(
                source="forum_changelog",
                affected_entity=change.entity_name,
                change_type=change.change_type if not change.field else f"stat_change:{change.field}",
                old_value=change.old_value,
                new_value=change.new_value,
                confidence=change.confidence,
                raw_text=change.raw_text,
                status="pending",
                created_at=now,
            )
            session.add(pc)
            created.append(pc)

    session.flush()
    return created
