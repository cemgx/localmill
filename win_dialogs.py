"""
Deadlock-free native Windows file & folder dialogs using pure Win32 / COM via ctypes.

Why this exists:
Calling WinForms OpenFileDialog or pywebview's js_api bridge from worker threads
can deadlock Python's GIL against the WinForms STA UI thread. Using Win32 ctypes
in a dedicated COM STA thread releases the GIL during the native modal dialog and
never calls back into pythonnet or WinForms.Invoke.
"""

import os
import re
import ctypes
from ctypes import wintypes

if os.name == "nt":
    _comdlg32 = ctypes.windll.comdlg32
    _ole32 = ctypes.windll.ole32
    _shell32 = ctypes.windll.shell32
    _user32 = ctypes.windll.user32

    OFN_ALLOWMULTISELECT = 0x00000200
    OFN_PATHMUSTEXIST = 0x00000800
    OFN_FILEMUSTEXIST = 0x00001000
    OFN_NOCHANGEDIR = 0x00000008
    OFN_EXPLORER = 0x00080000

    COINIT_APARTMENTTHREADED = 0x2
    COINIT_DISABLE_OLE1DDE = 0x4
    CLSCTX_INPROC_SERVER = 0x1
    FOS_PICKFOLDERS = 0x00000020
    FOS_FORCEFILESYSTEM = 0x00000040
    FOS_PATHMUSTEXIST = 0x00000800
    SIGDN_FILESYSPATH = 0x80058000

    class OPENFILENAMEW(ctypes.Structure):
        _fields_ = [
            ("lStructSize", wintypes.DWORD),
            ("hwndOwner", wintypes.HWND),
            ("hInstance", wintypes.HINSTANCE),
            ("lpstrFilter", wintypes.LPCWSTR),
            ("lpstrCustomFilter", wintypes.LPWSTR),
            ("nMaxCustFilter", wintypes.DWORD),
            ("nFilterIndex", wintypes.DWORD),
            ("lpstrFile", wintypes.LPWSTR),
            ("nMaxFile", wintypes.DWORD),
            ("lpstrFileTitle", wintypes.LPWSTR),
            ("nMaxFileTitle", wintypes.DWORD),
            ("lpstrInitialDir", wintypes.LPCWSTR),
            ("lpstrTitle", wintypes.LPCWSTR),
            ("Flags", wintypes.DWORD),
            ("nFileOffset", wintypes.WORD),
            ("nFileExtension", wintypes.WORD),
            ("lpstrDefExt", wintypes.LPCWSTR),
            ("lCustData", wintypes.LPARAM),
            ("lpfnHook", ctypes.c_void_p),
            ("lpTemplateName", wintypes.LPCWSTR),
            ("pvReserved", ctypes.c_void_p),
            ("dwReserved", wintypes.DWORD),
            ("FlagsEx", wintypes.DWORD),
        ]

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

        @classmethod
        def from_str(cls, s: str):
            s = s.strip("{}").replace("-", "")
            d1 = int(s[0:8], 16)
            d2 = int(s[8:12], 16)
            d3 = int(s[12:16], 16)
            d4 = (ctypes.c_ubyte * 8)(*[int(s[16 + i * 2:18 + i * 2], 16) for i in range(8)])
            return cls(d1, d2, d3, d4)

    CLSID_FileOpenDialog = GUID.from_str("{DC1C5A9C-E88A-4dde-A5A1-60F82A20AEF7}")
    IID_IFileOpenDialog = GUID.from_str("{d57c7288-d4ad-4768-be02-9d969532d960}")
    IID_IShellItem = GUID.from_str("{43826d1e-e718-42ee-bc55-a1e261c37bfe}")

    _comdlg32.GetOpenFileNameW.argtypes = [ctypes.POINTER(OPENFILENAMEW)]
    _comdlg32.GetOpenFileNameW.restype = wintypes.BOOL

    _ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    _ole32.CoInitializeEx.restype = ctypes.HRESULT
    _ole32.CoUninitialize.argtypes = []
    _ole32.CoUninitialize.restype = None
    _ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(GUID), ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p),
    ]
    _ole32.CoCreateInstance.restype = ctypes.HRESULT
    _ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    _ole32.CoTaskMemFree.restype = None

    _shell32.SHCreateItemFromParsingName.argtypes = [
        wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p),
    ]
    _shell32.SHCreateItemFromParsingName.restype = ctypes.HRESULT


def build_win32_filter(filter_str: str, all_files_label: str = "All Files (*.*)") -> str:
    """Convert 'Images (*.png;*.jpg)' into Win32 double-null-terminated filter string."""
    parts = []
    if filter_str and "(*.*)" not in filter_str:
        m = re.search(r"\(([^)]+)\)", filter_str)
        pattern = m.group(1).strip() if m else "*.*"
        parts.extend([filter_str, pattern])
    parts.extend([all_files_label, "*.*"])
    return "\0".join(parts) + "\0\0"


def _parse_ofn_buffer(raw_chars: str) -> list[str]:
    """Parse null-separated GetOpenFileNameW output buffer (single or multi-select)."""
    chunks = []
    for seg in raw_chars.split("\0"):
        if not seg:
            break
        chunks.append(seg)
    if not chunks:
        return []
    if len(chunks) == 1:
        return [chunks[0]]
    folder = chunks[0]
    return [os.path.join(folder, name) for name in chunks[1:]]


def pick_files_native(
    multiple: bool = True,
    filter_str: str = "All Files (*.*)",
    all_files_label: str = "All Files (*.*)",
    initial_dir: str = "",
    title: str = "Localmill",
) -> list[str]:
    """Open native Windows Explorer file picker without touching pythonnet/WinForms."""
    if os.name != "nt":
        return []

    init = initial_dir if (initial_dir and os.path.isdir(initial_dir)) else os.path.expanduser("~")
    buf_size = 65536
    file_buf = ctypes.create_unicode_buffer(buf_size)
    flt = build_win32_filter(filter_str, all_files_label)
    flt_buf = ctypes.create_unicode_buffer(flt)

    ofn = OPENFILENAMEW()
    ofn.lStructSize = ctypes.sizeof(OPENFILENAMEW)
    ofn.hwndOwner = None  # Never attach input queue to WinForms UI thread (zero deadlock risk)
    ofn.lpstrFilter = ctypes.cast(flt_buf, wintypes.LPCWSTR)
    ofn.nFilterIndex = 1
    ofn.lpstrFile = ctypes.cast(file_buf, wintypes.LPWSTR)
    ofn.nMaxFile = buf_size
    ofn.lpstrInitialDir = init
    ofn.lpstrTitle = title
    flags = OFN_EXPLORER | OFN_PATHMUSTEXIST | OFN_FILEMUSTEXIST | OFN_NOCHANGEDIR
    if multiple:
        flags |= OFN_ALLOWMULTISELECT
    ofn.Flags = flags

    hr = _ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE)
    did_init = hr in (0, 1)
    try:
        ok = _comdlg32.GetOpenFileNameW(ctypes.byref(ofn))
        if not ok:
            return []
        raw = ctypes.wstring_at(file_buf, buf_size)
        return [p for p in _parse_ofn_buffer(raw) if os.path.isfile(p)]
    finally:
        if did_init:
            _ole32.CoUninitialize()


def _com_vtable_fn(obj_ptr, index, restype, *argtypes):
    vtable = ctypes.cast(obj_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtable[index])


def pick_folder_native(initial_dir: str = "", title: str = "Localmill") -> str:
    """Open modern Windows Vista/10/11 IFileOpenDialog folder picker via COM STA ctypes."""
    if os.name != "nt":
        return ""

    hr = _ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE)
    did_init = hr in (0, 1)
    dialog_ptr = ctypes.c_void_p()
    item_ptr = ctypes.c_void_p()
    init_item = ctypes.c_void_p()

    try:
        res = _ole32.CoCreateInstance(
            ctypes.byref(CLSID_FileOpenDialog),
            None,
            CLSCTX_INPROC_SERVER,
            ctypes.byref(IID_IFileOpenDialog),
            ctypes.byref(dialog_ptr),
        )
        if res != 0 or not dialog_ptr.value:
            return ""

        # IFileDialog vtable indices:
        # 2=Release, 3=Show, 9=SetOptions, 10=GetOptions, 12=SetFolder, 17=SetTitle, 20=GetResult
        get_opts = _com_vtable_fn(dialog_ptr, 10, ctypes.HRESULT, ctypes.POINTER(wintypes.DWORD))
        set_opts = _com_vtable_fn(dialog_ptr, 9, ctypes.HRESULT, wintypes.DWORD)
        set_title = _com_vtable_fn(dialog_ptr, 17, ctypes.HRESULT, wintypes.LPCWSTR)
        set_folder = _com_vtable_fn(dialog_ptr, 12, ctypes.HRESULT, ctypes.c_void_p)
        show_dlg = _com_vtable_fn(dialog_ptr, 3, ctypes.HRESULT, wintypes.HWND)
        get_result = _com_vtable_fn(dialog_ptr, 20, ctypes.HRESULT, ctypes.POINTER(ctypes.c_void_p))

        opts = wintypes.DWORD(0)
        get_opts(dialog_ptr, ctypes.byref(opts))
        set_opts(dialog_ptr, opts.value | FOS_PICKFOLDERS | FOS_FORCEFILESYSTEM | FOS_PATHMUSTEXIST)
        if title:
            set_title(dialog_ptr, title)

        init = initial_dir if (initial_dir and os.path.isdir(initial_dir)) else os.path.expanduser("~")
        if init:
            if _shell32.SHCreateItemFromParsingName(init, None, ctypes.byref(IID_IShellItem), ctypes.byref(init_item)) == 0 and init_item.value:
                set_folder(dialog_ptr, init_item)

        if show_dlg(dialog_ptr, None) != 0:
            return ""

        if get_result(dialog_ptr, ctypes.byref(item_ptr)) != 0 or not item_ptr.value:
            return ""

        # IShellItem vtable: 2=Release, 5=GetDisplayName
        get_name = _com_vtable_fn(item_ptr, 5, ctypes.HRESULT, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p))
        pwstr = ctypes.c_void_p()
        if get_name(item_ptr, SIGDN_FILESYSPATH, ctypes.byref(pwstr)) == 0 and pwstr.value:
            try:
                return ctypes.wstring_at(pwstr.value)
            finally:
                _ole32.CoTaskMemFree(pwstr)
        return ""
    except Exception:
        return ""
    finally:
        for ptr in (init_item, item_ptr, dialog_ptr):
            if ptr.value:
                try:
                    _com_vtable_fn(ptr, 2, wintypes.ULONG)(ptr)
                except Exception:
                    pass
        if did_init:
            _ole32.CoUninitialize()
