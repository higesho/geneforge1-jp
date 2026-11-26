// exe UI strings: geneforge_jp\exe_strings.tsv (UTF-8, tab separated)
//   rva(hex)  english(escaped)  japanese(escaped, UTF-8)  code refs  pointer refs
// code refs: "disp_rva+offset,..." -- the disp32 of a RIP-relative instruction that points
//            at (string + offset); offset > 0 for inlined copies that load the string in pieces.
// pointer refs: "rva,..." -- 64-bit pointers to the string in data tables.
// Each translated string is copied (as EUC-JP) into a block allocated within 2 GB of the
// exe, and every reference is redirected to it. The exe's own bytes stay as they are.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

extern void jp_log(const char *fmt, ...);
extern char g_dataDirExt[MAX_PATH];

static BYTE *g_xbase;
static BYTE *g_pool, *g_poolEnd, *g_poolCur;

static void *alloc_near(size_t size)
{
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)g_xbase;
    IMAGE_NT_HEADERS64 *nt = (IMAGE_NT_HEADERS64 *)(g_xbase + dos->e_lfanew);
    uint64_t p = ((uint64_t)g_xbase + nt->OptionalHeader.SizeOfImage + 0xFFFF) & ~0xFFFFull;
    int i;
    for (i = 0; i < 4096; i++, p += 0x10000)
    {
        void *r = VirtualAlloc((void *)p, size, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
        if (r)
            return r;
    }
    return NULL;
}

static void unescape(char *s)
{
    char *d = s;
    while (*s)
    {
        if (*s == '\\' && s[1])
        {
            s++;
            switch (*s)
            {
            case 'n': *d++ = '\n'; break;
            case 't': *d++ = '\t'; break;
            case 'r': *d++ = '\r'; break;
            case 'x':
            {
                int v = 0, k;
                for (k = 1; k <= 2 && s[k]; k++)
                    v = v * 16 + (s[k] <= '9' ? s[k] - '0' : (s[k] | 0x20) - 'a' + 10);
                *d++ = (char)v;
                s += 2;
                break;
            }
            default: *d++ = *s;
            }
            s++;
        }
        else
            *d++ = *s++;
    }
    *d = 0;
}

static int to_euc(const char *utf8, char *out, int cap)
{
    WCHAR w[2048];
    int n = MultiByteToWideChar(CP_UTF8, 0, utf8, -1, w, 2048);
    if (n <= 0)
        return -1;
    n = WideCharToMultiByte(20932, 0, w, -1, out, cap, NULL, NULL);
    return n > 0 ? n - 1 : -1;
}

static int in_image(uint64_t rva)
{
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)g_xbase;
    IMAGE_NT_HEADERS64 *nt = (IMAGE_NT_HEADERS64 *)(g_xbase + dos->e_lfanew);
    return rva > 0x1000 && rva + 8 < nt->OptionalHeader.SizeOfImage;
}

static void write_bytes(void *at, const void *src, size_t n)
{
    DWORD old;
    VirtualProtect(at, n, PAGE_EXECUTE_READWRITE, &old);
    memcpy(at, src, n);
    VirtualProtect(at, n, old, &old);
}

int exestr_init(void)
{
    char path[MAX_PATH];
    FILE *f;
    static char line[16384];
    int done = 0, bad = 0, total = 0;
    g_xbase = (BYTE *)GetModuleHandleA(NULL);
    _snprintf(path, sizeof path, "%s\\exe_strings.tsv", g_dataDirExt);
    f = fopen(path, "rb");
    if (!f)
    {
        jp_log("exe strings: %s not found\n", path);
        return 0;
    }
    g_pool = (BYTE *)alloc_near(1 << 20);
    if (!g_pool)
    {
        jp_log("exe strings: no memory near the exe\n");
        fclose(f);
        return 0;
    }
    g_poolCur = g_pool;
    g_poolEnd = g_pool + (1 << 20);
    while (fgets(line, sizeof line, f))
    {
        char *col[5], *p = line, *q;
        char euc[4096];
        int n, k, enLen, ok = 1;
        uint64_t rva;
        BYTE *orig, *dst;
        line[strcspn(line, "\r\n")] = 0;
        for (k = 0; k < 5; k++)
        {
            col[k] = p;
            q = strchr(p, '\t');
            if (!q)
            {
                k++;
                break;
            }
            *q = 0;
            p = q + 1;
        }
        if (k < 5 || line[0] == '#' || !col[2][0])
            continue;
        total++;
        rva = _strtoui64(col[0], NULL, 16);
        unescape(col[1]);
        unescape(col[2]);
        enLen = (int)strlen(col[1]);
        if (!in_image(rva) || memcmp(g_xbase + rva, col[1], enLen + 1) != 0)
        {
            bad++;
            if (bad < 10)
                jp_log("exe strings: %llx does not hold the English text (other version?)\n", rva);
            continue;
        }
        n = to_euc(col[2], euc, sizeof euc);
        if (n < 0)
            continue;
        if (col[3][0] == '=') // a char array in .data: written in place, zero filled to the field size
        {
            int size = (int)strtoul(col[3] + 1, NULL, 16);
            if (n >= size || enLen >= size || size > (int)sizeof euc)
            {
                bad++;
                continue;
            }
            memset(euc + n, 0, size - n);
            write_bytes(g_xbase + rva, euc, size);
            done++;
            continue;
        }
        if (g_poolCur + n + enLen + 2 > g_poolEnd)
            break;
        orig = g_xbase + rva;
        dst = g_poolCur;
        memcpy(dst, euc, n + 1);
        // inlined copies read up to the English length: pad with NULs
        if (n < enLen)
            memset(dst + n + 1, 0, enLen - n);
        g_poolCur += (n > enLen ? n : enLen) + 1;
        g_poolCur = (BYTE *)(((uint64_t)g_poolCur + 7) & ~7ull);
        // check every reference first
        for (p = col[3]; *p && ok;)
        {
            uint64_t d = _strtoui64(p, &q, 16), off = 0, tail = 0;
            int byRva = 0;
            if (*q == '+')
                off = _strtoui64(q + 1, &q, 16);
            if (*q == ':' && q[1] == 'r')
                byRva = 1, q += 2;
            else if (*q == ':')
                tail = _strtoui64(q + 1, &q, 16);
            if (!in_image(d))
                ok = 0;
            else if (byRva) // [imagebase + index + rva] in an inlined copy loop
                ok = (uint64_t)(int64_t) * (int32_t *)(g_xbase + d) - off == rva;
            else if ((BYTE *)(g_xbase + d) + 4 + tail + *(int32_t *)(g_xbase + d) - off != orig)
                ok = 0;
            p = (*q == ',') ? q + 1 : q;
        }
        for (p = col[4]; *p && ok;)
        {
            uint64_t d = _strtoui64(p, &q, 16);
            if (!in_image(d) || *(BYTE **)(g_xbase + d) != orig)
                ok = 0;
            p = (*q == ',') ? q + 1 : q;
        }
        if (!ok)
        {
            bad++;
            if (bad < 10)
                jp_log("exe strings: reference mismatch for %llx\n", rva);
            continue;
        }
        for (p = col[3]; *p;)
        {
            uint64_t d = _strtoui64(p, &q, 16), off = 0;
            int32_t disp;
            if (*q == '+')
                off = _strtoui64(q + 1, &q, 16);
            if (*q == ':' && q[1] == 'r')
                q += 2;
            else if (*q == ':')
                _strtoui64(q + 1, &q, 16);
            // disp is relative to the end of the instruction; it moves with the target
            disp = *(int32_t *)(g_xbase + d);
            disp = (int32_t)((int64_t)disp + (int64_t)(dst - orig));
            write_bytes(g_xbase + d, &disp, 4);
            p = (*q == ',') ? q + 1 : q;
        }
        for (p = col[4]; *p;)
        {
            uint64_t d = _strtoui64(p, &q, 16);
            BYTE *np = dst;
            write_bytes(g_xbase + d, &np, 8);
            p = (*q == ',') ? q + 1 : q;
        }
        done++;
    }
    fclose(f);
    jp_log("exe strings: %d/%d replaced, %d skipped\n", done, total, bad);
    return done;
}
