from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from workshop_portal.mixins import BootstrapFormMixin

from .models import Profile
from .validators import validate_profile_image

User = get_user_model()

PHOTO_ATTRS = {
    "accept": ".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp",
    "data-max-size": "2097152",
    "data-allowed": "jpg,jpeg,png,webp",
}


def split_full_name(full_name):
    parts = full_name.strip().split(None, 1)
    first = parts[0] if parts else ""
    last = parts[1] if len(parts) > 1 else ""
    return first, last


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.CharField(
        label="Username or email",
        widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}),
    )
    error_messages = {
        "invalid_login": "Incorrect username/email or password. Please check both and try again.",
        "inactive": "This account is inactive.",
    }


class SignupForm(BootstrapFormMixin, UserCreationForm):
    full_name = forms.CharField(max_length=150, min_length=3, label="Full name")
    email = forms.EmailField(label="Email address")
    photo = forms.ImageField(
        required=False,
        label="Profile photo",
        validators=[validate_profile_image],
        widget=forms.FileInput(attrs=PHOTO_ATTRS),
        help_text="Optional. JPG, JPEG, PNG or WEBP, up to 2 MB.",
    )

    class Meta:
        model = User
        fields = ("full_name", "username", "email", "password1", "password2", "photo")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].help_text = "At least 8 characters. Avoid common or all-numeric passwords."
        self.fields["password2"].help_text = ""
        self.fields["password2"].widget.attrs["data-match"] = "id_password1"
        self.fields["username"].help_text = "Letters, digits and @/./+/-/_ only."

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name, user.last_name = split_full_name(self.cleaned_data["full_name"])
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            photo = self.cleaned_data.get("photo")
            if photo:
                profile = user.profile
                profile.photo = photo
                profile.save()
        return user


class ProfileEditForm(BootstrapFormMixin, forms.ModelForm):
    full_name = forms.CharField(max_length=150, min_length=3, label="Full name")
    email = forms.EmailField(label="Email address")
    photo = forms.ImageField(
        required=False,
        label="Profile photo",
        validators=[validate_profile_image],
        widget=forms.FileInput(attrs=PHOTO_ATTRS),
        help_text="Upload a new image to replace your current photo. JPG, JPEG, PNG or WEBP, up to 2 MB.",
    )

    class Meta:
        model = Profile
        fields = ("full_name", "email", "program", "bio", "photo")
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["full_name"].initial = self.user.get_full_name()
        self.fields["email"].initial = self.user.email
        self.order_fields(["full_name", "email", "program", "bio", "photo"])

    def clean_full_name(self):
        name = " ".join(self.cleaned_data["full_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Another account already uses this email address.")
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        self.user.first_name, self.user.last_name = split_full_name(self.cleaned_data["full_name"])
        self.user.email = self.cleaned_data["email"]
        if commit:
            self.user.save()
            profile.save()
        return profile
