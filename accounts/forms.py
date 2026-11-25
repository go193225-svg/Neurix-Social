from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Profile, User


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={"placeholder": "you@example.com"}))
    first_name = forms.CharField(max_length=60, required=False)
    last_name = forms.CharField(max_length=60, required=False)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("That username is taken.")
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data.get("first_name", "")
        user.last_name = self.cleaned_data.get("last_name", "")
        if commit:
            user.save()
            Profile.objects.get_or_create(
                user=user,
                defaults={
                    "display_name": f"{user.first_name} {user.last_name}".strip()
                    or user.username
                },
            )
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(attrs={"placeholder": "Username or email", "autofocus": True})
    )
    password = forms.CharField(widget=forms.PasswordInput(attrs={"placeholder": "Password"}))

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if "@" in value:
            match = User.objects.filter(email__iexact=value).first()
            if match:
                return match.username
        return value


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=60, required=False)
    last_name = forms.CharField(max_length=60, required=False)

    class Meta:
        model = Profile
        fields = ("display_name", "bio", "location", "website", "avatar", "cover", "is_private")
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "maxlength": 500}),
            "display_name": forms.TextInput(attrs={"placeholder": "Your display name"}),
            "location": forms.TextInput(attrs={"placeholder": "City, Country"}),
            "website": forms.URLInput(attrs={"placeholder": "https://your-site.com"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["first_name"].initial = self.instance.user.first_name
            self.fields["last_name"].initial = self.instance.user.last_name

    def clean_avatar(self):
        return self._validate_image(self.cleaned_data.get("avatar"))

    def clean_cover(self):
        return self._validate_image(self.cleaned_data.get("cover"))

    @staticmethod
    def _validate_image(f):
        if not f or not hasattr(f, "content_type"):
            return f
        if f.size > 8 * 1024 * 1024:
            raise forms.ValidationError("Image must be under 8 MB.")
        if f.content_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
            raise forms.ValidationError("Only JPEG, PNG, WEBP or GIF images are allowed.")
        return f

    def save(self, commit=True):
        profile = super().save(commit=False)
        if commit:
            profile.save()
            user = profile.user
            user.first_name = self.cleaned_data.get("first_name", "")
            user.last_name = self.cleaned_data.get("last_name", "")
            user.save(update_fields=["first_name", "last_name"])
        return profile
