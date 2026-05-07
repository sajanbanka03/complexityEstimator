=====================================================
BUSLA UI CHANGES - BACKUP & REVERT INSTRUCTIONS
Created: April 23, 2026
=====================================================

This folder contains backup info for reverting UI changes.

WHAT WAS CHANGED:
-----------------
1. index.html - Complete redesign with new modern layout
2. single.html - Navigation updated (Estimate | Bulk | Upload | Settings)
3. initiative.html - Navigation updated, renamed header to "Bulk Estimation"
4. login.html - Navigation updated
5. upload.html - Navigation updated

TO REVERT ALL CHANGES:
----------------------
Run this single PowerShell command from the complexityEstimator folder:

    .\revert_ui_changes.ps1

Or manually:
1. Copy index.html.bak to templates\index.html
2. Update navigation in each file back to original (see navigation_backup.md)

QUICK GIT REVERT (if using Git):
--------------------------------
    git checkout -- templates/

=====================================================

