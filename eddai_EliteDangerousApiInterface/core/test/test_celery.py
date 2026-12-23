from unittest.mock import patch

from celery.app.log import Logging
from celery.utils.quorum_queues import detect_quorum_queues
from django.test import SimpleTestCase

from eddai_EliteDangerousApiInterface.celery import app


class CeleryTestCase(SimpleTestCase):
    def test_worker_logging_setup(self):
        with patch.object(Logging, "_setup", False):
            app.log.setup_logging_subsystem()

    def test_quorum_queues_use_topic_exchange(self):
        self.assertTrue(detect_quorum_queues(app, "amqp")[0])
        for name, routing_key in (
            ("default", "task.default"),
            ("ed_dbsync", "ed_dbsync.task"),
            ("admin", "admin.task"),
        ):
            with self.subTest(queue=name):
                queue = app.amqp.queues[name]
                self.assertEqual(queue.queue_arguments["x-queue-type"], "quorum")
                self.assertEqual(queue.exchange.type, "topic")
                self.assertEqual(queue.routing_key, routing_key)

    def test_analysis_and_explicit_queue_routing(self):
        router = app.amqp.router
        analysis = router.route({}, "ed_dbsync.tasks.AnalystTasck")
        default = router.route({}, "other.task")
        admin = router.route({"queue": "admin"}, "other.task")
        override = router.route({"queue": "admin"}, "ed_dbsync.tasks.AnalystTasck")

        self.assertEqual(analysis["queue"].name, "ed_dbsync")
        self.assertEqual(default["queue"].name, "default")
        self.assertEqual(admin["queue"].name, "admin")
        self.assertEqual(override["queue"].name, "admin")
        self.assertNotIn("routing_key", override)