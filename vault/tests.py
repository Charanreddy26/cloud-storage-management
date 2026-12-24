from cryptography.fernet import InvalidToken
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from .models import StoredFile
from .crypto import decrypt, encrypt
from .files import safe_name, read_bounded
from django.conf import settings

class VaultTests(TestCase):
    def setUp(self):
        self.alice = get_user_model().objects.create_user("alice", password="not-a-real-password-51")
        self.bob = get_user_model().objects.create_user("bob", password="not-a-real-password-52")
        self.content = b"synthetic file data"
        self.client.force_login(self.alice)

    def upload(self):
        self.client.post(reverse("upload"), {"file": SimpleUploadedFile("test.txt", self.content)})
        return StoredFile.objects.get()

    def test_upload_encrypt_download(self):
        row = self.upload()
        self.assertNotIn(self.content, bytes(row.ciphertext))
        self.assertEqual(row.owner, self.alice)
        self.assertEqual(row.size, len(self.content))
        self.assertContains(self.client.get(reverse("dashboard")), "test.txt")
        response = self.client.get(reverse("download", args=[row.id]))
        self.assertEqual(b"".join(response.streaming_content), self.content)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")

    def test_per_user_authorization(self):
        row = self.upload()
        self.client.force_login(self.bob)
        self.assertNotContains(self.client.get(reverse("dashboard")), "test.txt")
        self.assertEqual(self.client.get(reverse("download", args=[row.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse("delete", args=[row.id])).status_code, 404)
        self.assertTrue(StoredFile.objects.filter(id=row.id).exists())

    def test_delete_is_post_only(self):
        row = self.upload()
        url = reverse("delete", args=[row.id])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertFalse(StoredFile.objects.filter(id=row.id).exists())

    def test_unauthenticated_redirects(self):
        row = self.upload()
        self.client.logout()
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.assertEqual(self.client.get(reverse("download", args=[row.id])).status_code, 302)

    @override_settings(MAX_VAULT_FILE_SIZE=8)
    def test_oversize_rejected(self):
        response = self.client.post(reverse("upload"), {"file": SimpleUploadedFile("big.bin", b"x"*9)}, follow=True)
        self.assertContains(response, "5 MiB or smaller")
        self.assertFalse(StoredFile.objects.exists())

    def test_tampered_ciphertext_rejected(self):
        row = self.upload()
        row.ciphertext = b"tampered"
        row.save()
        self.assertEqual(self.client.get(reverse("download", args=[row.id])).status_code, 409)

    def test_csrf_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertEqual(client.post(reverse("upload"), {}).status_code, 403)

    def test_signup(self):
        self.client.logout()
        response = self.client.post(reverse("signup"), {"username":"new-user", "password1":"strongtest-pass-99", "password2":"strongtest-pass-99"})
        self.assertRedirects(response, reverse("dashboard"))
        self.assertEqual(get_user_model().objects.filter(username="new-user").count(),1)

    def test_helpers(self):
        self.assertEqual(safe_name("../dir/file.txt"), "file.txt")
        with self.assertRaises(ValueError): safe_name("..")
        with self.assertRaises(ValueError): read_bounded([b"123", b"456"], 5)
        token = encrypt(b"example", settings.VAULT_KEY)
        self.assertEqual(decrypt(token, settings.VAULT_KEY), b"example")
        with self.assertRaises(InvalidToken): decrypt(b"invalid", settings.VAULT_KEY)
