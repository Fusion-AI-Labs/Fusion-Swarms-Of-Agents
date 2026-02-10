#!/bin/bash
# =============================================================================
# FUSION SWARMS DOCUMENTATION CLEANUP SCRIPT
# =============================================================================
# WARNING: This script will delete documents from the original Book_Bkup 
# directory that have been successfully organized into the new structure.
#
# USE WITH CAUTION - Review the list before confirming deletion
# =============================================================================

set -e

SOURCE_DIR="/mnt/extradrive1_2/0_Backup_Of_All_Backups/0_Fusion_Swarms_Of_Agents/Backup/Book_Bkup"
DEST_DIR="/mnt/extradrive1_2/0_Backup_Of_All_Backups/0_Fusion_Swarms_Of_Agents/Backup/Organized_Documented_Books"
BACKUP_LIST="/tmp/documents_to_cleanup_$$.txt"

echo "============================================================================="
echo "  FUSION SWARMS - DOCUMENTATION CLEANUP SCRIPT"
echo "============================================================================="
echo ""
echo "Source: $SOURCE_DIR"
echo "Destination: $DEST_DIR"
echo ""

# Generate list of organized documents
echo "Generating list of organized documents..."
find "$DEST_DIR" -type f -name "*.md" ! -name "00_*.md" ! -name "BOOK_INDEX.md" ! -name "README.md" | while read -r file; do
    basename "$file"
done | sort -u > "$BACKUP_LIST"

TOTAL_ORGANIZED=$(wc -l < "$BACKUP_LIST")
echo "Found $TOTAL_ORGANIZED organized documents"
echo ""

# Function to check if file exists in organized structure
check_and_add() {
    local file="$1"
    local basename_file=$(basename "$file")
    
    if grep -qFx "$basename_file" "$BACKUP_LIST"; then
        echo "$file"
    fi
}

export -f check_and_add
export BACKUP_LIST

echo "Scanning for duplicate documents in source directory..."
echo ""

# Find all markdown files that have been organized
echo "Files that can be safely removed (already organized):"
echo "----------------------------------------------------------------------------"
find "$SOURCE_DIR" -type f -name "*.md" -exec bash -c 'check_and_add "$@"' _ {} \; | tee /tmp/cleanup_candidates_$$.txt

TOTAL_CANDIDATES=$(wc -l < /tmp/cleanup_candidates_$$.txt)
echo ""
echo "============================================================================="
echo "  SUMMARY"
echo "============================================================================="
echo "  Total organized documents: $TOTAL_ORGANIZED"
echo "  Candidates for cleanup:    $TOTAL_CANDIDATES"
echo ""

if [ "$TOTAL_CANDIDATES" -eq 0 ]; then
    echo "No duplicate documents found. Nothing to clean up."
    rm -f "$BACKUP_LIST" /tmp/cleanup_candidates_$$.txt
    exit 0
fi

echo "WARNING: This will DELETE $TOTAL_CANDIDATES documents from the source directory."
echo "These documents have been copied to the organized structure."
echo ""
read -p "Do you want to proceed with deletion? (yes/no): " confirm

if [ "$confirm" = "yes" ]; then
    echo ""
    echo "Deleting files..."
    while read -r file; do
        rm -v "$file"
    done < /tmp/cleanup_candidates_$$.txt
    echo ""
    echo "============================================================================="
    echo "  CLEANUP COMPLETE"
    echo "============================================================================="
    echo "Deleted $TOTAL_CANDIDATES duplicate documents."
    echo ""
    echo "Next steps:"
    echo "  1. Review the source directory for any remaining unorganized files"
    echo "  2. Manually clean up empty directories if needed"
    echo "  3. Update your agents to use the new organized structure:"
    echo "     $DEST_DIR"
    echo ""
else
    echo ""
    echo "Cleanup cancelled. No files were deleted."
    echo ""
    echo "To review the list of candidates without deleting:"
    echo "  cat /tmp/cleanup_candidates_$$.txt"
fi

# Cleanup temp files
rm -f "$BACKUP_LIST" /tmp/cleanup_candidates_$$.txt
