from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.utils.module_loading import import_string


class ExceptionReporterFilterTests(SimpleTestCase):
	@override_settings(
		CELERY_BROKER_URL='amqp://user:secret@broker:5672/vhost',
		CELERY_RESULT_BACKEND='redis://:secret@redis:6379/0',
	)
	def test_celery_connection_urls_are_redacted(self):
		reporter_filter = import_string(settings.DEFAULT_EXCEPTION_REPORTER_FILTER)()
		safe_settings = reporter_filter.get_safe_settings()

		self.assertEqual(
			safe_settings['CELERY_BROKER_URL'],
			reporter_filter.cleansed_substitute,
		)
		self.assertEqual(
			safe_settings['CELERY_RESULT_BACKEND'],
			reporter_filter.cleansed_substitute,
		)
