from django.core.management.base import BaseCommand, CommandError

from ed_dbsync.eddn_samples import (
    get_sample_key,
    load_eddn_samples,
    resolve_serializer,
)


class Command(BaseCommand):
    help = "Replay collected EDDN samples against the registered serializers"

    def add_arguments(self, parser):
        parser.add_argument("--directory", default="ed_dbsync/testdata/eddn_samples")
        parser.add_argument("--max-error-rate", type=float, default=0.0)

    def handle(self, *args, **options):
        directory = options["directory"]
        threshold = options["max_error_rate"]
        samples = load_eddn_samples(directory)

        if not samples:
            self.stdout.write(self.style.WARNING(f"No EDDN samples found in {directory}"))
            return

        totals = {
            "valid": 0,
            "invalid": 0,
            "unsupported": 0,
        }

        for instance in samples:
            key = get_sample_key(instance)
            try:
                serializer_class = resolve_serializer(instance)
                serializer = serializer_class(data=instance.data.get("message", {}))
                if serializer.is_valid():
                    totals["valid"] += 1
                else:
                    totals["invalid"] += 1
                    self.stdout.write(self.style.ERROR(
                        f"INVALID {key} {instance.guid}: {serializer.errors}"
                    ))
            except Exception as error:
                totals["unsupported"] += 1
                self.stdout.write(self.style.WARNING(
                    f"UNSUPPORTED {key} {instance.guid}: {error}"
                ))

        total = len(samples)
        errors = totals["invalid"] + totals["unsupported"]
        error_rate = (errors / total) * 100 if total else 0.0

        self.stdout.write(
            f"valid={totals['valid']} invalid={totals['invalid']} "
            f"unsupported={totals['unsupported']} error_rate={error_rate:.2f}%"
        )

        if error_rate > threshold:
            raise CommandError(
                f"EDDN sample error rate {error_rate:.2f}% exceeds "
                f"threshold {threshold:.2f}%"
            )

        self.stdout.write(self.style.SUCCESS("EDDN sample replay passed"))
