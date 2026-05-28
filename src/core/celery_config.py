# import os
# from celery import Celery
#
# os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.local')
#
# app = Celery('motamede_shahr')
# app.config_from_object('django.conf:settings', namespace='CELERY')
# app.autodiscover_tasks()
#


# ----------
from __future__ import absolute_import, unicode_literals

from celery import Celery
from django.conf import settings

app = Celery('core')


class CarteraCeleryRouter:
    _cache = {}

    @staticmethod
    def route_task(name, args, kwargs, options, task=None, **kw):
        if name in CarteraCeleryRouter._cache:
            return CarteraCeleryRouter._cache[name]

        defined_rk = options.get('routing_key')
        if defined_rk:
            for queue in settings.CELERY_TASK_QUEUES:
                if queue.routing_key == defined_rk:
                    route_info = {'routing_key': defined_rk, 'queue': queue.name}
                    CarteraCeleryRouter._cache[name] = route_info
                    return route_info

        default_route_info = {
            'routing_key': settings.DEFAULT_ROUTING_KEY,
            'queue': settings.DEFAULT_ROUTING_KEY,
        }
        CarteraCeleryRouter._cache[name] = default_route_info
        return default_route_info


# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')
# Load task modules from all registered Django app configs.
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)
app.conf.update({'task_routes': CarteraCeleryRouter.route_task})
