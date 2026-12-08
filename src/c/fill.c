#include "fill.h"

#include <string.h>

#include "grid.h"

#define WIDTH 144
#define GAP 3
#define NARROWEST 12     // an I keeps some body
#define MOST 8           // letters in a word
#define SHADOW 6

static uint8_t s_shape[FILL_STRIDE * FILL_HEIGHT];
static int16_t s_ends[MOST];     // right edge of every letter

static int prv_bit(const uint8_t *data, int stride, int x, int y) {
  return (data[y * stride + (x >> 3)] >> (x & 7)) & 1;
}

static void prv_set(uint8_t *data, int stride, int x, int y) {
  data[y * stride + (x >> 3)] |= 1 << (x & 7);
}

// Inside the letters? Outside the picture counts as not.
static int prv_on(int x, int y) {
  return x >= 0 && x < WIDTH && y >= 0 && y < FILL_HEIGHT && prv_bit(s_shape, FILL_STRIDE, x, y);
}

// All pixels within `r` inside the letters?
static int prv_deep(int x, int y, int r) {
  for (int dy = -r; dy <= r; dy++) {
    for (int dx = -r; dx <= r; dx++) {
      if (!prv_on(x + dx, y + dy)) {
        return 0;
      }
    }
  }
  return 1;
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

// Stretches the letters over `wide` x `high` pixels of s_shape.
static void prv_shape(const uint8_t *atlas, int atlas_stride, const FillBox *cells,
                      const uint8_t *letters, int count, int wide, int high) {
  FillBox ink[MOST];
  int weight[MOST];
  int total = 0;
  memset(s_shape, 0, sizeof(s_shape));
  for (int i = 0; i < count; i++) {
    if (atlas) {
      ink[i] = prv_ink(atlas, atlas_stride, cells[i]);
      weight[i] = ink[i].w > NARROWEST ? ink[i].w : NARROWEST;
    } else {
      ink[i] = (FillBox){0, 0, GRID_WIDTHS[letters[i]], GRID_HEIGHTS[letters[i]]};
      weight[i] = ink[i].w;
    }
    total += weight[i];
  }
  const int room = wide - GAP * (count - 1);
  int before = 0;
  for (int i = 0; i < count; i++) {
    const int from = room * before / total + GAP * i;
    before += weight[i];
    const int width = room * before / total + GAP * i - from;
    s_ends[i] = from + width;
    for (int y = 0; y < high; y++) {
      const int sy = ink[i].y + y * ink[i].h / high;
      for (int x = 0; x < width; x++) {
        const int sx = ink[i].x + x * ink[i].w / width;
        const int on = atlas ? prv_bit(atlas, atlas_stride, sx, sy)
                             : (GRID_LETTERS[letters[i]][sy] >> (ink[i].w - 1 - sx)) & 1;
        if (on) {
          prv_set(s_shape, FILL_STRIDE, from + x, y);
        }
      }
    }
  }
}

static int prv_root(int value) {
  int root = 0;
  while ((root + 1) * (root + 1) <= value) {
    root++;
  }
  return root;
}

// The pixel at (x, y) after the effect.
static int prv_effect(FillEffect effect, int x, int y, int level, int count) {
  switch (effect) {
    case FILL_SHADOW:
      if (prv_on(x, y)) {
        return 1;
      }
      if (prv_on(x - 1, y - 1) || prv_on(x - 1, y) || prv_on(x, y - 1)) {
        return 0;      // a thin black line between letter and shadow
      }
      for (int k = 2; k <= SHADOW; k++) {
        if (prv_on(x - k, y - k)) {
          return (x + y) & 1;
        }
      }
      return 0;
    case FILL_INLINE:
      return prv_on(x, y) && !(prv_deep(x, y, 2) && !prv_deep(x, y, 4));
    case FILL_OUTLINE:
      return prv_on(x, y) && !prv_deep(x, y, 2);
    case FILL_DOTS: {
      const int cx = x - x % 6 + 2, cy = y - y % 6 + 2;
      const int dx = x - cx, dy = y - cy;
      return prv_on(cx, cy) && dx * dx + dy * dy <= 5 && x % 6 != 5 && y % 6 != 5;
    }
    case FILL_SQUARES:
      return x % 5 != 4 && y % 5 != 4 && prv_on(x - x % 5 + 2, y - y % 5 + 2);
    case FILL_HOURGLASS:
      return prv_on(x, y) && (y >= level || !prv_deep(x, y, 2));
    case FILL_STREET: {
      int i = 0;
      while (i < count - 1 && x >= s_ends[i]) {
        i++;
      }
      if (!prv_on(x, y)) {
        return 0;
      }
      if (!prv_deep(x, y, 1)) {
        return 1;
      }
      switch (i % 4) {
        case 1:
          return !(x % 7 < 3 && y % 7 < 3);          // holes
        case 2:
          return (x + y) & 1;                        // grey
        case 3:
          return y % 5 < 3;                          // bars
        default:
          return 1;
      }
    }
    case FILL_SWIRL: {
      if (!prv_on(x, y)) {
        return 0;
      }
      if (!prv_deep(x, y, 3)) {
        return 1;
      }
      const int cx = x < 72 ? 28 : 112, cy = x < 72 ? 56 : 18;
      const int ring = prv_root((x - cx) * (x - cx) + (y - cy) * (y - cy));
      return ring % 9 >= 3 || (ring % 9 == 2 && ((x + y) & 1));
    }
    case FILL_WOBBLE: {
      static const int8_t SWAY[16] = {0, 0, 1, 1, 2, 1, 1, 0, 0, 0, -1, -1, -2, -1, -1, 0};
      return prv_on(x + SWAY[(y / 2) % 16], y);
    }
    default:
      return prv_on(x, y);
  }
}

void fill_word(const uint8_t *atlas, int atlas_stride, const FillBox *cells,
               const uint8_t *letters, int count, FillEffect effect, int level,
               uint8_t *out, int out_stride) {
  count = count > MOST ? MOST : count;
  // a shadow needs some room next to and under the letters
  const int room = effect == FILL_SHADOW ? SHADOW : 0;
  prv_shape(atlas, atlas_stride, cells, letters, count, WIDTH - room, FILL_HEIGHT - room);
  memset(out, 0, out_stride * FILL_HEIGHT);
  for (int y = 0; y < FILL_HEIGHT; y++) {
    for (int x = 0; x < WIDTH; x++) {
      if (prv_effect(effect, x, y, level, count)) {
        prv_set(out, out_stride, x, y);
      }
    }
  }
}
