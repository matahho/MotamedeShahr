from django.contrib.auth.mixins import LoginRequiredMixin as _DjangoLoginRequiredMixin


class LoginRequiredMixin(_DjangoLoginRequiredMixin):
    login_url = '/accounts/login/'
