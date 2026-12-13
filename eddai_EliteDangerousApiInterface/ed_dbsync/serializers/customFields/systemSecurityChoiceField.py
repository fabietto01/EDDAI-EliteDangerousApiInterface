from rest_framework import serializers
from django_filters.filters import EMPTY_VALUES
import re

from ed_system.models import System

class SystemSecurityChoiceField(serializers.ChoiceField):

    CRIMINAL_RE = re.compile(r'\$GALAXY_MAP_SECURITY_([a-zA-Z]+)_criminal;')
    SYSTEM_SECURITY_RE = re.compile(r'\$SYSTEM_SECURITY_([a-zA-Z]+);')
    GALAXY_MAP_INFO_RE = re.compile(r'\$(?i:GALAXY_MAP_INFO)_state_([a-zA-Z]+);')

    def __init__(self, **kwargs):
        choices = System.SecurityChoices.choices
        super().__init__(choices=choices, **kwargs)

    def to_internal_value(self, data):
        if data in EMPTY_VALUES:
            return super().to_internal_value(data)

        # Caso 1: criminal (es. $GALAXY_MAP_SECURITY_high_criminal;) -> "CH"
        criminal_match = self.CRIMINAL_RE.fullmatch(data)
        if criminal_match:
            level = criminal_match.group(1)
            return super().to_internal_value('C' + level[0].upper())

        # Caso 2: sicurezza normale (es. $SYSTEM_SECURITY_anarchy;) -> "A"
        match = self.SYSTEM_SECURITY_RE.fullmatch(data) or self.GALAXY_MAP_INFO_RE.fullmatch(data)
        if match:
            state = match.group(1)
            if state.lower() == 'lawless':
                value = state[:2].upper()
            else:
                value = state[0].upper() if state != 'None' else ''
        else:
            value = ''

        return super().to_internal_value(value)