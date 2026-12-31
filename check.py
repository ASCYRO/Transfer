"""Install-time checks. Do not query or create real keyring entries."""
import sys

if sys.version_info < (3, 11):
    sys.exit("Transfer benötigt Python 3.11 oder neuer.")
try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Secret", "1")
    from gi.repository import Gtk, Secret
    import paramiko
except (ImportError, ValueError) as error:
    sys.exit(f"Fehlende Laufzeitkomponente: {error}. Siehe README.md.")
if Gtk.get_minor_version() < 8:
    sys.exit("Transfer benötigt GTK 4.8 oder neuer.")
print(f"GTK 4.{Gtk.get_minor_version()}, libsecret und Paramiko {paramiko.__version__} verfügbar.")
try:
    import smbc
except ImportError:
    print("NAS-Funktion nicht verfügbar. Für SMB bitte python3-smbc (PySMBC) installieren.")
