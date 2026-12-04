"""Place the two lab windows side by side and reduce the console font."""
import argparse
import ctypes
from ctypes import wintypes
import time

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
kernel32.GetConsoleWindow.restype = wintypes.HWND
kernel32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
kernel32.CreateFileW.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
user32.IsWindowVisible.argtypes = (wintypes.HWND,)
user32.MoveWindow.argtypes = (wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.BOOL)


class Coord(ctypes.Structure):
    _fields_ = [('X', ctypes.c_short), ('Y', ctypes.c_short)]


class ConsoleFont(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.ULONG), ('nFont', wintypes.DWORD), ('dwFontSize', Coord),
                ('FontFamily', wintypes.UINT), ('FontWeight', wintypes.UINT), ('FaceName', wintypes.WCHAR * 32)]


kernel32.SetCurrentConsoleFontEx.argtypes = (wintypes.HANDLE, wintypes.BOOL, ctypes.POINTER(ConsoleFont))


def console_window(pid):
    kernel32.FreeConsole()
    if not kernel32.AttachConsole(pid):
        raise ctypes.WinError(ctypes.get_last_error())
    handle = kernel32.CreateFileW('CONOUT$', 0xC0000000, 3, None, 3, 0, None)
    font = ConsoleFont(ctypes.sizeof(ConsoleFont), 0, Coord(0, 12), 54, 400, 'Consolas')
    if not kernel32.SetCurrentConsoleFontEx(handle, False, ctypes.byref(font)):
        raise ctypes.WinError(ctypes.get_last_error())
    kernel32.CloseHandle(handle)
    hwnd = kernel32.GetConsoleWindow()
    kernel32.FreeConsole()
    return hwnd


def process_window(pid):
    found = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def place(bot_pid, client_pid):
    user32.SetProcessDPIAware()
    deadline = time.monotonic() + 30
    while not (game := process_window(client_pid)) and time.monotonic() < deadline:
        time.sleep(.5)
    if not game:
        raise RuntimeError('The Ragnarok client did not open a visible window.')
    console = console_window(bot_pid)
    if not console:
        raise RuntimeError('The OpenKore console window was not found.')
    rect = wintypes.RECT()
    if not user32.SystemParametersInfoW(48, 0, ctypes.byref(rect), 0):
        raise ctypes.WinError(ctypes.get_last_error())
    width, height = rect.right - rect.left, rect.bottom - rect.top
    game_width = min(1040, width // 2 + 80)
    user32.MoveWindow(game, rect.left, rect.top, game_width, min(820, height), True)
    user32.MoveWindow(console, rect.left + game_width, rect.top, width - game_width, height, True)
    print('Game and OpenKore windows positioned side by side.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bot_pid', type=int)
    parser.add_argument('client_pid', type=int)
    args = parser.parse_args()
    place(args.bot_pid, args.client_pid)
