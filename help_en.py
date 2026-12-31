"""English offline help. Topic identifiers also drive context-sensitive F1 help."""

TOPICS = {
    "start": ("Getting started", "go-home", [
        ("Add a connection", "Choose “＋ Connection”. Give the profile a name you will recognize in the list. Choose a protocol supported by your provider or NAS."),
        ("Check access", "Choose “Test connection”. Progress and results appear above the buttons. Green confirms read access. Red explains what went wrong. The test ends in the “Disconnected” state. After a successful test, choose “Save”, then “Connect”."),
        ("Transfer files", "Select the profile and click “Connect”. Your computer is on the left and the server is on the right. Open the destination folder first, then select the files in the other pane."),
        ("Choose a direction", "Use → to upload and ← to download. Check the destination path and every item marked “Replace” before confirming."),
        ("Change the language", "Open the menu and choose “Language / Sprache”. Select System, Deutsch or English and save. Close and reopen Transfer to apply the change to the app and help."),
    ]),
    "GitHub": ("GitHub", "folder-remote", [
        ("Choose a repository", "Choose “＋ Connection”, then “GitHub”. Enter owner/repository or the GitHub URL. Try reading octocat/Hello-World without a token. A new repository needs an initial commit, for example a README."),
        ("Branch and folder", "Leave Branch blank to use the default branch, or enter an existing branch such as feature/docs. Use / as the starting folder to open the whole repository."),
        ("Create a token", "On GitHub, go to Settings → Developer settings → Personal access tokens → Fine-grained tokens. Select only the repository you need. For private files, give Contents read access. For uploads, choose “Read and write”. Paste the token into “GitHub token”."),
        ("Review the commit", "Select files on the left and click →. Check the repository, branch and files before choosing “Create commit”. Changes may become public and trigger workflows. Check hidden files such as .env for secrets too."),
        ("Limits", "Each upload groups changes into one commit. Transfer does not synchronize Git history. Empty folders, .git directories and symbolic links are skipped. The limit is 100 MiB per file. Renaming and deleting are disabled for GitHub."),
        ("Upload rejected", "If the branch changed, review the upload again. Check token permissions and branch rules if access is denied. Workflow files may require additional permissions."),
    ]),
    "Nextcloud": ("Nextcloud · WebDAV", "folder-remote", [
        ("Cloud address", "Choose “＋ Connection”, then “Nextcloud”. Enter the HTTPS URL of your installation, such as https://cloud.example.org/nextcloud. Use the final URL without redirects. Public share links are unsupported."),
        ("Use the WebDAV URL", "Alternatively, copy the WebDAV URL from Files → Files settings in Nextcloud, for example https://cloud.example.org/remote.php/dav/files/demo/. Enter subfolders separately in “Starting folder”. Use / to open your files."),
        ("Create an app password", "In Nextcloud, open Personal settings → Security. Under Devices & sessions, create an app password for Transfer. Enter your login name and the app password in Transfer. You can revoke this password individually in Nextcloud."),
        ("Transfer files", "Test the connection, save the profile and click “Connect”. Your files appear on the right. Use → to upload and ← to download. Delete folders directly in Nextcloud to avoid accidentally deleting their contents."),
    ]),
    "SMB": ("NAS over SMB", "network-server", [
        ("Set up a share", "Choose “＋ Connection”, then “NAS (SMB)”. Enable the SMB service on your Synology or other NAS. Use a trusted network or a VPN."),
        ("Example for smb://nas.local/Photos/Trips", "NAS address      nas.local\nPort             445\nShare            Photos\nStarting folder  /Trips"),
        ("Choose a starting folder", "Use / to open the entire share. Enter “Photos” only in the “Share” field. You can create separate profiles for additional shares."),
        ("Sign in", "Use a NAS account with access to the share. If needed, enter the username as DOMAIN\\username. Test the connection, save the profile and click “Connect”."),
    ]),
    "SFTP": ("SFTP", "changes-prevent", [
        ("Enter a server", "Choose “SFTP” to transfer files over SSH. Enter only the hostname or IP address. The default port is 22. Use a different port if your provider specifies one."),
        ("Verify the SSH key", "On your first connection, Transfer displays the SHA-256 fingerprint. Compare it with the one supplied by your provider or administrator. Confirm only if they match exactly."),
        ("Host key changed", "Transfer blocks the connection if the saved key has changed. Ask the server operator why it changed. Create a new profile only after independently verifying the new key."),
    ]),
    "FTPS": ("FTPS", "network-wired", [
        ("FTP with explicit TLS", "Choose “FTPS”. Enter the server name shown on the certificate. The default port is 21. Transfer uses passive mode and encrypts the data connection too."),
        ("Requirements", "The server must support explicit TLS and MLSD directory listings. Plain FTP and implicit FTPS on port 990 are unsupported."),
        ("Certificate rejected", "Check the server name, system clock and certificate validity. Contact the operator if the certificate chain is invalid."),
    ]),
    "files": ("Files & folders", "folder", [
        ("Open a folder", "Double-click a folder to open it. Click the path above the file list to enter an absolute path such as /Documents."),
        ("Select multiple files", "Hold Ctrl to select individual files or Shift to select a range. Drag the selection to the other pane or use the arrow button."),
        ("Transfer folders", "Transfers include subfolders and hidden files. Symbolic links are skipped. Review the list before confirming."),
        ("Rename and delete", "Right-click to create, rename or delete files and folders. Deletion is permanent and applies to the item you clicked. Folders must be empty."),
    ]),
    "jobs": ("Transfers", "document-send", [
        ("Review uploads and downloads", "Check the profile, destination folder, file count and size. “New” creates a file or folder. “Replace” overwrites an existing file. Choose “Cancel” to discard the job before it starts."),
        ("Track progress", "The Transfers panel shows the current file and progress. Click the small arrow on the right to open the queue."),
        ("Cancel and retry", "Click × to stop the current job. Completed files remain in place. “Retry” reconnects to the server. Review the proposed list again."),
    ]),
    "profiles": ("Saved servers", "dialog-password", [
        ("Check that a profile was saved", "After saving, the dialog closes, the profile is selected and “Connection saved” appears at the bottom. If the dialog stays open, check the message above the buttons."),
        ("Edit a profile", "Disconnect and select the profile in the list. Choose “Edit server” from the menu. Check the new settings with “Test connection”, then save."),
        ("Remove a profile", "After disconnecting, choose “Remove server” from the menu. This removes the profile from your keyring. Files on the server remain untouched."),
        ("Passwords and keyring", "Transfer uses Secret Service to store credentials in your account’s keyring. The profile name is visible. Choose a name without sensitive information."),
    ]),
    "errors": ("Troubleshooting", "dialog-information", [
        ("Sign-in failed", "Check the protocol, port, username and password. For a NAS, enter the address and share in separate fields. Try / as the starting folder if you have read access there."),
        ("Keyring unavailable", "Unlock your desktop session’s keyring. Check that a Secret Service such as GNOME Keyring is running. NAS connections also require PySMBC."),
        ("Reading works but writing fails", "The connection test checks read access. Except on GitHub, the destination folder must allow creating and renaming temporary files. SFTP requires the posix-rename extension to replace files."),
        ("Source or destination changed", "Refresh both folders and review the selection again. A lost connection may leave temporary files starting with .transfer-."),
    ]),
    "cli": ("Command line", "utilities-terminal", [
        ("Prepare an upload", "Open a terminal in the folder containing your file. Replace the profile name, source file and existing destination folder with your own values."),
        ("Example", 'transfer upload --profile "My website" --source ./index.html --target /htdocs'),
        ("Confirm in the window", "The command opens Transfer in your graphical session. The upload starts only after you confirm. Repeat --source for multiple files. For a NAS, --target is relative to the share."),
        ("Result", "Exit code 0 means success, 1 means an error and 2 means cancellation or invalid arguments. Run transfer upload --help to see the options."),
    ]),
}
