def RunSanityCheck(comp, defaults, farm):
    """Return False to cancel. Edit defaults in place to enforce studio policy.

    Called after reading sticky preferences, before displaying the dialog.
    This hook is for initial defaults and preflight, not post-dialog enforcement.
    """
    return True
