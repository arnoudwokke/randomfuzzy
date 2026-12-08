#pragma once
#include <stdbool.h>
#include <stdint.h>

#define FILL_HEIGHT 80
#define FILL_STRIDE 20     // bytes per row of the 144 pixels wide result

// What happens to the stretched letters
typedef enum {
  FILL_SOLID,
  FILL_SHADOW,      // a grey shadow falling to the lower right
  FILL_INLINE,      // a racing stripe inside the edge
  FILL_OUTLINE,     // only the edge
  FILL_DOTS,        // built from dots
  FILL_SQUARES,     // built from little squares
  FILL_HOURGLASS,   // hollow above `level`, solid below it
  FILL_STREET,      // every letter another texture
  FILL_SWIRL,       // rings like a seventies poster
  FILL_WOBBLE       // the rows sway
} FillEffect;

typedef struct {
  int16_t x, y, w, h;
} FillBox;

// Makes one word that fills `out` (144 x FILL_HEIGHT, 1 bit) from edge to edge.
// With `atlas` the letters are the cells `cells` of that 1-bit bitmap; without
// it they come from the 5 pixel wide letters in grid.h. `letters` are indices
// in GLYPH_CHARS.
void fill_word(const uint8_t *atlas, int atlas_stride, const FillBox *cells,
               const uint8_t *letters, int count, FillEffect effect, int level,
               uint8_t *out, int out_stride);
