// Geneforge 1 - Mutagen: Japanese text rendering (x64, SDL2 renderer)
//
// Built as a proxy version.dll (SDL2.dll imports it; every export is passed through
// to the system version.dll). On load it replaces the game's "draw text in rect"
// routine and its string-width routine with EUC-JP aware versions. ASCII runs are
// still drawn with the game's bitmap font; Japanese characters are rasterised with
// GDI into extra SDL textures and drawn through the game's own texture blit, so
// clipping, colour and scaling match.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>

#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "user32.lib")

// ---------------------------------------------------------------- logging
static FILE *g_log;
char g_dataDirExt[MAX_PATH]; // <game>\geneforge_jp
char g_gameDirExt[MAX_PATH];
#define g_dataDir g_dataDirExt
#define g_gameDir g_gameDirExt
void jp_log(const char *fmt, ...)
{
    va_list ap;
    if (!g_log)
        return;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fflush(g_log);
}

// ---------------------------------------------------------------- addresses (Steam build, unrelocated)
static BYTE *g_base;
#define EXE_BASE 0x140000000ULL
#define VA(x) ((void *)(g_base + ((uint64_t)(x) - EXE_BASE)))

#define A_DRAW_TEXT 0x140093a50ULL   // (ctx, rect, str, mode, code, r, g, b)
#define A_STR_WIDTH 0x1400937c0ULL   // (str, code) -> width
#define A_DRAW_ASCII 0x140096640ULL  // (ctx, str, r, g, b), pen at A_PEN_X/Y
#define A_BLIT 0x14000b6f0ULL        // (SDL_Texture*, src, unused, dst, 1, 0, 0)
#define A_CHARMAP 0x1400cab90ULL     // short[256] char -> glyph
#define A_FONT_TEX 0x1401a7d38ULL    // SDL_Texture* of G290
#define A_RENDERER 0x1401a99c8ULL    // SDL_Renderer*
#define A_CUR_FONT 0x1401a3a68ULL
#define A_LINE_ACC 0x1401a3ad4ULL
#define A_PEN_X 0x1401a7db8ULL
#define A_PEN_Y 0x1401a86f0ULL
#define A_COLOR_R 0x1400e2a3cULL
#define A_COLOR_G 0x1400e2a34ULL
#define A_COLOR_B 0x1400e2a38ULL
// the five fonts (glyph tables), in memory order
#define A_FONT_BIG 0x1400ece20ULL  // codes 20/22/24, line 28
#define A_FONT_SMALL 0x1400ed130ULL // default, line 13
#define A_FONT_14 0x1400ed440ULL   // line 17
#define A_FONT_15 0x1400ed750ULL   // line 18
#define A_FONT_16 0x1400eda60ULL   // codes 16/18, line 19
#define FONT_STRIDE 0x310
#define A_FONT0 A_FONT_BIG

static const BYTE kDrawTextPro[] = {0x48, 0x89, 0x5c, 0x24, 0x18, 0x48, 0x89, 0x74, 0x24, 0x20, 0x55, 0x57, 0x41, 0x54, 0x41, 0x56, 0x41, 0x57, 0x48, 0x8d, 0xac, 0x24, 0x70, 0xf8};
static const BYTE kStrWidthPro[] = {0x48, 0x89, 0x5c, 0x24, 0x20, 0x55, 0x48, 0x81, 0xec, 0x40, 0x04, 0x00, 0x00};
static const BYTE kDrawAsciiPro[] = {0x66, 0x44, 0x89, 0x4c, 0x24, 0x20, 0x66, 0x44, 0x89, 0x44, 0x24, 0x18};
static const BYTE kBlitPro[] = {0x48, 0x85, 0xc9, 0x0f, 0x84, 0x86, 0x04, 0x00, 0x00, 0x4c, 0x8b, 0xdc};

// ---------------------------------------------------------------- SDL (resolved from SDL2.dll)
typedef struct { int x, y, w, h; } SRect;
typedef void *(__cdecl *SDL_CreateTexture_t)(void *, uint32_t, int, int, int);
typedef int(__cdecl *SDL_UpdateTexture_t)(void *, const SRect *, const void *, int);
typedef int(__cdecl *SDL_SetTextureBlendMode_t)(void *, int);
static SDL_CreateTexture_t pSDL_CreateTexture;
static SDL_UpdateTexture_t pSDL_UpdateTexture;
static SDL_SetTextureBlendMode_t pSDL_SetTextureBlendMode;
#define SDL_PIXELFORMAT_ARGB8888 0x16362004u

static int sdl_resolve(void)
{
    HMODULE h = GetModuleHandleA("SDL2.dll");
    if (!h)
        return 0;
    pSDL_CreateTexture = (SDL_CreateTexture_t)GetProcAddress(h, "SDL_CreateTexture");
    pSDL_UpdateTexture = (SDL_UpdateTexture_t)GetProcAddress(h, "SDL_UpdateTexture");
    pSDL_SetTextureBlendMode = (SDL_SetTextureBlendMode_t)GetProcAddress(h, "SDL_SetTextureBlendMode");
    return pSDL_CreateTexture && pSDL_UpdateTexture && pSDL_SetTextureBlendMode;
}

// ---------------------------------------------------------------- config
static char g_fontFace[64] = "Meiryo";
static int g_fontWeight = FW_BOLD;
static float g_alphaGamma = 0.7f;
static int g_sizeAdjust = 0;
static int g_yAdjust = 0;
static int g_cjkSpacing = 0;
static int g_lineGap = 1;
static int g_scale = 2; // CJK glyphs are rasterised this many times larger (sharper when magnified)

static void load_config(void)
{
    char ini[MAX_PATH], buf[32];
    _snprintf(ini, sizeof ini, "%s\\geneforge_jp.ini", g_dataDir);
    GetPrivateProfileStringA("font", "face", g_fontFace, g_fontFace, sizeof g_fontFace, ini);
    g_fontWeight = GetPrivateProfileIntA("font", "weight", g_fontWeight, ini);
    g_sizeAdjust = GetPrivateProfileIntA("font", "size_adjust", g_sizeAdjust, ini);
    g_yAdjust = GetPrivateProfileIntA("font", "y_adjust", g_yAdjust, ini);
    g_cjkSpacing = GetPrivateProfileIntA("font", "spacing", g_cjkSpacing, ini);
    g_lineGap = GetPrivateProfileIntA("font", "line_gap", g_lineGap, ini);
    g_scale = GetPrivateProfileIntA("font", "scale", g_scale, ini);
    if (g_scale < 1 || g_scale > 4)
        g_scale = 2;
    GetPrivateProfileStringA("font", "alpha_gamma", "0.7", buf, sizeof buf, ini);
    g_alphaGamma = (float)atof(buf);
    if (g_alphaGamma <= 0.05f)
        g_alphaGamma = 1.0f;
}

// ---------------------------------------------------------------- game font helpers
static short fs(const BYTE *font, int off) { return *(const short *)(font + off); }
static int font_index(const BYTE *font)
{
    int64_t i = ((const BYTE *)font - (const BYTE *)VA(A_FONT0)) / FONT_STRIDE;
    return (i < 0 || i > 4) ? 0 : (int)i;
}
static int glyph_of(unsigned char c) { return ((short *)VA(A_CHARMAP))[c]; }
static int box_h(const BYTE *font) { return fs(font, 0xc) - fs(font, 8); }
#define GE(font, g, off) fs(font, 0x10 + (g) * 8 + (off))

// Width of an ASCII run, as the game's own width routine computes it.
static int ascii_width(const BYTE *font, const unsigned char *s, int n)
{
    int pos = 0, i;
    for (i = 0; i < n; i++)
    {
        int g = glyph_of(s[i]);
        if (i > 0)
        {
            int gp = glyph_of(s[i - 1]);
            short kc = GE(font, g, 6), kp = GE(font, gp, 4);
            if (kc > 0 && kp > 0)
                pos -= kp;
            else
                pos += fs(font, 0xe);
        }
        pos += GE(font, g, 2) - GE(font, g, 0);
    }
    return pos;
}

static const BYTE *font_for_code(int code, int *lh)
{
    switch (code)
    {
    case 14: *lh = 17; return (BYTE *)VA(A_FONT_14);
    case 15: *lh = 18; return (BYTE *)VA(A_FONT_15);
    case 16: case 18: *lh = 19; return (BYTE *)VA(A_FONT_16);
    case 20: case 22: case 24: *lh = 28; return (BYTE *)VA(A_FONT_BIG);
    default: *lh = 13; return (BYTE *)VA(A_FONT_SMALL);
    }
}

// ---------------------------------------------------------------- CJK glyph cache
typedef struct
{
    DWORD key; // (fontIdx << 24) | codepoint, 0 = empty
    unsigned char page;
    short x, y, w, h, adv; // x,y,w,h in page pixels (scaled); adv in game pixels
} CGlyph;

#define CACHE_SIZE 16384
#define MAX_PAGES 32
#define PAGE_W 1024
#define PAGE_H 1024
static CGlyph g_cache[CACHE_SIZE];
static void *g_pages[MAX_PAGES];
static int g_pageCount;
static int g_curX, g_curY, g_shelfH;
static HDC g_dc;
static HBITMAP g_dib;
static DWORD *g_dibBits;
#define DIB_W 256
#define DIB_H 160
static HFONT g_hfont[5];
static BYTE g_alphaLut[256];
static int g_emTop[5];
static int g_sdlOk = -1;

static void *new_page(void)
{
    void *ren = *(void **)VA(A_RENDERER), *tex;
    if (g_sdlOk < 0)
        g_sdlOk = sdl_resolve();
    if (!g_sdlOk || !ren || g_pageCount >= MAX_PAGES)
        return NULL;
    tex = pSDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, 0 /*static*/, PAGE_W, PAGE_H);
    if (!tex)
        return NULL;
    pSDL_SetTextureBlendMode(tex, 1 /*blend*/);
    {
        DWORD *z = (DWORD *)calloc((size_t)PAGE_W * PAGE_H, 4);
        SRect r = {0, 0, PAGE_W, PAGE_H};
        pSDL_UpdateTexture(tex, &r, z, PAGE_W * 4);
        free(z);
    }
    g_pages[g_pageCount++] = tex;
    g_curX = 1;
    g_curY = 1;
    g_shelfH = 0;
    jp_log("new glyph page %d tex=%p\n", g_pageCount - 1, tex);
    return tex;
}

static void ensure_gdi(void)
{
    BITMAPINFO bi;
    int i;
    if (g_dc)
        return;
    for (i = 0; i < 256; i++)
        g_alphaLut[i] = (BYTE)(255.0 * pow(i / 255.0, g_alphaGamma) + 0.5);
    g_dc = CreateCompatibleDC(NULL);
    memset(&bi, 0, sizeof bi);
    bi.bmiHeader.biSize = sizeof bi.bmiHeader;
    bi.bmiHeader.biWidth = DIB_W;
    bi.bmiHeader.biHeight = -DIB_H;
    bi.bmiHeader.biPlanes = 1;
    bi.bmiHeader.biBitCount = 32;
    g_dib = CreateDIBSection(g_dc, &bi, DIB_RGB_COLORS, (void **)&g_dibBits, NULL, 0);
    SelectObject(g_dc, g_dib);
    SetTextColor(g_dc, RGB(255, 255, 255));
    SetBkColor(g_dc, RGB(0, 0, 0));
    SetBkMode(g_dc, OPAQUE);
}

static int line_h_of(int fi)
{
    static const int kLineH[5] = {28, 13, 17, 18, 19};
    return kLineH[fi];
}

static HFONT get_hfont(int fi, const BYTE *font)
{
    if (!g_hfont[fi])
    {
        TEXTMETRICW tm;
        int bh = box_h(font), em = bh, shift;
        if (em > line_h_of(fi) - g_lineGap)
            em = line_h_of(fi) - g_lineGap;
        em += g_sizeAdjust;
        if (em < 8)
            em = 8;
        shift = bh > em ? (bh - em) / 2 : 0;
        g_hfont[fi] = CreateFontA(-em * g_scale, 0, 0, 0, g_fontWeight, 0, 0, 0, SHIFTJIS_CHARSET,
                                  OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS, ANTIALIASED_QUALITY,
                                  DEFAULT_PITCH, g_fontFace);
        SelectObject(g_dc, g_hfont[fi]);
        GetTextMetricsW(g_dc, &tm);
        g_emTop[fi] = tm.tmAscent - (int)(em * g_scale * 0.88 + 0.5) - shift * g_scale;
        jp_log("font %d: box=%d em=%d ascent=%d emTop=%d\n", fi, bh, em, tm.tmAscent, g_emTop[fi]);
    }
    return g_hfont[fi];
}

static CGlyph *get_glyph(const BYTE *font, DWORD cp)
{
    int fi = font_index(font);
    DWORD key = ((DWORD)fi << 24) | cp;
    DWORD h = (cp * 2654435761u ^ (DWORD)fi * 40503u) & (CACHE_SIZE - 1);
    CGlyph *g;
    WCHAR wc[2];
    int wn, bh, adv, x, y, w, hh;
    SIZE sz;
    DWORD *argb;

    for (;;)
    {
        g = &g_cache[h];
        if (g->key == key)
            return g;
        if (g->key == 0)
            break;
        h = (h + 1) & (CACHE_SIZE - 1);
    }

    ensure_gdi();
    SelectObject(g_dc, get_hfont(fi, font));
    if (cp >= 0x10000)
    {
        wc[0] = (WCHAR)(0xD800 + ((cp - 0x10000) >> 10));
        wc[1] = (WCHAR)(0xDC00 + ((cp - 0x10000) & 0x3FF));
        wn = 2;
    }
    else
    {
        wc[0] = (WCHAR)cp;
        wn = 1;
    }
    GetTextExtentPoint32W(g_dc, wc, wn, &sz);
    w = sz.cx;
    if (w > DIB_W - 2)
        w = DIB_W - 2;
    bh = box_h(font);
    hh = bh * g_scale;
    if (hh > DIB_H)
        hh = DIB_H;
    adv = (w + g_scale / 2) / g_scale;

    memset(g_dibBits, 0, DIB_W * DIB_H * 4);
    TextOutW(g_dc, 0, -g_emTop[fi] + g_yAdjust * g_scale, wc, wn);
    GdiFlush();

    if (g_pageCount == 0 || g_curX + w + 2 > PAGE_W)
    {
        g_curX = 1;
        g_curY += g_shelfH + 2;
        g_shelfH = 0;
    }
    if (g_pageCount == 0 || g_curY + hh + 2 > PAGE_H)
    {
        if (!new_page())
            return NULL;
    }
    if (hh > g_shelfH)
        g_shelfH = hh;

    argb = (DWORD *)malloc((size_t)w * hh * 4 + 4);
    for (y = 0; y < hh; y++)
        for (x = 0; x < w; x++)
        {
            DWORD p = g_dibBits[y * DIB_W + x];
            DWORD a = ((p & 0xff) + ((p >> 8) & 0xff) + ((p >> 16) & 0xff)) / 3;
            a = g_alphaLut[a];
            argb[y * w + x] = (a << 24) | 0x00ffffff;
        }
    if (w > 0)
    {
        SRect r = {g_curX, g_curY, w, hh};
        pSDL_UpdateTexture(g_pages[g_pageCount - 1], &r, argb, w * 4);
    }
    free(argb);

    g->key = key;
    g->page = (unsigned char)(g_pageCount - 1);
    g->x = (short)g_curX;
    g->y = (short)g_curY;
    g->w = (short)w;
    g->h = (short)hh;
    g->adv = (short)(adv + g_cjkSpacing);
    g_curX += w + 2;
    return g;
}

// ---------------------------------------------------------------- calls into the game
typedef void(__fastcall *BlitFn)(void *tex, uint64_t src, uint64_t unused, uint64_t dst, int a5, int a6, int a7);
typedef void(__fastcall *DrawAsciiFn)(void *ctx, const char *s, int r, int g, int b);

static uint64_t pack_rect(int top, int left, int bottom, int right)
{
    return (uint64_t)(WORD)top | ((uint64_t)(WORD)left << 16) | ((uint64_t)(WORD)bottom << 32) | ((uint64_t)(WORD)right << 48);
}

// ---------------------------------------------------------------- text units
typedef struct
{
    DWORD cp;
    short x, w;
    BYTE ascii;
} Unit;

static unsigned char mac_to_ascii(unsigned char c)
{
    switch (c)
    {
    case 0xc4: case 0xd0: return '-';
    case 0xd2: case 0xd3: return '"';
    case 0xd4: case 0xd5: return '\'';
    }
    return c > 0x7f ? ' ' : c;
}

static DWORD euc_pair(const unsigned char *s)
{
    WCHAR wc = 0;
    unsigned char c = s[0], d = s[1];
    if (!((c >= 0xA1 && c <= 0xFE && d >= 0xA1 && d <= 0xFE) || (c == 0x8E && d >= 0xA1 && d <= 0xDF)))
        return 0;
    if (MultiByteToWideChar(20932, MB_ERR_INVALID_CHARS, (const char *)s, 2, &wc, 1) != 1)
        return 0;
    return wc;
}

static int decode(const unsigned char *s, Unit *u, int max)
{
    int n = 0;
    while (*s && n < max)
    {
        DWORD cp;
        int len;
        unsigned char c = *s;
        if (c < 0x80)
            cp = c, len = 1;
        else if ((cp = euc_pair(s)) != 0)
            len = 2;
        else
            cp = mac_to_ascii(c), len = 1;
        u[n].cp = cp;
        u[n].ascii = cp < 0x80;
        n++;
        s += len;
    }
    return n;
}

static int is_cjk(DWORD cp) { return cp >= 0x2E80; }
static int no_line_start(DWORD cp)
{
    static const WCHAR *s = L"、。，．・：；？！ー―‐～…‥）〕］｝〉》」』】’”ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ々ゝゞヽヾ!?),.:;";
    const WCHAR *p;
    for (p = s; *p; p++)
        if (*p == cp)
            return 1;
    return 0;
}
static int no_line_end(DWORD cp)
{
    static const WCHAR *s = L"（〔［｛〈《「『【‘“(";
    const WCHAR *p;
    for (p = s; *p; p++)
        if (*p == cp)
            return 1;
    return 0;
}
static int can_break_before(Unit *u, int i)
{
    DWORD a = u[i - 1].cp, b = u[i].cp;
    if (a == ' ')
        return 1;
    if (!(is_cjk(a) || is_cjk(b)))
        return 0;
    if (no_line_start(b) || no_line_end(a))
        return 0;
    return 1;
}

static void measure(const BYTE *font, Unit *u, int n)
{
    int i, x = 0;
    for (i = 0; i < n; i++)
    {
        u[i].x = (short)x;
        if (u[i].ascii)
        {
            unsigned char c = (unsigned char)u[i].cp;
            u[i].w = (short)(ascii_width(font, &c, 1) + fs(font, 0xe));
        }
        else
        {
            CGlyph *g = get_glyph(font, u[i].cp);
            u[i].w = g ? g->adv : 0;
        }
        x += u[i].w;
    }
}

static void draw_line(const BYTE *font, Unit *u, int n, int x, int y, int r, int g, int b)
{
    DrawAsciiFn drawAscii = (DrawAsciiFn)VA(A_DRAW_ASCII);
    BlitFn blit = (BlitFn)VA(A_BLIT);
    char buf[1024];
    int i = 0, bh = box_h(font);
    while (i < n)
    {
        if (u[i].ascii)
        {
            int k = 0;
            while (i < n && u[i].ascii && k < (int)sizeof buf - 1)
                buf[k++] = (char)u[i++].cp;
            buf[k] = 0;
            *(short *)VA(A_PEN_X) = (short)x;
            *(short *)VA(A_PEN_Y) = (short)y;
            drawAscii(NULL, buf, r, g, b);
            x += ascii_width(font, (unsigned char *)buf, k) + fs(font, 0xe);
        }
        else
        {
            CGlyph *gl = get_glyph(font, u[i].cp);
            if (gl && u[i].cp != 0x3000 && gl->w > 0)
            {
                uint64_t src = pack_rect(gl->y, gl->x, gl->y + gl->h, gl->x + gl->w);
                int dw = (gl->w + g_scale / 2) / g_scale;
                uint64_t dst = pack_rect(y, x, y + bh, x + dw);
                *(float *)VA(A_COLOR_R) = r / 31.0f;
                *(float *)VA(A_COLOR_G) = g / 31.0f;
                *(float *)VA(A_COLOR_B) = b / 31.0f;
                blit(g_pages[gl->page], src, 0, dst, 1, 0, 0);
                *(float *)VA(A_COLOR_R) = 1.0f;
                *(float *)VA(A_COLOR_G) = 1.0f;
                *(float *)VA(A_COLOR_B) = 1.0f;
            }
            x += gl ? gl->adv : 0;
            i++;
        }
    }
}

// ---------------------------------------------------------------- replacements
#define MAX_UNITS 4096
static Unit g_units[MAX_UNITS];

#ifdef GFJP_TEST
static void test_log_drawn(const char *str, int code);
static void test_log_overflow(const char *str, int code, int mode, int need, int have);
#endif

static void __fastcall my_draw_text(void *ctx, uint64_t rc, const char *str, int mode, int code, int r, int g, int b)
{
    short top = (short)(rc & 0xffff), left = (short)(rc >> 16), bottom = (short)(rc >> 32), right = (short)(rc >> 48);
    const BYTE *font;
    int lh, n, i;
    Unit *u = g_units;
    (void)ctx;
    mode = (short)mode;
    code = (short)code;
    r = (short)r;
    g = (short)g;
    b = (short)b;
    if (!str || !*str)
        return;
#ifdef GFJP_TEST
    test_log_drawn(str, code);
#endif
    font = font_for_code(code, &lh);
    *(const BYTE **)VA(A_CUR_FONT) = font;
    *(short *)VA(A_LINE_ACC) = (short)lh;

    n = decode((const unsigned char *)str, u, MAX_UNITS);
    if (mode == 2)
        for (i = 0; i < n; i++)
            if (u[i].cp == '|')
            {
                mode = 0;
                break;
            }
    measure(font, u, n);

    if (mode == 1)
    {
        int w = n ? u[n - 1].x + u[n - 1].w : 0;
        int x = (left + right) / 2 - w / 2 + 2;
        int y = (bottom - lh + top) / 2 + 2;
#ifdef GFJP_TEST
        if (w > right - left)
            test_log_overflow(str, code, 1, w, right - left);
#endif
        draw_line(font, u, n, x, y, r, g, b);
    }
    else if (mode == 2)
    {
#ifdef GFJP_TEST
        int w = n ? u[n - 1].x + u[n - 1].w : 0;
        if (right > left && w > right - left)
            test_log_overflow(str, code, 2, w, right - left);
#endif
        draw_line(font, u, n, left + 2, top + 2, r, g, b);
    }
    else if (mode == 0)
    {
        int maxw = right - left - 6;
        int start = 0, y = top + 2, first = 1;
        while (start < n)
        {
            int lastBreak = -1, end = n, next = n;
            while (start < n && u[start].cp == ' ' && !first)
                start++;
            first = 0;
            for (i = start; i < n; i++)
            {
                if (u[i].cp == '|')
                {
                    end = i;
                    next = i + 1;
                    break;
                }
                if (i > start && can_break_before(u, i))
                    lastBreak = i;
                if (u[i].x + u[i].w - u[start].x > maxw && i > start)
                {
                    end = next = (lastBreak > start) ? lastBreak : i;
                    break;
                }
            }
            {
                int e = end;
                while (e > start && u[e - 1].cp == ' ')
                    e--;
                if (e > start)
                    draw_line(font, u + start, e - start, left + 2, y, r, g, b);
            }
            if (next >= n)
            {
#ifdef GFJP_TEST
                if (bottom > top && y + lh > bottom + 2)
                    test_log_overflow(str, code, 0, y + lh - top, bottom - top);
#endif
                break;
            }
            y += lh;
            *(short *)VA(A_LINE_ACC) = (short)(*(short *)VA(A_LINE_ACC) + lh);
            start = next;
        }
    }
}

// Width of a one-line string (the game uses it to size buttons and columns).
static int __fastcall my_str_width(const char *str, int code)
{
    const BYTE *font;
    int lh, n, w = 0, i;
    Unit *u = g_units;
    if (!str)
        return 0;
    font = font_for_code((short)code, &lh);
    n = decode((const unsigned char *)str, u, MAX_UNITS);
    measure(font, u, n);
    // the game returns the widest '|'-separated line
    {
        int start = 0;
        for (i = 0; i <= n; i++)
            if (i == n || u[i].cp == '|')
            {
                if (i > start)
                {
                    int lw = u[i - 1].x + u[i - 1].w - u[start].x;
                    if (lw > w)
                        w = lw;
                }
                start = i + 1;
            }
    }
    return w;
}

// ---------------------------------------------------------------- patching helpers
static void write_code(void *at, const void *bytes, size_t n)
{
    DWORD old;
    VirtualProtect(at, n, PAGE_EXECUTE_READWRITE, &old);
    memcpy(at, bytes, n);
    VirtualProtect(at, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), at, n);
}

static void jmp_abs(void *at, void *to)
{
    BYTE b[14] = {0xFF, 0x25, 0, 0, 0, 0};
    *(uint64_t *)(b + 6) = (uint64_t)to;
    write_code(at, b, sizeof b);
}

static int code_is(uint64_t va, const BYTE *bytes, size_t n)
{
    return memcmp(VA(va), bytes, n) == 0;
}

void *patch_iat(const char *dll, const char *func, void *hook)
{
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)g_base;
    IMAGE_NT_HEADERS64 *nt = (IMAGE_NT_HEADERS64 *)(g_base + dos->e_lfanew);
    IMAGE_DATA_DIRECTORY *dir = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    IMAGE_IMPORT_DESCRIPTOR *imp = (IMAGE_IMPORT_DESCRIPTOR *)(g_base + dir->VirtualAddress);
    for (; imp->Name; imp++)
    {
        IMAGE_THUNK_DATA64 *names, *addrs;
        if (_stricmp((const char *)(g_base + imp->Name), dll) != 0)
            continue;
        names = (IMAGE_THUNK_DATA64 *)(g_base + imp->OriginalFirstThunk);
        addrs = (IMAGE_THUNK_DATA64 *)(g_base + imp->FirstThunk);
        for (; names->u1.AddressOfData; names++, addrs++)
        {
            IMAGE_IMPORT_BY_NAME *ibn;
            if (IMAGE_SNAP_BY_ORDINAL64(names->u1.Ordinal))
                continue;
            ibn = (IMAGE_IMPORT_BY_NAME *)(g_base + names->u1.AddressOfData);
            if (strcmp((const char *)ibn->Name, func) == 0)
            {
                DWORD old;
                void *orig = (void *)addrs->u1.Function;
                VirtualProtect(&addrs->u1.Function, 8, PAGE_READWRITE, &old);
                addrs->u1.Function = (ULONGLONG)hook;
                VirtualProtect(&addrs->u1.Function, 8, old, &old);
                return orig;
            }
        }
    }
    return NULL;
}

// sprintf (0x140001650): translated formats may reorder their arguments with %1$s %2$d ...
#define A_SPRINTF 0x140001650ULL
static const BYTE kSprintfPro[] = {0x48, 0x89, 0x54, 0x24, 0x10, 0x4c, 0x89, 0x44, 0x24, 0x18, 0x4c, 0x89, 0x4c, 0x24, 0x20, 0x53, 0x56, 0x57};
static int __cdecl my_sprintf(char *buf, const char *fmt, ...)
{
    va_list ap;
    int r;
    va_start(ap, fmt);
    r = strstr(fmt, "$") ? _vsprintf_p(buf, 0x7fffffff, fmt, ap) : vsprintf(buf, fmt, ap);
    va_end(ap);
    return r;
}

#ifdef GFJP_TEST
#include "testio.c"
#endif

static int install(void)
{
    if (!code_is(A_DRAW_TEXT, kDrawTextPro, sizeof kDrawTextPro) || !code_is(A_STR_WIDTH, kStrWidthPro, sizeof kStrWidthPro) ||
        !code_is(A_DRAW_ASCII, kDrawAsciiPro, sizeof kDrawAsciiPro) || !code_is(A_BLIT, kBlitPro, sizeof kBlitPro))
    {
        jp_log("not supported: unexpected code at the hook sites (other game version)\n");
        return 0;
    }
    jmp_abs(VA(A_DRAW_TEXT), (void *)my_draw_text);
    jmp_abs(VA(A_STR_WIDTH), (void *)my_str_width);
    if (code_is(A_SPRINTF, kSprintfPro, sizeof kSprintfPro))
        jmp_abs(VA(A_SPRINTF), (void *)my_sprintf);
    else
        jp_log("sprintf: unexpected code, positional formats unavailable\n");
    jp_log("text hooks installed\n");
    return 1;
}

// ---------------------------------------------------------------- version.dll passthrough
static HMODULE g_realVersion;
static FARPROC real_fn(const char *name)
{
    if (!g_realVersion)
    {
        char path[MAX_PATH];
        GetSystemDirectoryA(path, MAX_PATH);
        strcat(path, "\\version.dll");
        g_realVersion = LoadLibraryA(path);
    }
    return g_realVersion ? GetProcAddress(g_realVersion, name) : NULL;
}
#define PASS(ret, name, params, args)                          \
    ret WINAPI px_##name params                                \
    {                                                          \
        typedef ret(WINAPI * fn_t) params;                     \
        fn_t fp_ = (fn_t)real_fn(#name);                         \
        return fp_ ? fp_ args : (ret)0;                            \
    }
PASS(BOOL, GetFileVersionInfoA, (LPCSTR a, DWORD b, DWORD c, LPVOID d), (a, b, c, d))
PASS(BOOL, GetFileVersionInfoByHandle, (DWORD a, HANDLE b, LPVOID c, DWORD d), (a, b, c, d))
PASS(BOOL, GetFileVersionInfoExA, (DWORD a, LPCSTR b, DWORD c, DWORD d, LPVOID e), (a, b, c, d, e))
PASS(BOOL, GetFileVersionInfoExW, (DWORD a, LPCWSTR b, DWORD c, DWORD d, LPVOID e), (a, b, c, d, e))
PASS(DWORD, GetFileVersionInfoSizeA, (LPCSTR a, LPDWORD b), (a, b))
PASS(DWORD, GetFileVersionInfoSizeExA, (DWORD a, LPCSTR b, LPDWORD c), (a, b, c))
PASS(DWORD, GetFileVersionInfoSizeExW, (DWORD a, LPCWSTR b, LPDWORD c), (a, b, c))
PASS(DWORD, GetFileVersionInfoSizeW, (LPCWSTR a, LPDWORD b), (a, b))
PASS(BOOL, GetFileVersionInfoW, (LPCWSTR a, DWORD b, DWORD c, LPVOID d), (a, b, c, d))
PASS(DWORD, VerFindFileA, (DWORD a, LPCSTR b, LPCSTR c, LPCSTR d, LPSTR e, PUINT f, LPSTR g, PUINT h), (a, b, c, d, e, f, g, h))
PASS(DWORD, VerFindFileW, (DWORD a, LPCWSTR b, LPCWSTR c, LPCWSTR d, LPWSTR e, PUINT f, LPWSTR g, PUINT h), (a, b, c, d, e, f, g, h))
PASS(DWORD, VerInstallFileA, (DWORD a, LPCSTR b, LPCSTR c, LPCSTR d, LPCSTR e, LPCSTR f, LPSTR g, PUINT h), (a, b, c, d, e, f, g, h))
PASS(DWORD, VerInstallFileW, (DWORD a, LPCWSTR b, LPCWSTR c, LPCWSTR d, LPCWSTR e, LPCWSTR f, LPWSTR g, PUINT h), (a, b, c, d, e, f, g, h))
PASS(DWORD, VerLanguageNameA, (DWORD a, LPSTR b, DWORD c), (a, b, c))
PASS(DWORD, VerLanguageNameW, (DWORD a, LPWSTR b, DWORD c), (a, b, c))
PASS(BOOL, VerQueryValueA, (LPCVOID a, LPCSTR b, LPVOID *c, PUINT d), (a, b, c, d))
PASS(BOOL, VerQueryValueW, (LPCVOID a, LPCWSTR b, LPVOID *c, PUINT d), (a, b, c, d))

// ---------------------------------------------------------------- entry
extern int data_init(void); // data.c: translated files and exe strings

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH)
    {
        char exe[MAX_PATH], *p;
        DisableThreadLibraryCalls(inst);
        GetModuleFileNameA(NULL, exe, MAX_PATH);
        p = strrchr(exe, '\\');
        if (!p || _stricmp(p + 1, "Geneforge Mutagen.exe") != 0)
            return TRUE; // some other program loaded us: pass-through only
        *p = 0;
        strcpy(g_gameDir, exe);
        _snprintf(g_dataDir, sizeof g_dataDir, "%s\\geneforge_jp", exe);
        {
            char logp[MAX_PATH];
            _snprintf(logp, sizeof logp, "%s\\geneforge_jp.log", g_dataDir);
            g_log = fopen(logp, "w");
        }
        g_base = (BYTE *)GetModuleHandleA(NULL);
        jp_log("Geneforge JP: base=%p\n", g_base);
        load_config();
        if (install())
        {
            data_init();
#ifdef GFJP_TEST
            test_init();
#endif
        }
    }
    return TRUE;
}
