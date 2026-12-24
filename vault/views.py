import io
from cryptography.fernet import InvalidToken
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Sum
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .crypto import decrypt, encrypt
from .files import read_bounded, safe_name
from .forms import UploadForm
from .models import StoredFile

def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("dashboard")
    return render(request, "vault/signup.html", {"form": form})

@login_required
def dashboard(request):
    # Limit query to metadata: never fetch encrypted content for the listing.
    rows = StoredFile.objects.filter(owner=request.user).defer("ciphertext")
    query = request.GET.get("q", "")[:120].strip()
    stats = rows.aggregate(total=Sum("size", default=0))
    return render(request, "vault/dashboard.html", {
        "files": rows.filter(name__icontains=query)[:200] if query else rows[:200],
        "count": rows.count(), "total": stats["total"], "query": query, "form": UploadForm(),
    })

@login_required
@require_POST
def upload(request):
    form = UploadForm(request.POST, request.FILES)
    if form.is_valid():
        item = form.cleaned_data["file"]
        try:
            if item.size > settings.MAX_VAULT_FILE_SIZE:
                raise ValueError("File must be 5 MiB or smaller.")
            name = safe_name(item.name)
            content = read_bounded(item.chunks(), settings.MAX_VAULT_FILE_SIZE)
        except ValueError as exc:
            messages.error(request, str(exc))
        else:
            StoredFile.objects.create(owner=request.user, name=name, size=len(content),
                                      ciphertext=encrypt(content, settings.VAULT_KEY))
            messages.success(request, "File uploaded.")
    else:
        messages.error(request, "Choose a non-empty file to upload.")
    return redirect("dashboard")

@login_required
def download(request, file_id):
    item = get_object_or_404(StoredFile.objects.filter(owner=request.user), id=file_id)
    try:
        data = decrypt(bytes(item.ciphertext), settings.VAULT_KEY)
    except InvalidToken:
        return HttpResponse("Cannot decrypt this file. Check the vault key or file integrity.", status=409,
                            content_type="text/plain")
    response = FileResponse(io.BytesIO(data), as_attachment=True, filename=item.name,
                            content_type="application/octet-stream")
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response

@login_required
@require_POST
def delete(request, file_id):
    item = get_object_or_404(StoredFile.objects.filter(owner=request.user), id=file_id)
    item.delete()
    messages.success(request, "File deleted.")
    return redirect("dashboard")
