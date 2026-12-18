// Memory functions the compiler calls when it copies or clears structures.

#include <stddef.h>
#include <stdint.h>

void *memset(void *dest, int value, size_t count)
{
    uint8_t *destBytes = dest;

    while (count-- != 0) {
        *destBytes++ = value;
    }
    return dest;
}

void *memcpy(void *restrict dest, const void *restrict src, size_t count)
{
    uint8_t *destBytes = dest;
    const uint8_t *srcBytes = src;

    while (count-- != 0) {
        *destBytes++ = *srcBytes++;
    }
    return dest;
}
