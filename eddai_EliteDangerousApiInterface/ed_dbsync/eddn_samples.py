import json
from pathlib import Path

from ed_dbsync.analysts.exception import NotSerializerError
from ed_dbsync.dataclass import IncomingData
from ed_dbsync.analysts import (
    get_eddn_analyst_class,
    get_eddn_schema_name,
)


def get_variant(instance: IncomingData) -> str:
    try:
        analyst = get_eddn_analyst_class(instance)(instance, agent=None)
        serializer_class = analyst.get_serializer_class()
    except (AttributeError, NotSerializerError, ValueError):
        return "unsupported"

    if hasattr(analyst, "get_event"):
        event = analyst.get_event()
        if event == "Scan":
            if serializer_class.__name__ == "StarScanSerializer":
                return "Scan/star"
            if serializer_class.__name__ == "PlanetScanSerializer":
                return "Scan/planet"
        if event == "SAASignalsFound":
            if serializer_class.__name__ == "SAASignalsHotSpotFoundSerializers":
                return "SAASignalsFound/hotspot_ring"
            return "SAASignalsFound/body_signals"
        return event or "unknown"

    return serializer_class.__name__


def get_schema_key(instance: IncomingData) -> str:
    return get_eddn_schema_name(instance)


def get_sample_key(instance: IncomingData) -> str:
    schema = get_schema_key(instance)
    variant = get_variant(instance)
    return f"{schema}/{variant}"


def load_eddn_samples(directory: str | Path) -> list[IncomingData]:
    samples = []
    for path in sorted(Path(directory).rglob("*.json")):
        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)
        samples.append(IncomingData(data=payload.get("data", payload), source="eddn"))
    return samples


def resolve_serializer(instance: IncomingData):
    analyst = get_eddn_analyst_class(instance)(instance, agent=None)
    return analyst.get_serializer_class()

