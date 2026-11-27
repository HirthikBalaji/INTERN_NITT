"""Operational health endpoints.

- ``/health/`` is a cheap liveness probe (process is up).
- ``/ready/`` is a readiness probe (PostgreSQL and Redis are reachable).

These endpoints intentionally expose no secrets and require no authentication so
that load balancers and orchestrators can call them directly.
"""
import logging

from django.db import connections
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@never_cache
@require_GET
def health(request):
    """Liveness probe."""
    return JsonResponse({'status': 'ok', 'service': 'order-to-audit-api'})


@never_cache
@require_GET
def ready(request):
    """Readiness probe covering the database and the Celery broker cache."""
    checks = {'database': False, 'redis': False}
    details = {}

    try:
        connection = connections['default']
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        checks['database'] = True
    except Exception as exc:  # pragma: no cover - depends on infrastructure
        details['database'] = str(exc)
        logger.warning('Readiness check failed for database: %s', exc)

    try:
        from django.core.cache import cache

        cache.set('healthcheck', 'ok', timeout=10)
        checks['redis'] = cache.get('healthcheck') == 'ok'
    except Exception as exc:  # pragma: no cover - depends on infrastructure
        details['redis'] = str(exc)
        logger.warning('Readiness check failed for redis: %s', exc)

    is_ready = all(checks.values())
    payload = {
        'status': 'ready' if is_ready else 'not_ready',
        'checks': checks,
    }
    if details:
        payload['details'] = details
    return JsonResponse(payload, status=200 if is_ready else 503)
