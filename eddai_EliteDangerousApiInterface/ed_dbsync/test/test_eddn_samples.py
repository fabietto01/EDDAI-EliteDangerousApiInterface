from django.test import TestCase

from ed_dbsync.eddn_samples import load_eddn_samples, resolve_serializer


class EDDNSamplesSerializerTestCase(TestCase):
    fixtures = [
        "user", "economy", "system", "body", "bgs",
        "exploration", "material", "mining", "station",
    ]

    def test_collected_samples_are_valid(self):
        samples = load_eddn_samples("ed_dbsync/testdata/eddn_samples")

        for instance in samples:
            serializer_class = resolve_serializer(instance)
            serializer = serializer_class(data=instance.data.get("message", {}))

            self.assertTrue(
                serializer.is_valid(),
                f"{instance.guid}: {serializer.errors}",
            )
