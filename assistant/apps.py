from assistant import store, system


def open_entry(name, entries, opener=None):
    wanted = name.strip().lower()
    match = next((key for key in entries if key.lower() == wanted), None) if wanted else None
    if not match:
        store.log("open refused", name=name)
        return False, f"{name or 'That'} is not on the list of things I may open."
    (opener or system.open_target)(entries[match])
    store.log("opened", name=match, target=entries[match])
    return True, f"Opened {match}."
