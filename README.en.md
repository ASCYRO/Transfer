# Transfer

[Deutsch](README.md) · **English**

A file transfer client for Linux with support for SFTP, FTPS, NAS devices, GitHub and Nextcloud.

**[Release 0.6.0](https://github.com/ASCYRO/Transfer/releases/tag/v0.6.0)** · [Installation](#installation) · [Screenshots](#screenshots) · [Building packages](#building-packages) · [Tests](#tests)

Transfer shows local files on the left and the connected server on the right. Select files or folders and drag them to the other pane. Before the transfer starts, you can review which files will be added or replaced. You confirm each upload in the app.

![Local files and an SFTP server side by side in Transfer](docs/images/transfer-hell-en.png)

## Language

Transfer 0.6.0 uses your system language by default. Choose **Language / Sprache** in the menu, select **English**, **Deutsch** or **System**, then save and reopen Transfer. The interface and searchable offline help use the same language. Press **F1** in a connection dialog to open the relevant guide.

![Language settings in Transfer](docs/images/transfer-language-en.png)

## Installation

Transfer runs as a standalone Linux application. The links below download packages directly from the GitHub release. These locally built packages have no separate package signatures and do not add an update repository.

| System | Download version 0.6.0 |
| --- | --- |
| Debian and Ubuntu | [Download the DEB](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/ascyro-transfer_0.6.0-1_all.deb) |
| Fedora | [Download the RPM](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/ascyro-transfer-0.6.0-1.noarch.rpm) |
| Other Linux distributions | [Download the TAR.XZ archive with the installation script](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/transfer-0.6.0.tar.xz) |

Save [SHA256SUMS](https://github.com/ASCYRO/Transfer/releases/download/v0.6.0/SHA256SUMS) in the same folder as your download. Run `sha256sum --ignore-missing -c SHA256SUMS` there to verify the files. When updating, use the same installation method whenever possible.

## Debian and Ubuntu

Open a terminal in the download folder and install the DEB with APT. APT resolves the package dependencies for you.

```sh
sudo apt install ./ascyro-transfer_0.6.0-1_all.deb
```

To uninstall, run `sudo apt remove ascyro-transfer`.

## Fedora

```sh
sudo dnf install ./ascyro-transfer-0.6.0-1.noarch.rpm
```

The RPM uses Fedora package names. To uninstall, run `sudo dnf remove ascyro-transfer`.

## Other Linux distributions and per-user installation

You need Python 3.11 or later at `/usr/bin/python3`, PyGObject, GTK 4.8 or later, libsecret with GObject Introspection, Paramiko 2.12 or later, CA certificates, SVG support and Adwaita icons. Your graphical D-Bus session must provide a Secret Service that you can unlock, such as GNOME Keyring. A full GNOME desktop is optional.

```sh
tar -xf transfer-0.6.0.tar.xz
cd transfer-0.6.0
./install-user.sh
```

The installer checks the Python dependencies and installs Transfer for your account only. To try it without installing, run `/usr/bin/python3 -IB main.py` from the extracted folder.

To uninstall, run `~/.local/opt/ascyro-transfer/uninstall-user.sh`. Saved profiles stay in your keyring. To delete specific profiles, choose **Remove server** before uninstalling.

## In-app help

Open the offline help with the question mark button, the menu or **F1**. In the connection dialog, **F1** opens the guide for the selected connection type. Press **Ctrl+F** to search. **Esc** clears the search first, then closes help.

## GitHub and Nextcloud

Choose **＋ Connection** and select the service. Press **F1** for setup instructions. Transfer stores the profile and its token or app password in your keyring.

Choose **Test connection**. The result above the buttons tells you whether Transfer can read the starting folder. This test does not check write access. Choose **Save**, then **Connect**.

### GitHub

Enter `owner/repository` or the GitHub URL in the Repository field. Leave Branch blank to use the default branch. The repository must already contain a commit.

You can read public repositories without a token. For private content, use a fine-grained personal access token with **Contents** permission for the selected repository. Enable write access for uploads.

Before choosing **Create commit**, check the branch and review all files, including hidden files, for secrets. Each upload that changes files creates one commit and may trigger workflows. Transfer does not synchronize Git history. Files are limited to 100 MiB each. Empty directories, symbolic links and `.git` directories are excluded.

### Nextcloud

Enter the HTTPS base URL including the installation path, or use the WebDAV URL from Files settings. Create an app password under **Personal settings → Security**. Enter your login name and app password. Choose a starting folder relative to your account root, such as `/Photos`. To delete folders, use Nextcloud directly.

## Saving a NAS share

1. Open **＋ Connection** and select **NAS (SMB)**.
2. Name the profile, for example **Family NAS**. Enter only the device name or IP address in the NAS address field. The default port is 445.
3. For `smb://nas.local/Photos/Trips`, enter `nas.local` as the address, `Photos` as the share and `/Trips` as the starting folder. Use `/` to open the root of the share.
4. Enter your NAS username and password. To include a domain, use `DOMAIN\username`. Choose **Test connection** to check read access, then **Save**.
5. Select the profile and choose **Connect**. You can save a separate profile for each share.

SMB requires PySMBC (`python3-smbc` on Debian and Fedora) and an active SMB service on the NAS. You do not need to mount the share. Transfer does not enforce SMB encryption. **Use SMB only on a trusted network or over a VPN.** All paths, including the value of `--target`, are relative to the selected share.

## Starting Transfer and connecting to a server

Launch Transfer from the application menu or run `transfer`. For a per-user installation, run `~/.local/bin/transfer`. If you have multiple versions installed, check `transfer --version`. Your desktop may prefer the per-user menu entry.

### SFTP and FTPS

Choose **＋ Connection**. Enter a profile name, a hostname without a URL scheme, the port, your username and password, and absolute paths for the starting folders. **Test connection** also checks whether the remote folder is readable.

- **SFTP** — On first connection, compare the SHA256 fingerprint with the one supplied by the server administrator. Transfer blocks changed host keys. Verify the new key independently before creating a new profile. Replacing existing files requires the OpenSSH `posix-rename` extension.
- **FTPS** — Transfer uses explicit TLS, passive data connections and MLSD.

The server must allow temporary files and renaming.

### Saved credentials

The profile name is visible as a keyring label. Transfer stores the server, share, username, password, paths and SSH fingerprint in the secret value. Use a protected GNOME login keyring. Other applications with access to the same unlocked keyring can retrieve secrets. Upload confirmation applies only within Transfer and cannot prevent other programs running under your account from accessing them.

### Working with files

Double-click a folder to open it. Click the path to enter a location directly. Select multiple items and use the arrows or drag them between panes. Right-click an item for file actions. **Deleting the clicked item is permanent.**

Folder transfers include hidden files and skip symbolic links. Review the list before confirming. Files already transferred remain in place if a job stops early. A lost connection may leave temporary files starting with `.transfer-`. Retrying reconnects and asks you to review the list again.

## Uploading from the command line

```sh
transfer upload --profile "My website" --source ./index.html --source ./Images --target /htdocs
```

Replace the example profile and paths with your own. The destination folder must already exist. After you confirm in the graphical window, Transfer uploads `/htdocs/index.html` and `/htdocs/Images` with its contents.

Each job opens a separate Transfer instance in your graphical session. Confirmation is always required. The JSON response contains `status` and `message`. Exit codes are `0` for success, `1` for an error and `2` for cancellation or invalid arguments.

If you installed Transfer for your account and `~/.local/bin` is missing from your `PATH`, use `~/.local/bin/transfer` as the command.

## Building packages

Run `./package.sh "$PWD/dist"` to build the archive. With `dpkg-deb` and `rpmbuild` available, the script also builds the DEB and RPM respectively. You also need Bash, GNU tar, xz, desktop-file-utils and appstreamcli. In the output folder, run `sha256sum -c SHA256SUMS` to verify the packages.

## Tests

Run `./test.sh "$PWD/qa"` to test Transfer with Xvfb, a separate D-Bus session, a temporary home directory, a test keyring and local test servers. The tests also require python3-pil, openssl, xauth and xvfb. Screenshots with sample data are saved in `qa/`.

## Screenshots

| Setting up connections | Managing files |
| --- | --- |
| ![GitHub repository and branch selection](docs/images/transfer-github-en.png) | ![Transfer in dark mode](docs/images/transfer-dunkel-en.png) |
| ![Nextcloud over WebDAV](docs/images/transfer-nextcloud-en.png) | ![Successful connection test with sample data](docs/images/transfer-test-en.png) |
| ![Saving a NAS share](docs/images/transfer-nas-en.png) | ![NAS shares in the help viewer](docs/images/transfer-hilfe-nas-en.png) |

![Built-in offline help](docs/images/transfer-hilfe-en.png)

## Project

ASCYRO, Mario Gerloff · [Transfer for Linux](https://ascyro.de/transfer-en.html)

## License

Transfer is available under the [MIT License](LICENSE). You may use, modify and redistribute it. Keep the copyright and license notices with your copies. The AppStream metadata is licensed under CC0-1.0. Third-party dependencies retain their respective licenses.

Copyright © 2026 Mario Gerloff
