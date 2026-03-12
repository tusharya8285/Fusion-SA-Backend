"""
System Administration Module - apps.py
Django application configuration.
"""

from django.apps import AppConfig


class SystemAdminConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name  = 'applications.system_admin'
    label = 'system_admin'
    verbose_name = 'System Administration'

    def ready(self):
        """Import signal handlers when the app registry is ready."""
        # Signal handlers can be imported here when added.
        pass
