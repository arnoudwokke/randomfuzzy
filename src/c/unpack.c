// Run lengths (0..127: 1..128 bytes follow; 128..255: one byte, 3..130 times),
// and each row is XORed with the one above it.
#include "unpack.h"

#define ROW 20

void unpack(const uint8_t *in, size_t size, uint8_t *out, int stride, int rows) {
  size_t i = 0;
  int x = 0, y = 0;
  while (i < size && y < rows) {
    const uint8_t head = in[i++];
    const int run = head >= 128;
    const int count = run ? head - 128 + 3 : head + 1;
    for (int n = 0; n < count && y < rows; n++) {
      if (i >= size) {
        return;
      }
      const uint8_t value = run ? in[i] : in[i++];
      out[y * stride + x] = value ^ (y ? out[(y - 1) * stride + x] : 0);
      if (++x == ROW) {
        x = 0;
        y++;
      }
    }
    if (run) {
      i++;
    }
  }
}
