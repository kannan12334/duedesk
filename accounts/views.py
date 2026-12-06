from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import LoginForm, RegisterForm

User = get_user_model()


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Welcome to DueDesk, " + user.username + "! Add your first recurring expense to get started.")
        return redirect("dashboard")

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = LoginForm(request.POST or None)
    error_message = ""

    next_url = request.POST.get("next") or request.GET.get("next") or ""

    if request.method == "POST" and form.is_valid():
        typed_text = form.cleaned_data["username"].strip()
        password = form.cleaned_data["password"]

        if "@" in typed_text:
            found_user = User.objects.filter(email__iexact=typed_text).first()
        else:
            found_user = User.objects.filter(username__iexact=typed_text).first()

        username = typed_text
        if found_user is not None:
            username = found_user.username

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard")

        error_message = "Please enter a correct username/email and password."

    context = {"form": form, "error_message": error_message, "next_url": next_url}
    return render(request, "accounts/login.html", context)


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")
