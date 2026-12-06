from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

User = get_user_model()


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Username or email",
        widget=forms.TextInput(attrs={"class": "input", "placeholder": "you@example.com", "autofocus": True}),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "input", "placeholder": "Your password"}),
    )


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Reminders are sent here.")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({"class": "input", "placeholder": "Pick a username"})
        self.fields["email"].widget.attrs.update({"class": "input", "placeholder": "you@example.com"})
        self.fields["password1"].widget.attrs.update({"class": "input", "placeholder": "At least 8 characters"})
        self.fields["password2"].widget.attrs.update({"class": "input", "placeholder": "Repeat password"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email
