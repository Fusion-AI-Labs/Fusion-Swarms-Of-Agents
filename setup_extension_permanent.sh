#!/bin/bash

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Fusion Swarms Browser Extension Setup ===${NC}"
echo "This script will help you set up the browser extension permanently so it doesn't disappear."

# 1. Ensure permissions
echo -e "\n${YELLOW}[Step 1] Setting up permissions...${NC}"
chmod +x browser-extension/native-host/*.sh
echo "Permissions set."

# 2. Instructions for Browser
echo -e "\n${YELLOW}[Step 2] Browser Configuration${NC}"
echo "To make the extension permanent, you must load it as an 'Unpacked Extension'."
echo "Please follow these steps NOW:"
echo "  1. Open Chrome/Chromium/Brave."
echo "  2. Go to ${GREEN}chrome://extensions${NC}"
echo "  3. Toggle 'Developer mode' (top right) to ON."
echo "  4. Click 'Load unpacked' (top left)."
echo "  5. Select this folder: ${GREEN}$(pwd)/browser-extension${NC}"
echo ""
echo -e "${RED}IMPORTANT:${NC} Once loaded, look for the ID in the extension card (e.g., 'ID: abcdef...')."
echo "Copy that ID."

# 3. Get ID
echo ""
read -p "Enter the Extension ID you copied (or press Enter to keep default): " EXT_ID

if [ ! -z "$EXT_ID" ]; then
    # Validate format (basic check)
    if [[ ! "$EXT_ID" =~ ^[a-z]{32}$ ]]; then
        echo -e "${YELLOW}Warning: ID usually consists of 32 lowercase letters. Proceeding anyway.${NC}"
    fi
    
    MANIFEST="browser-extension/native-host/com.fusionswarms.server.json"
    echo "Updating $MANIFEST with ID: $EXT_ID"
    
    # Use jq if available, otherwise sed (which is messier with JSON but standard)
    # We'll use a precise sed regex to replace the string inside the array
    sed -i "s|chrome-extension://[a-z]*/|chrome-extension://$EXT_ID/|" "$MANIFEST"
    
    echo "Manifest updated."
else
    echo "Keeping existing ID configuration."
fi

# 4. Install Native Host
echo -e "\n${YELLOW}[Step 3] Installing Native Messaging Host...${NC}"
./browser-extension/native-host/install.sh

echo -e "\n${BLUE}=== Setup Complete ===${NC}"
echo "You may need to restart your browser for the Native Host changes to take effect."
echo "The extension should now be permanent and able to start/stop the server."
