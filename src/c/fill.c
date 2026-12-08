#include "fill.h"

#include <string.h>

#define WIDTH 144
#define GAP 3
#define NARROWEST 12     // an I keeps some body
#define MOST 8           // letters in a word

static int prv_bit(const uint8_t *data, int stride, int x, int y) {
  return (data[y * stride + (x >> 3)] >> (x & 7)) & 1;
}

// The part of a cell that has ink; the whole cell if it is empty.
static FillBox prv_ink(const uint8_t *atlas, int stride, FillBox cell) {
  int left = cell.w, right = -1, top = cell.h, bottom = -1;
  for (int y = 0; y < cell.h; y++) {
    for (int x = 0; x < cell.w; x++) {
      if (prv_bit(atlas, stride, cell.x + x, cell.y + y)) {
        left = x < left ? x : left;
        right = x > right ? x : right;
        top = y < top ? y : top;
        bottom = y > bottom ? y : bottom;
      }
    }
  }
  if (right < 0) {
    return cell;
  }
  return (FillBox){cell.x + left, cell.y + top, right - left + 1, bottom - top + 1};
}

void fill_word(const uint8_t *atlas, int atlas_stride, const FillBox *glyphs, int count,
               uint8_t *out, int out_stride) {
  FillBox ink[MOST];
  int weight[MOST];
  int total = 0;
  memset(out, 0, out_stride * FILL_HEIGHT);
  count = count > MOST ? MOST : count;
  for (int i = 0; i < count; i++) {
    ink[i] = prv_ink(atlas, atlas_stride, glyphs[i]);
    weight[i] = ink[i].w > NARROWEST ? ink[i].w : NARROWEST;
    total += weight[i];
  }
  const int room = WIDTH - GAP * (count - 1);
  int before = 0;
  for (int i = 0; i < count; i++) {
    const int from = room * before / total + GAP * i;
    before += weight[i];
    const int width = room * before / total + GAP * i - from;
    for (int y = 0; y < FILL_HEIGHT; y++) {
      const int sy = ink[i].y + y * ink[i].h / FILL_HEIGHT;
      for (int x = 0; x < width; x++) {
        if (prv_bit(atlas, atlas_stride, ink[i].x + x * ink[i].w / width, sy)) {
          out[y * out_stride + ((from + x) >> 3)] |= 1 << ((from + x) & 7);
        }
      }
    }
  }
}
