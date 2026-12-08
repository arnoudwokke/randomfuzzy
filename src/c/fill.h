#pragma once
#include <stdint.h>

#define FILL_HEIGHT 80

typedef struct {
  int16_t x, y, w, h;
} FillBox;

// Stretches the glyphs (cells in a 1-bit atlas) to one word that fills `out`
// from edge to edge: 144 x FILL_HEIGHT.
void fill_word(const uint8_t *atlas, int atlas_stride, const FillBox *glyphs, int count,
               uint8_t *out, int out_stride);
