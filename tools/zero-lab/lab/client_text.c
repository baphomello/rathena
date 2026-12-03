#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>

/* GDI import in the lab build verified by client_text.py. */
enum { SELECT_OBJECT = 0xCC7124, FONT_CACHE_SIZE = 32 };

static unsigned long reported;
static CRITICAL_SECTION fonts_lock;
static struct {
    LOGFONTA original;
    HFONT larger;
} fonts[FONT_CACHE_SIZE];

static int text_height(int height)
{
    if (height >= 10 && height <= 16)
        return height + 2;
    if (height <= -10 && height >= -16)
        return height - 2;
    return height;
}

static void report_font(int previous, int requested, HFONT font)
{
    LOGFONTA measured;
    if (!font || !GetObjectA(font, sizeof(measured), &measured))
        return;
    int pixels = previous < 0 ? -previous : previous;
    unsigned long bit = 1UL << (pixels - 10);
    EnterCriticalSection(&fonts_lock);
    BOOL seen = (reported & bit) != 0;
    reported |= bit;
    LeaveCriticalSection(&fonts_lock);
    if (seen)
        return;
    HANDLE log = CreateFileW(L"lab-font.log", FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                             NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (log == INVALID_HANDLE_VALUE)
        return;
    char line[96];
    int size = snprintf(line, sizeof(line), "pid=%lu font %d -> %d (GDI %ld)\r\n",
                        (unsigned long)GetCurrentProcessId(), previous, requested, (long)measured.lfHeight);
    if (size > 0 && size < (int)sizeof(line)) {
        DWORD written;
        WriteFile(log, line, (DWORD)size, &written, NULL);
    }
    CloseHandle(log);
}

static HFONT enlarged_font(HGDIOBJ input, const LOGFONTA *original, int height)
{
    HFONT result = NULL;
    EnterCriticalSection(&fonts_lock);
    unsigned int i = 0;
    for (; i < FONT_CACHE_SIZE && fonts[i].larger; ++i) {
        if (fonts[i].larger == input) {
            LeaveCriticalSection(&fonts_lock);
            return NULL; /* Restoring a font selected by the client. */
        }
        if (memcmp(original, &fonts[i].original, sizeof(*original)) == 0)
            result = fonts[i].larger;
    }
    if (!result && i < FONT_CACHE_SIZE) {
        LOGFONTA larger = *original;
        larger.lfHeight = height;
        result = CreateFontIndirectA(&larger);
        if (result) {
            fonts[i].original = *original;
            fonts[i].larger = result;
        }
    }
    LeaveCriticalSection(&fonts_lock);
    return result;
}

static HGDIOBJ WINAPI lab_select_object(HDC dc, HGDIOBJ object)
{
    LOGFONTA font;
    memset(&font, 0, sizeof(font));
    if (GetObjectType(object) != OBJ_FONT || GetObjectA(object, sizeof(font), &font) != sizeof(font))
        return SelectObject(dc, object);
    int height = text_height(font.lfHeight);
    if (font.lfHeight == height)
        return SelectObject(dc, object);
    HFONT replacement = enlarged_font(object, &font, height);
    if (!replacement)
        return SelectObject(dc, object);
    HGDIOBJ previous = SelectObject(dc, replacement);
    if (!previous || previous == HGDI_ERROR)
        return SelectObject(dc, object);
    report_font(font.lfHeight, height, replacement);
    return previous;
}

static BOOL replace_import(FARPROC *slot, FARPROC value)
{
    DWORD protection, ignored;
    if (!VirtualProtect(slot, sizeof(*slot), PAGE_READWRITE, &protection))
        return FALSE;
    *slot = value;
    VirtualProtect(slot, sizeof(*slot), protection, &ignored);
    return TRUE;
}

__declspec(dllexport) int stalkore_sdk_on_startup_v1(void)
{
    HMODULE executable = GetModuleHandleW(NULL);
    HMODULE gdi = GetModuleHandleW(L"gdi32.dll");
    WCHAR path[MAX_PATH];
    DWORD length = GetModuleFileNameW(executable, path, MAX_PATH);
    if (!executable || !gdi || !length || length >= MAX_PATH)
        return 1;
    const WCHAR *name = wcsrchr(path, L'\\');
    if (!name || _wcsicmp(name + 1, L"Ragnarok.exe") != 0)
        return 1;

    BYTE *image = (BYTE *)executable;
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)image;
    IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(image + dos->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage < SELECT_OBJECT + sizeof(FARPROC))
        return 1;
    FARPROC *slot = (FARPROC *)(image + SELECT_OBJECT);
    FARPROC original = GetProcAddress(gdi, "SelectObject");
    if (!original || *slot != original)
        return 2;
    InitializeCriticalSection(&fonts_lock);
    if (replace_import(slot, (FARPROC)lab_select_object))
        return 0;
    DeleteCriticalSection(&fonts_lock);
    return 3;
}

__declspec(dllexport) int kore_sdk_on_startup_v1(void)
{
    return stalkore_sdk_on_startup_v1();
}
