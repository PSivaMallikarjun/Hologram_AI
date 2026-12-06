import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hologram_agent import (
    CampaignBrief,
    CampaignError,
    delete_campaign,
    list_campaigns,
    run_campaign_agent,
    save_campaign,
    validate_brief,
)


def sample_brief(**overrides):
    values = {
        "workspace": "Studio One",
        "brand": "Northstar",
        "product": "City e-bike",
        "audience": "Urban commuters",
        "campaign_goal": "Build awareness",
        "tone": "Modern",
        "offer": "Explore the new model",
        "call_to_action": "Discover more",
        "building_type": "Office tower",
        "location": "Central District",
        "viewing_distance_m": 80,
        "ambient_light": "Night",
    }
    values.update(overrides)
    return CampaignBrief(**values)


class HologramAgentTests(unittest.TestCase):
    def test_local_agent_generates_copy_and_site_plan(self):
        result = run_campaign_agent(sample_brief(), api_key="")

        self.assertEqual(result["mode"], "Local creative assistant (no AI API key)")
        self.assertEqual(len(result["creative"]["variants"]), 3)
        self.assertEqual(len(result["agent_trace"]), 4)
        self.assertIn("80 m", result["placement"]["readability"])
        self.assertIn("light-pollution", result["placement"]["lighting"])

    def test_configured_ai_path_uses_creative_provider(self):
        expected = {
            "strategy": "Use a simple city-first launch message.",
            "variants": [
                {
                    "headline": f"Concept {number}",
                    "body": "Discover something new.",
                    "cta": "Learn more",
                    "visual_direction": "Use bold, clear product imagery.",
                }
                for number in range(1, 4)
            ],
        }
        with patch(
            "hologram_agent._gemini_creative", return_value=expected
        ) as provider:
            result = run_campaign_agent(sample_brief(), api_key="test-key")

        provider.assert_called_once()
        self.assertEqual(result["mode"], "Gemini AI")
        self.assertEqual(result["creative"], expected)

    def test_rejects_bad_brief_values(self):
        with self.assertRaisesRegex(CampaignError, "required"):
            validate_brief(sample_brief(brand=" "))
        with self.assertRaisesRegex(CampaignError, "between 5 and 500"):
            validate_brief(sample_brief(viewing_distance_m=True))
        with self.assertRaisesRegex(CampaignError, "Ambient conditions"):
            validate_brief(sample_brief(ambient_light="Laser show"))
        with self.assertRaisesRegex(CampaignError, "must be text"):
            validate_brief(sample_brief(product=None))

    def test_long_brief_fields_still_produce_readable_local_copy(self):
        result = run_campaign_agent(
            sample_brief(
                brand="B" * 100,
                product="P" * 160,
                audience="A" * 500,
                offer="O" * 500,
                campaign_goal="G" * 500,
            ),
            api_key="",
        )

        self.assertEqual(len(result["creative"]["variants"]), 3)
        self.assertTrue(
            all(
                len(variant[field]) <= 140
                for variant in result["creative"]["variants"]
                for field in ("headline", "body", "cta")
            )
        )
        self.assertLessEqual(len(result["creative"]["strategy"]), 500)

    def test_campaigns_are_scoped_by_workspace_and_deletion(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "campaigns.sqlite3"
            campaign = run_campaign_agent(sample_brief(), api_key="")
            campaign_id = save_campaign(database, campaign)
            other_workspace = run_campaign_agent(
                sample_brief(workspace="Studio Two"), api_key=""
            )
            other_id = save_campaign(database, other_workspace)

            first_workspace = list_campaigns(database, "Studio One")
            second_workspace = list_campaigns(database, "Studio Two")
            self.assertEqual([item["id"] for item in first_workspace], [campaign_id])
            self.assertEqual([item["id"] for item in second_workspace], [other_id])
            self.assertFalse(delete_campaign(database, campaign_id, "Studio Two"))
            self.assertTrue(delete_campaign(database, campaign_id, "Studio One"))
            self.assertEqual(list_campaigns(database, "Studio One"), [])

    def test_claimed_or_malformed_ai_copy_is_rejected(self):
        unsafe_creative = {
            "strategy": "Launch the product",
            "variants": [
                {
                    "headline": "Guaranteed results",
                    "body": "A useful new choice.",
                    "cta": "Learn more",
                    "visual_direction": "Keep it simple.",
                }
                for _ in range(3)
            ],
        }
        with (
            patch("hologram_agent._gemini_creative", return_value=unsafe_creative),
            self.assertRaisesRegex(CampaignError, "claim"),
        ):
            run_campaign_agent(sample_brief(), api_key="test-key")


if __name__ == "__main__":
    unittest.main()
