"""Read-only identity of the selected UI Automation document tab."""
def selected_tab(hwnd):
    if not hwnd:
        return None
    try:
        import psutil
        from pywinauto import Application
        window = Application(backend="uia").connect(handle=hwnd, timeout=1).window(handle=hwnd)
        selected = []
        for tab in window.descendants(control_type="TabItem")[:64]:
            try:
                if tab.is_visible() and tab.iface_selection_item.CurrentIsSelected:
                    raw = tab.element_info.element
                    pid = int(raw.CurrentProcessId)
                    selected.append({"pid": pid, "started": psutil.Process(pid).create_time(),
                                     "runtime_id": list(raw.GetRuntimeId())})
            except Exception:
                continue
        return selected[0] if len(selected) == 1 and selected[0]["runtime_id"] else None
    except Exception:
        return None

def document_state(hwnd):
    """Read the single visible document; no selection, input, or clipboard action."""
    if not hwnd:
        return None
    try:
        import psutil
        from pywinauto import Application
        window = Application(backend="uia").connect(handle=hwnd, timeout=1).window(handle=hwnd)
        documents = [item for item in window.descendants(control_type="Document") if item.is_visible()]
        if len(documents) != 1:
            return None
        document = documents[0]
        raw = document.element_info.element
        pid = int(raw.CurrentProcessId)
        text = document.iface_text.DocumentRange.GetText(12000)
        return {"pid": pid, "started": psutil.Process(pid).create_time(),
                "runtime_id": list(raw.GetRuntimeId()), "tab": selected_tab(hwnd), "text": text}
    except Exception:
        return None

def tab_ids(hwnd):
    """Read tab identities without retrieving document content."""
    if not hwnd:
        return None
    try:
        from pywinauto import Application
        window = Application(backend="uia").connect(handle=hwnd, timeout=1).window(handle=hwnd)
        tabs = window.descendants(control_type="TabItem")[:64]
        return {tuple(tab.element_info.element.GetRuntimeId()) for tab in tabs if tab.is_visible()}
    except Exception:
        return None

def select_document(hwnd, identity):
    """Select the entire document only in the previously verified foreground tab."""
    try:
        from pywinauto import Application
        from core.automation import _is_front
        if not _is_front(hwnd) or selected_tab(hwnd) != identity:
            return False
        window = Application(backend="uia").connect(handle=hwnd, timeout=1).window(handle=hwnd)
        documents = [item for item in window.descendants(control_type="Document") if item.is_visible()]
        if len(documents) != 1:
            return False
        document = documents[0]
        document.set_focus()
        if not _is_front(hwnd) or selected_tab(hwnd) != identity:
            return False
        full = document.iface_text.DocumentRange
        full.Select()
        selection = document.iface_text.GetSelection()
        if selection.Length != 1:
            return False
        selected = selection.GetElement(0)
        return (selected.CompareEndpoints(0, full, 0) == 0 and selected.CompareEndpoints(1, full, 1) == 0
                and _is_front(hwnd) and selected_tab(hwnd) == identity)
    except Exception:
        return False
