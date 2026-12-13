import copy
import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ed_dbsync.dataclass import IncomingData
from ed_dbsync.eddn_samples import get_sample_key
from ed_dbsync.connectors.eddn import EDDNClient


class Command(BaseCommand):
    help = "Collect limited, de-identified EDDN messages for serializer tests"

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--per-key", type=int, default=10)
        parser.add_argument("--output", default="ed_dbsync/testdata/eddn_samples")
        parser.add_argument("--relay", default=None)
        parser.add_argument("--timeout", type=int, default=None)
        parser.add_argument("--all-software", action="store_true")
        parser.add_argument("--preserve-identifiers", action="store_true")

    def handle(self, *args, **options):
        limit = options["limit"]
        per_key = options["per-key"]
        output = Path(options["output"])
        relay = options["relay"] or settings.EDDN_RELY
        timeout = options["timeout"] or settings.EDDN_TIMEOUT

        if limit < 1:
            raise CommandError("--limit must be greater than zero")
        if per_key < 1:
            raise CommandError("--per-key must be greater than zero")

        output.mkdir(parents=True, exist_ok=True)

        authorized = set(getattr(settings, "AUTHORI_SED_SOFTWARS", []))
        client = EDDNClient(
            relay=relay,
            timeout=timeout,
            authorized_software=list(authorized),
        )
        counts = {}
        seen = set()
        collected = 0

        self.stdout.write(f"Collecting from {relay}")

        for instance in client.iter_messages():
            if collected >= limit:
                break

            data = instance.data
            header = data.get("header", {})
            software = header.get("softwareName")
            if not options["all_software"] and software not in authorized:
                continue

            instance = IncomingData(data=data, source="eddn")
            key = get_sample_key(instance)
            counts.setdefault(key, 0)
            if counts[key] >= per_key:
                continue

            payload = copy.deepcopy(data)
            if not options["preserve_identifiers"]:
                uploader = payload.get("header", {}).get("uploaderID")
                if uploader:
                    digest = hashlib.sha256(str(uploader).encode("utf-8")).hexdigest()
                    payload["header"]["uploaderID"] = f"sha256:{digest[:16]}"

            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)

            safe_key = key.replace("/", "_")
            sample_dir = output / safe_key
            sample_dir.mkdir(parents=True, exist_ok=True)
            path = sample_dir / f"{digest[:16]}.json"

            instance = IncomingData(data=payload, source="eddn")
            with path.open("w", encoding="utf-8") as file:
                json.dump(instance.to_dict(), file, indent=2, ensure_ascii=False)

            counts[key] += 1
            collected += 1
            self.stdout.write(f"[{collected}/{limit}] {key} -> {path}")
        self.stdout.write(self.style.SUCCESS(
            f"Collected {collected} unique messages in {output}"
        ))
