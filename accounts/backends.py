from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrUsernameBackend(ModelBackend):
    """Lets people sign in with either their username or their e-mail address."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        user_model = get_user_model()
        if username is None:
            username = kwargs.get(user_model.USERNAME_FIELD)
        if not username or password is None:
            return None

        candidates = user_model.objects.filter(
            Q(username__iexact=username) | Q(email__iexact=username)
        ).order_by("id")

        found_any = False
        for user in candidates:
            found_any = True
            if user.check_password(password) and self.user_can_authenticate(user):
                return user
        if not found_any:
            # Run the hasher once so timing does not reveal whether the account exists.
            user_model().set_password(password)
        return None
