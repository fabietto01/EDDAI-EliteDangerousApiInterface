from django.test import TestCase

from ed_dbsync.serializers.customFields import (
    SystemSecurityChoiceField
)

from ed_system.models import System


class SystemSecurityChoiceFieldTestCase(TestCase):

    def setUp(self):
        self.field = SystemSecurityChoiceField()
        self.data = {
            "$GAlAXY_MAP_INFO_state_anarchy;" : System.SecurityChoices.Anarchy,
            "$GALAXY_MAP_INFO_state_lawless;" : System.SecurityChoices.Lawless,
            "$GALAXY_MAP_SECURITY_high_criminal;" : System.SecurityChoices.CriminalHigh,
            "$GALAXY_MAP_SECURITY_low_criminal;" : System.SecurityChoices.CriminalLow,
            "$GALAXY_MAP_SECURITY_medium_criminal;" : System.SecurityChoices.CriminalMedium,
            "$SYSTEM_SECURITY_high;" : System.SecurityChoices.High,
            "$SYSTEM_SECURITY_low;" : System.SecurityChoices.Low,
            "$SYSTEM_SECURITY_medium;" : System.SecurityChoices.Medium,
        }

    def test_field_choices(self):
        for key, value in self.data.items():
            self.assertEqual(self.field.to_internal_value(key), value)
