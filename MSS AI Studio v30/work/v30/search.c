/* Count distinct query terms per passage. Strings are normalized in Python.
   Each bit in a row represents one term, enabling the same ranking on both paths. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <wchar.h>

__declspec(dllexport) void match_terms(const wchar_t *text, size_t len,
    const wchar_t **terms, int count, uint8_t *hits, size_t rows) {
    int heads[256], links[256];
    size_t widths[256];
    if (count > 256 || count < 1) return;
    for (int i=0; i<256; ++i) heads[i]=-1;
    for (int i=0; i<count; ++i) {
        unsigned slot=terms[i][0]&255;
        links[i]=heads[slot];
        heads[slot]=i;
        widths[i]=wcslen(terms[i]);
    }
    for (size_t row=0; row<rows; ++row) {
        size_t end=row*440+540;
        if (end>len) end=len;
        uint8_t *found=hits+row*count;
        for (size_t pos=row*440; pos<end; ++pos) {
            for (int k=heads[text[pos]&255]; k>=0; k=links[k]) {
                if (!found[k] && widths[k]<=end-pos &&
                    !memcmp(text+pos, terms[k], widths[k]*sizeof(wchar_t))) found[k]=1;
            }
        }
    }
}
