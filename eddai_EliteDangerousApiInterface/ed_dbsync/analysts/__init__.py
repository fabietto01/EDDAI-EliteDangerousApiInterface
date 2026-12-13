from .commodity import Commodity3Analyst
from .journal import JournalAnalyst


JOURNAL_SCHEMA_REF = "https://eddn.edcd.io/schemas/journal/1"
COMMODITY_SCHEMA_REF = "https://eddn.edcd.io/schemas/commodity/3"


def get_eddn_analyst_class(instance):
    schema_ref = instance.data.get("$schemaRef")

    if schema_ref == JOURNAL_SCHEMA_REF:
        return JournalAnalyst
    if schema_ref == COMMODITY_SCHEMA_REF:
        return Commodity3Analyst

    raise ValueError(f"Unsupported EDDN schemaRef: {schema_ref}")


def get_eddn_schema_name(instance) -> str:
    schema_ref = instance.data.get("$schemaRef", "unknown")

    if schema_ref == JOURNAL_SCHEMA_REF:
        return "journal"
    if schema_ref == COMMODITY_SCHEMA_REF:
        return "commodity"
    return "unknown"
