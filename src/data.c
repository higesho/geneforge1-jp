// Translated data files: the game's own files are never changed. Files under
// "Geneforge Mutagen Files\" are read from geneforge_jp\cache\<same relative path>
// when a translated copy is there (the exe's CreateFileW and IMG_Load are redirected).
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>

extern void jp_log(const char *fmt, ...);
extern void *patch_iat(const char *dll, const char *func, void *hook);
extern char g_dataDirExt[MAX_PATH];
extern char g_gameDirExt[MAX_PATH];

typedef struct
{
    DWORD h[8];
    BYTE buf[64];
    unsigned __int64 len;
    int n;
} Sha256;

static const DWORD kShaK[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};

#define ROR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))

static void sha_block(Sha256 *s, const BYTE *p)
{
    DWORD w[64], a, b, c, d, e, f, g, h, t1, t2;
    int i;
    for (i = 0; i < 16; i++)
        w[i] = (DWORD)p[i * 4] << 24 | (DWORD)p[i * 4 + 1] << 16 | (DWORD)p[i * 4 + 2] << 8 | p[i * 4 + 3];
    for (i = 16; i < 64; i++)
        w[i] = (ROR(w[i - 2], 17) ^ ROR(w[i - 2], 19) ^ (w[i - 2] >> 10)) + w[i - 7] +
               (ROR(w[i - 15], 7) ^ ROR(w[i - 15], 18) ^ (w[i - 15] >> 3)) + w[i - 16];
    a = s->h[0], b = s->h[1], c = s->h[2], d = s->h[3], e = s->h[4], f = s->h[5], g = s->h[6], h = s->h[7];
    for (i = 0; i < 64; i++)
    {
        t1 = h + (ROR(e, 6) ^ ROR(e, 11) ^ ROR(e, 25)) + ((e & f) ^ (~e & g)) + kShaK[i] + w[i];
        t2 = (ROR(a, 2) ^ ROR(a, 13) ^ ROR(a, 22)) + ((a & b) ^ (a & c) ^ (b & c));
        h = g, g = f, f = e, e = d + t1, d = c, c = b, b = a, a = t1 + t2;
    }
    s->h[0] += a, s->h[1] += b, s->h[2] += c, s->h[3] += d, s->h[4] += e, s->h[5] += f, s->h[6] += g, s->h[7] += h;
}

static void sha256(const BYTE *data, DWORD size, BYTE out[32])
{
    static const DWORD init[8] = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                                  0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
    Sha256 s;
    DWORD i;
    unsigned __int64 bits = (unsigned __int64)size * 8;
    memcpy(s.h, init, sizeof init);
    for (i = 0; i + 64 <= size; i += 64)
        sha_block(&s, data + i);
    s.n = size - i;
    memcpy(s.buf, data + i, s.n);
    s.buf[s.n++] = 0x80;
    if (s.n > 56)
    {
        memset(s.buf + s.n, 0, 64 - s.n);
        sha_block(&s, s.buf);
        s.n = 0;
    }
    memset(s.buf + s.n, 0, 56 - s.n);
    for (i = 0; i < 8; i++)
        s.buf[56 + i] = (BYTE)(bits >> (56 - 8 * i));
    sha_block(&s, s.buf);
    for (i = 0; i < 8; i++)
    {
        out[i * 4] = (BYTE)(s.h[i] >> 24);
        out[i * 4 + 1] = (BYTE)(s.h[i] >> 16);
        out[i * 4 + 2] = (BYTE)(s.h[i] >> 8);
        out[i * 4 + 3] = (BYTE)s.h[i];
    }
}

static BYTE *read_all(const char *path, DWORD *size)
{
    FILE *f = fopen(path, "rb");
    long n;
    BYTE *buf;
    if (!f)
        return NULL;
    fseek(f, 0, SEEK_END);
    n = ftell(f);
    fseek(f, 0, SEEK_SET);
    buf = (BYTE *)malloc(n > 0 ? n : 1);
    if (buf && fread(buf, 1, n, f) != (size_t)n)
    {
        free(buf);
        buf = NULL;
    }
    fclose(f);
    *size = (DWORD)n;
    return buf;
}

static void make_parent_dirs(const char *path)
{
    char tmp[MAX_PATH];
    char *p;
    lstrcpynA(tmp, path, MAX_PATH);
    for (p = tmp + 3; *p; p++)
        if (*p == '\\')
        {
            *p = 0;
            CreateDirectoryA(tmp, NULL);
            *p = '\\';
        }
}

static DWORD rd32(const BYTE *p) { return *(const DWORD *)p; }

// Apply one patch entry; returns a malloc'ed buffer of dst_len bytes or NULL.
static BYTE *apply_entry(const BYTE *ops, DWORD count, const BYTE *src, DWORD srcLen, DWORD dstLen)
{
    BYTE *o = (BYTE *)malloc(dstLen ? dstLen : 1);
    DWORD k, w = 0;
    for (k = 0; o && k < count; k++)
    {
        BYTE t = *ops++;
        DWORD off, len, i;
        if (t == 2)
        {
            len = rd32(ops), ops += 4;
            if (w + len > dstLen)
                goto bad;
            memcpy(o + w, ops, len);
            ops += len;
        }
        else
        {
            off = rd32(ops), len = rd32(ops + 4), ops += 8;
            if (w + len > dstLen || !srcLen)
                goto bad;
            if (t == 1)
            {
                if (off + len > srcLen)
                    goto bad;
                memcpy(o + w, src + off, len);
            }
            else
            {
                for (i = 0; i < len; i++)
                    o[w + i] = (BYTE)(ops[i] + src[(off + i) % srcLen]);
                ops += len;
            }
        }
        w += len;
    }
    if (o && w == dstLen)
        return o;
bad:
    free(o);
    return NULL;
}

// Skip over the ops of one entry (to reach the next entry).
static const BYTE *skip_ops(const BYTE *p, DWORD count)
{
    DWORD k;
    for (k = 0; k < count; k++)
    {
        BYTE t = *p++;
        p += t == 1 ? 8 : t == 2 ? 4 + rd32(p) : 8 + rd32(p + 4);
    }
    return p;
}

static WCHAR g_gameFilesW[MAX_PATH]; // lower-case "<game>\geneforge mutagen files\"
static size_t g_gameFilesLen;
static WCHAR g_cacheW[MAX_PATH];     // "<game>\geneforge_jp\cache\"
#define MAX_REDIRECTS 2048
static WCHAR (*g_redir)[MAX_PATH]; // lower case, relative to "Geneforge Mutagen Files\"
static int g_redirCount = -1;      // -1: no jp_patch.bin

typedef HANDLE(WINAPI *CreateFileW_t)(LPCWSTR, DWORD, DWORD, LPSECURITY_ATTRIBUTES, DWORD, DWORD, HANDLE);
static CreateFileW_t g_realCreateFileW;
typedef void *(__cdecl *IMG_Load_t)(const char *);
static IMG_Load_t g_realImgLoad;
static int g_logged;

// Returns 1 and fills out[] when `path` has a translated copy.
static int redirect_w(const WCHAR *path, WCHAR *out, size_t cap)
{
    WCHAR full[MAX_PATH * 2], low[MAX_PATH * 2];
    size_t i, n;
    if (!GetFullPathNameW(path, MAX_PATH * 2, full, NULL))
        return 0;
    n = wcslen(full);
    if (n <= g_gameFilesLen)
        return 0;
    for (i = 0; i <= n; i++)
        low[i] = (full[i] == L'/') ? L'\\' : towlower(full[i]);
    if (wcsncmp(low, g_gameFilesW, g_gameFilesLen) != 0)
        return 0;
    if (_snwprintf(out, cap, L"%s%s", g_cacheW, full + g_gameFilesLen) < 0)
        return 0;
    for (i = 0; out[i]; i++)
        if (out[i] == L'/')
            out[i] = L'\\';
    if (g_redirCount >= 0) // files built from jp_patch.bin
    {
        int k;
        for (k = 0; k < g_redirCount; k++)
            if (_wcsicmp(g_redir[k], low + g_gameFilesLen) == 0)
                return 1;
        return 0;
    }
    return GetFileAttributesW(out) != INVALID_FILE_ATTRIBUTES; // no patch file: whatever is in the cache
}

static HANDLE WINAPI my_CreateFileW(LPCWSTR name, DWORD access, DWORD share, LPSECURITY_ATTRIBUTES sa,
                                    DWORD disp, DWORD flags, HANDLE tmpl)
{
    WCHAR alt[MAX_PATH * 2];
    if (name && !(access & GENERIC_WRITE) && disp == OPEN_EXISTING && redirect_w(name, alt, MAX_PATH * 2))
    {
        if (g_logged < 8)
        {
            g_logged++;
            jp_log("redirect %ls\n", alt);
        }
        return g_realCreateFileW(alt, access, share, sa, disp, flags, tmpl);
    }
    return g_realCreateFileW(name, access, share, sa, disp, flags, tmpl);
}

static void *__cdecl my_IMG_Load(const char *file)
{
    WCHAR w[MAX_PATH * 2], alt[MAX_PATH * 2];
    if (file && MultiByteToWideChar(CP_UTF8, 0, file, -1, w, MAX_PATH * 2) && redirect_w(w, alt, MAX_PATH * 2))
    {
        char a8[MAX_PATH * 4];
        if (WideCharToMultiByte(CP_UTF8, 0, alt, -1, a8, sizeof a8, NULL, NULL))
        {
            jp_log("image %s\n", a8);
            return g_realImgLoad(a8);
        }
    }
    return g_realImgLoad(file);
}

// geneforge_jp\jp_patch.bin holds deltas against the original files (tools/make_patch.py).
// Each entry whose original matches its SHA-256 is built into geneforge_jp\cache\ (reused
// while the original and the patch file are unchanged) and only those files are redirected.
#define BASE_PREFIX "Geneforge Mutagen Files/"
static void prepare_cache(void)
{
    char path[MAX_PATH], stampPath[MAX_PATH], line[MAX_PATH + 64];
    BYTE *patch, h[32];
    const BYTE *p, *end;
    DWORD size, n, i;
    WIN32_FILE_ATTRIBUTE_DATA pa;
    char *stamps = NULL;
    DWORD stampsLen = 0;
    FILE *out;
    int made = 0, reused = 0, mismatch = 0;
    size_t plen0 = strlen(BASE_PREFIX);

    _snprintf(path, sizeof path, "%s\\jp_patch.bin", g_dataDirExt);
    patch = read_all(path, &size);
    if (!patch)
    {
        jp_log("no %s (using whatever is in the cache)\n", path);
        return;
    }
    if (size < 12 || memcmp(patch, "AJPATCH1", 8) != 0 || !GetFileAttributesExA(path, GetFileExInfoStandard, &pa))
    {
        jp_log("%s is broken\n", path);
        free(patch);
        return;
    }
    g_redir = (WCHAR(*)[MAX_PATH])calloc(MAX_REDIRECTS, sizeof *g_redir);
    if (!g_redir)
    {
        free(patch);
        return;
    }
    g_redirCount = 0;
    _snprintf(stampPath, sizeof stampPath, "%s\\cache\\stamp.txt", g_dataDirExt);
    stamps = (char *)read_all(stampPath, &stampsLen);
    if (stamps)
    {
        char *s2 = (char *)malloc(stampsLen + 2);
        s2[0] = '\n';
        memcpy(s2 + 1, stamps, stampsLen);
        s2[stampsLen + 1] = 0;
        free(stamps);
        stamps = s2;
    }
    make_parent_dirs(stampPath);
    out = fopen(stampPath, "wb");

    n = rd32(patch + 8);
    p = patch + 12;
    end = patch + size;
    for (i = 0; i < n && p < end && g_redirCount < MAX_REDIRECTS; i++)
    {
        char rel[MAX_PATH], target[MAX_PATH], cache[MAX_PATH], *q;
        WORD plen = *(const WORD *)p;
        const BYTE *srcHash, *dstHash, *ops;
        DWORD srcLen, dstLen, count;
        WIN32_FILE_ATTRIBUTE_DATA fa;
        p += 2;
        if (plen >= MAX_PATH)
            break;
        memcpy(rel, p, plen);
        rel[plen] = 0;
        p += plen;
        srcLen = rd32(p), srcHash = p + 4, p += 36;
        dstLen = rd32(p), dstHash = p + 4, p += 36;
        count = rd32(p), p += 4;
        ops = p;
        p = skip_ops(p, count);
        if (_strnicmp(rel, BASE_PREFIX, plen0) != 0)
            continue;
        for (q = rel; *q; q++)
            if (*q == '/')
                *q = '\\';
        _snprintf(target, sizeof target, "%s\\%s", g_gameDirExt, rel);
        _snprintf(cache, sizeof cache, "%s\\cache\\%s", g_dataDirExt, rel + plen0);
        if (!GetFileAttributesExA(target, GetFileExInfoStandard, &fa))
            continue;
        _snprintf(line, sizeof line, "\n%s\t%lu\t%lu.%lu\t%lu.%lu\n", rel, fa.nFileSizeLow,
                  fa.ftLastWriteTime.dwHighDateTime, fa.ftLastWriteTime.dwLowDateTime,
                  pa.ftLastWriteTime.dwHighDateTime, pa.ftLastWriteTime.dwLowDateTime);
        if (stamps && strstr(stamps, line) && GetFileAttributesExA(cache, GetFileExInfoStandard, &fa) &&
            fa.nFileSizeLow == dstLen)
            reused++;
        else
        {
            DWORD olen;
            BYTE *orig = read_all(target, &olen), *res = NULL;
            FILE *f;
            if (!orig)
                continue;
            sha256(orig, olen, h);
            if (olen == srcLen && memcmp(h, srcHash, 32) == 0)
                res = apply_entry(ops, count, orig, olen, dstLen);
            if (res)
                sha256(res, dstLen, h);
            free(orig);
            if (!res || memcmp(h, dstHash, 32) != 0)
            {
                if (mismatch++ < 10)
                    jp_log("not translated (the original differs): %s\n", rel);
                free(res);
                continue;
            }
            make_parent_dirs(cache);
            f = fopen(cache, "wb");
            if (!f || fwrite(res, 1, dstLen, f) != dstLen)
            {
                jp_log("cannot write %s\n", cache);
                if (f)
                    fclose(f);
                free(res);
                continue;
            }
            fclose(f);
            free(res);
            made++;
        }
        if (out)
            fputs(line + 1, out);
        MultiByteToWideChar(CP_ACP, 0, rel + plen0, -1, g_redir[g_redirCount], MAX_PATH);
        g_redirCount++;
    }
    if (out)
        fclose(out);
    free(stamps);
    free(patch);
    jp_log("data files: %d translated (%d built, %d cached), %d left as they are\n",
           g_redirCount, made, reused, mismatch);
}

extern int exestr_init(void);

int data_init(void)
{
    WCHAR gw[MAX_PATH], dw[MAX_PATH];
    size_t i;
    MultiByteToWideChar(CP_ACP, 0, g_gameDirExt, -1, gw, MAX_PATH);
    MultiByteToWideChar(CP_ACP, 0, g_dataDirExt, -1, dw, MAX_PATH);
    _snwprintf(g_gameFilesW, MAX_PATH, L"%s\\Geneforge Mutagen Files\\", gw);
    for (i = 0; g_gameFilesW[i]; i++)
        g_gameFilesW[i] = towlower(g_gameFilesW[i]);
    g_gameFilesLen = wcslen(g_gameFilesW);
    _snwprintf(g_cacheW, MAX_PATH, L"%s\\cache\\", dw);
    prepare_cache();
    g_realCreateFileW = (CreateFileW_t)patch_iat("KERNEL32.dll", "CreateFileW", (void *)my_CreateFileW);
    g_realImgLoad = (IMG_Load_t)patch_iat("SDL2_image.dll", "IMG_Load", (void *)my_IMG_Load);
    jp_log("file redirect: CreateFileW %s, IMG_Load %s\n", g_realCreateFileW ? "ok" : "MISSING", g_realImgLoad ? "ok" : "MISSING");
    exestr_init();
    return 1;
}
