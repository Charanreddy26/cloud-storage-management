from django import forms

class UploadForm(forms.Form):
    file = forms.FileField(label="Choose a file", help_text="Maximum size 5 MiB. Files are encrypted after upload.")
