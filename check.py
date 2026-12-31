"""Install-time checks. Do not query or create real keyring entries."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from transfer_language import tr

if sys.version_info < (3, 11):
    sys.exit(tr("Transfer benötigt Python 3.11 oder neuer."))
try:
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Secret", "1")
    from gi.repository import Gtk, Secret
    import paramiko
except (ImportError, ValueError) as error:
    sys.exit(tr('Fehlende Laufzeitkomponente: {error}. Siehe README.md.').format(error=error))
if Gtk.get_minor_version() < 8:
    sys.exit(tr("Transfer benötigt GTK 4.8 oder neuer."))
print(tr('GTK 4.{minor}, libsecret und Paramiko {version} verfügbar.').format(minor=Gtk.get_minor_version(), version=paramiko.__version__))
try:
    import smbc
except ImportError:
    print(tr("NAS-Funktion nicht verfügbar. Für SMB bitte python3-smbc (PySMBC) installieren."))
