"""Tests for the changelog scanner."""

from __future__ import annotations

import pytest
from sqlalchemy.orm import Session

from backend.data.models import FlaggedContentModel, PendingChangeModel
from backend.maintenance.changelog_scanner import (
    extract_links_from_html,
    extract_text_from_html,
    parse_patch_notes,
    scan_latest_patches,
)


# ---------------------------------------------------------------------------
# Known entity sets for testing
# ---------------------------------------------------------------------------

KNOWN_WEAPONS = {"Braton Prime", "Ignis Wraith", "Rubico Prime", "Soma Prime"}
KNOWN_MODS = {"Serration", "Split Chamber", "Point Strike"}


# ---------------------------------------------------------------------------
# HTML extraction
# ---------------------------------------------------------------------------

class TestHtmlExtraction:
    def test_extract_text(self):
        html = "<html><body><p>Hello <b>world</b></p><p>Second paragraph</p></body></html>"
        text = extract_text_from_html(html)
        assert "Hello world" in text
        assert "Second paragraph" in text

    def test_extract_text_skips_scripts(self):
        html = "<html><body><script>var x=1;</script><p>Visible</p></body></html>"
        text = extract_text_from_html(html)
        assert "var x" not in text
        assert "Visible" in text

    def test_extract_links(self):
        html = '<a href="https://example.com/topic/123">Link</a><a href="/other">Other</a>'
        links = extract_links_from_html(html)
        assert "https://example.com/topic/123" in links
        assert "/other" in links


# ---------------------------------------------------------------------------
# Patch note parsing
# ---------------------------------------------------------------------------

class TestParsePatchNotes:
    def test_parse_stat_increase(self):
        text = "Braton Prime: Critical Chance increased from 12% to 16%"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) == 1
        c = changes[0]
        assert c.entity_name == "Braton Prime"
        assert c.change_type == "stat_change"
        assert c.field == "crit_chance"
        assert c.old_value == "12%"
        assert c.new_value == "16%"
        assert c.confidence >= 0.8

    def test_parse_stat_decrease(self):
        text = "Ignis Wraith: Fire Rate decreased from 8.0 to 6.0"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) == 1
        assert changes[0].field == "fire_rate"
        assert changes[0].old_value == "8.0"
        assert changes[0].new_value == "6.0"

    def test_parse_damage_change(self):
        text = "Rubico Prime: Base Damage changed from 267 to 300"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) == 1
        assert changes[0].field == "base_damage"

    def test_parse_unknown_weapon(self):
        text = "New Weapon X: Critical Chance increased from 10% to 20%"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) == 1
        assert changes[0].confidence < 0.5  # Low confidence for unknown weapons

    def test_parse_multiple_changes(self):
        text = (
            "Braton Prime: Critical Chance increased from 12% to 16%\n"
            "Ignis Wraith: Status Chance decreased from 29% to 25%\n"
        )
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) == 2
        names = {c.entity_name for c in changes}
        assert names == {"Braton Prime", "Ignis Wraith"}

    def test_parse_empty_text(self):
        changes = parse_patch_notes("", KNOWN_WEAPONS, KNOWN_MODS)
        assert changes == []

    def test_confidence_for_known_weapon(self):
        text = "Braton Prime: Damage increased from 25 to 30"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        assert len(changes) >= 1
        assert changes[0].confidence >= 0.8

    def test_known_weapon_mention_without_pattern(self):
        text = "We've made adjustments to Braton Prime this update."
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        # Should get a low-confidence "unknown" change type
        assert len(changes) >= 1
        braton_changes = [c for c in changes if c.entity_name == "Braton Prime"]
        assert len(braton_changes) == 1
        assert braton_changes[0].change_type == "unknown"
        assert braton_changes[0].confidence < 0.5

    def test_no_duplicates(self):
        text = "Braton Prime: Critical Chance increased from 12% to 16%"
        changes = parse_patch_notes(text, KNOWN_WEAPONS, KNOWN_MODS)
        # Should not have both a stat_change and an unknown for the same line
        assert len(changes) == 1


# ---------------------------------------------------------------------------
# scan_latest_patches (mocked HTTP)
# ---------------------------------------------------------------------------

class TestScanLatestPatches:
    def test_with_mocked_fetch(self, db_session: Session, tmp_path, monkeypatch):
        # Create minimal weapon/mod files
        weapons_file = tmp_path / "extracted_weapons.json"
        weapons_file.write_text('[{"name": "Braton Prime"}]')
        mods_file = tmp_path / "curated_mods.json"
        mods_file.write_text('[{"name": "Serration"}]')

        # Mock find_latest_patch_urls and fetch_page
        import backend.maintenance.changelog_scanner as scanner

        monkeypatch.setattr(scanner, "find_latest_patch_urls", lambda **kwargs: [
            "https://forums.warframe.com/topic/999-update-36"
        ])
        monkeypatch.setattr(scanner, "fetch_page", lambda url: (
            "<html><body><p>Braton Prime: Critical Chance increased from 12% to 16%</p></body></html>"
        ))

        changes = scan_latest_patches(db_session, tmp_path, limit=1)
        assert len(changes) >= 1
        assert changes[0].affected_entity == "Braton Prime"

        # Should also create a FlaggedContent entry
        flagged = db_session.query(FlaggedContentModel).all()
        assert len(flagged) == 1
        assert "forums.warframe.com" in flagged[0].url

    def test_empty_when_no_data(self, db_session: Session, tmp_path):
        # No weapon/mod files exist
        changes = scan_latest_patches(db_session, tmp_path, limit=1)
        assert changes == []
