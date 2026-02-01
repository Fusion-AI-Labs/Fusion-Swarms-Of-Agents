#!/bin/bash
# Install the native messaging host for Chrome/Chromium
# Run this once after loading the extension

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MANIFEST="$SCRIPT_DIR/com.fusionswarms.server.json"

# Update the path in the manifest to point to this machine's actual location
sed -i "s|\"path\":.*|\"path\": \"$SCRIPT_DIR/server-control.sh\",|" "$MANIFEST"

# Chrome native messaging hosts directory
CHROME_DIR="$HOME/.config/google-chrome/NativeMessagingHosts"
CHROMIUM_DIR="$HOME/.config/chromium/NativeMessagingHosts"

for DIR in "$CHROME_DIR" "$CHROMIUM_DIR"; do
  mkdir -p "$DIR"
  cp "$MANIFEST" "$DIR/com.fusionswarms.server.json"
  echo "Installed to $DIR"
done

echo "Done. Restart Chrome/Chromium for changes to take effect."
