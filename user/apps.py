from django.apps import AppConfig


class UserConfig(AppConfig):
    name = 'user'

    def read(self):
        from user import signals
