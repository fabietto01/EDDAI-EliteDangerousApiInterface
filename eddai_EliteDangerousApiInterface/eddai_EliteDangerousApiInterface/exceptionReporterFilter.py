import re

from django.views.debug import SafeExceptionReporterFilter


class EDDAISafeExceptionReporterFilter(SafeExceptionReporterFilter):
    hidden_settings = re.compile(
        r"API|AUTH|TOKEN|KEY|SECRET|PASS|SIGNATURE|HTTP_COOKIE|BROKER|AMQP|RESULT_BACKEND|CACHEOPS_REDIS",
        re.IGNORECASE,
    )