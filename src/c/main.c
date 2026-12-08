// Random Fuzzy: "tussen twee en drie", in another style every quarter of an hour.
//
// Each style is one 1-bit atlas of letters and small words (tools/gen.py).
// tools/preview.py draws the face the same way: keep the two alike.
#include <pebble.h>
#include "atlas.h"
#include "fill.h"
#include "unpack.h"

#define LEET_HOUR 13
#define LEET_MINUTE 37
#define LEET_FROM 30

// e stands for É
static const char *const NAMES[12] = {"TWAALF", "eeN", "TWEE", "DRIE", "VIER", "VIJF",
                                      "ZES", "ZEVEN", "ACHT", "NEGEN", "TIEN", "ELF"};

static Window *s_window;
static Layer *s_layer;
static GBitmap *s_atlas;
static GBitmap *s_scene;       // decorations, if the style has them
static GBitmap *s_word;        // one stretched word, for edge to edge styles
static int s_style = -1;
static int s_chosen = -1;       // the style picked in the settings, or -1
static int32_t s_until;         // until when (seconds since 1970); 0: for good

#define KEY_CHOSEN 1
#define KEY_UNTIL 2
#define KEY_INTERVAL 3

static int s_interval = 2;      // minutes between two styles, when automatic
static struct tm s_now;

static const Style *prv_style(void) {
  return &STYLES[s_style < 0 ? 0 : s_style];
}

// A part of a bitmap in the ink colour, with an edge in the background colour so
// it can overlap others.
static void prv_stamp(GContext *ctx, GBitmap *from, GRect box, int x, int y) {
  static const int8_t EDGE[][2] = {{-2, -1}, {-2, 1}, {2, -1}, {2, 1}, {-1, -2}, {1, -2},
                                   {-1, 2},  {1, 2},  {-2, 0}, {2, 0}, {0, -2},  {0, 2}};
  GBitmap *part = from ? gbitmap_create_as_sub_bitmap(from, box) : NULL;
  if (!part) {
    return;
  }
  const bool inverted = prv_style()->inverted;
  graphics_context_set_compositing_mode(ctx, inverted ? GCompOpOr : GCompOpClear);
  for (unsigned i = 0; i < ARRAY_LENGTH(EDGE); i++) {
    graphics_draw_bitmap_in_rect(
        ctx, part, GRect(x + EDGE[i][0], y + EDGE[i][1], box.size.w, box.size.h));
  }
  graphics_context_set_compositing_mode(ctx, inverted ? GCompOpClear : GCompOpOr);
  graphics_draw_bitmap_in_rect(ctx, part, GRect(x, y, box.size.w, box.size.h));
  gbitmap_destroy(part);
}

static GRect prv_glyph(char c) {
  const char *found = strchr(GLYPH_CHARS, c);
  return GLYPHS[prv_style()->layout][found ? found - GLYPH_CHARS : 0];
}

// A word in big letters, centred; long words let their letters overlap.
static void prv_big_word(GContext *ctx, const char *text, int y) {
  const int n = strlen(text);
  int sum = 0;
  for (int i = 0; i < n; i++) {
    sum += prv_glyph(text[i]).size.w;
  }
  int gap = 1;
  if (n > 1 && sum + gap * (n - 1) > 142) {
    gap = -((sum - 142 + n - 2) / (n - 1));
  }
  int x = (144 - sum - gap * (n - 1)) / 2;
  for (int i = 0; i < n; i++) {
    const GRect box = prv_glyph(text[i]);
    prv_stamp(ctx, s_atlas, box, x, y + (i % 2 ? 2 : 0));
    x += box.size.w + gap;
  }
}

// A word stretched from edge to edge, top at `y`.
static void prv_filled_word(GContext *ctx, const char *text, int y) {
  const Style *style = prv_style();
  FillBox boxes[8];
  uint8_t letters[8];
  int n = strlen(text);
  n = n > 8 ? 8 : n;
  for (int i = 0; i < n; i++) {
    const char *found = strchr(GLYPH_CHARS, text[i]);
    letters[i] = found ? found - GLYPH_CHARS : 0;
    const GRect box = prv_glyph(text[i]);
    boxes[i] = (FillBox){box.origin.x, box.origin.y, box.size.w, box.size.h};
  }
  // the hourglass fills the screen from below as the hour goes by
  const int level = 163 - s_now.tm_min * 163 / 60 - y;
  fill_word(style->grid ? NULL : gbitmap_get_data(s_atlas), gbitmap_get_bytes_per_row(s_atlas),
            boxes, letters, n, (FillEffect)style->effect, level, gbitmap_get_data(s_word),
            gbitmap_get_bytes_per_row(s_word));
  graphics_context_set_compositing_mode(ctx, GCompOpOr);
  graphics_draw_bitmap_in_rect(ctx, s_word, GRect(0, y, 144, FILL_HEIGHT));
}

// A big word: stretched when `filled`, else centred.
static void prv_word(GContext *ctx, const char *text, int y, bool filled) {
  if (filled) {
    prv_filled_word(ctx, text, y);
  } else {
    prv_big_word(ctx, text, y);
  }
}

// The ink of a small word within its box in the atlas.
static GRect prv_trimmed(GRect box) {
  const uint8_t *data = gbitmap_get_data(s_atlas);
  const int stride = gbitmap_get_bytes_per_row(s_atlas);
  int left = box.size.w, right = -1, top = box.size.h, bottom = -1;
  for (int y = 0; y < box.size.h; y++) {
    for (int x = 0; x < box.size.w; x++) {
      const int ax = box.origin.x + x, ay = box.origin.y + y;
      if ((data[ay * stride + (ax >> 3)] >> (ax & 7)) & 1) {
        left = x < left ? x : left;
        right = x > right ? x : right;
        top = y < top ? y : top;
        bottom = y > bottom ? y : bottom;
      }
    }
  }
  if (right < 0) {
    return box;
  }
  return GRect(box.origin.x + left, box.origin.y + top, right - left + 1, bottom - top + 1);
}

static int prv_within(int value, int low, int high) {
  return value < low ? low : (value > high ? high : value);
}

// A small word in a box with a border and a drop shadow, centred on (cx, cy),
// so it stays readable on top of anything.
static void prv_label(GContext *ctx, Word word, int cx, int cy) {
  const GRect ink = prv_trimmed(WORDS[prv_style()->layout][word]);
  const int w = ink.size.w, h = ink.size.h;
  const int x = prv_within(cx - w / 2, 3, 144 - w - 5);
  const int y = prv_within(cy - h / 2, 3, 168 - h - 5);
  GBitmap *part = gbitmap_create_as_sub_bitmap(s_atlas, ink);
  if (!part) {
    return;
  }
  graphics_context_set_fill_color(ctx, GColorBlack);
  graphics_fill_rect(ctx, GRect(x - 2, y - 2, w + 7, h + 7), 5, GCornersAll);   // shadow
  graphics_fill_rect(ctx, GRect(x - 3, y - 3, w + 6, h + 6), 5, GCornersAll);
  graphics_context_set_fill_color(ctx, GColorWhite);
  graphics_fill_rect(ctx, GRect(x - 2, y - 2, w + 4, h + 4), 4, GCornersAll);
  graphics_context_set_fill_color(ctx, GColorBlack);
  graphics_fill_rect(ctx, GRect(x - 1, y - 1, w + 2, h + 2), 3, GCornersAll);
  graphics_context_set_compositing_mode(ctx, GCompOpOr);
  graphics_draw_bitmap_in_rect(ctx, part, GRect(x, y, w, h));
  gbitmap_destroy(part);
}

static void prv_ruler(GContext *ctx, int minute) {
  // a thin ruler under huge and edge to edge letters
  const bool huge = prv_style()->layout != 0 || prv_style()->filled;
  const GColor ink = prv_style()->inverted ? GColorBlack : GColorWhite;
  const int x0 = 8, width = 127, y = huge ? 165 : 157;
  graphics_context_set_stroke_color(ctx, ink);
  graphics_context_set_fill_color(ctx, ink);
  graphics_draw_line(ctx, GPoint(x0, y), GPoint(x0 + width, y));
  for (int quarter = 0; quarter <= 4; quarter++) {
    const int x = x0 + width * quarter / 4;
    const bool end = quarter == 0 || quarter == 4;
    const int half = huge ? 2 : (end ? 6 : 3);
    graphics_draw_line(ctx, GPoint(x, y - half), GPoint(x, y + half));
  }
  graphics_fill_circle(ctx, GPoint(x0 + width * minute / 60, y), huge ? 2 : 5);
}

static void prv_draw(Layer *layer, GContext *ctx) {
  const bool inverted = prv_style()->inverted;
  graphics_context_set_fill_color(ctx, inverted ? GColorWhite : GColorBlack);
  graphics_fill_rect(ctx, layer_get_bounds(layer), 0, GCornerNone);
  if (!s_atlas) {
    return;
  }
  // With Timeline Quick View the words move together; ruler and scene go.
  const bool obstructed =
      layer_get_unobstructed_bounds(layer).size.h < layer_get_bounds(layer).size.h;
  const bool huge = prv_style()->layout != 0;
  const bool filled = prv_style()->filled && s_word && !obstructed;
  const int hour = s_now.tm_hour, minute = s_now.tm_min;
  const bool leet = hour == LEET_HOUR && minute >= LEET_FROM && minute <= LEET_MINUTE;
  const char *first = leet ? "" : NAMES[hour % 12];
  int y1 = obstructed ? 4 : 17;
  int y2 = obstructed ? 55 : 87;
  int middle = obstructed ? 52 : 78;
  if (huge) {
    y1 = obstructed ? -9 : (first[0] == 'e' ? 12 : -4);
    y2 = obstructed ? 39 : 82;
    middle = obstructed ? 46 : 72;
  }
  if (filled) {
    y1 = 0;
    y2 = 83;
    middle = 71;
  }

  if (leet) {
    const int left = LEET_MINUTE - minute;
    if (left == 0) {
      prv_word(ctx, "HAPPY", y1, filled);
      prv_word(ctx, "LEET", y2, filled);
    } else {
      const char digit[2] = {(char)('0' + left), '\0'};
      prv_word(ctx, digit, y1, filled);
      prv_word(ctx, "1337", y2, filled);
      prv_label(ctx, WORD_NOG, 30, 0);
      const Word word = left > 1 ? WORD_MINUTEN_NAAR : WORD_MINUUT_NAAR;
      prv_label(ctx, word, 72, middle + 12);
    }
  } else {
    prv_word(ctx, first, y1, filled);
    prv_word(ctx, NAMES[(hour + 1) % 12], y2, filled);
    if (s_scene && !obstructed) {
      prv_stamp(ctx, s_scene, GRect(0, 0, 144, SCENE_HEIGHT), 0, 0);
    }
    prv_label(ctx, WORD_TUSSEN, 62, 0);
    prv_label(ctx, WORD_EN, 123, middle + 12);
  }
  if (!obstructed) {
    prv_ruler(ctx, minute);
  }
}

// A packed resource as a new bitmap of 144 x `height`.
static GBitmap *prv_unpacked(uint32_t resource, int height) {
  GBitmap *bitmap = gbitmap_create_blank(GSize(144, height), GBitmapFormat1Bit);
  const ResHandle handle = resource_get_handle(resource);
  const size_t size = resource_size(handle);
  uint8_t *packed = malloc(size);
  if (bitmap && packed) {
    resource_load(handle, packed, size);
    unpack(packed, size, gbitmap_get_data(bitmap), gbitmap_get_bytes_per_row(bitmap), height);
  } else if (bitmap) {
    gbitmap_destroy(bitmap);
    bitmap = NULL;
  }
  free(packed);
  return bitmap;
}

static void prv_free_style(void) {
  if (s_atlas) {
    gbitmap_destroy(s_atlas);
    s_atlas = NULL;
  }
  if (s_scene) {
    gbitmap_destroy(s_scene);
    s_scene = NULL;
  }
  if (s_word) {
    gbitmap_destroy(s_word);
    s_word = NULL;
  }
}

static void prv_load_style(int style) {
  const Style *wanted = &STYLES[style];
  prv_free_style();
  s_style = style;
  s_atlas = prv_unpacked(wanted->atlas, ATLAS_HEIGHTS[wanted->layout]);
  s_scene = wanted->scene ? prv_unpacked(wanted->scene, SCENE_HEIGHT) : NULL;
  s_word = wanted->filled ? gbitmap_create_blank(GSize(144, FILL_HEIGHT), GBitmapFormat1Bit) : NULL;
}

// The picked style while it lasts; otherwise the next one every `s_interval`
// minutes, in steps of 7 so that look-alikes do not follow each other.
static void prv_update(const struct tm *t) {
  s_now = *t;
  if (s_chosen >= 0 && s_until != 0 && time(NULL) >= s_until) {
    s_chosen = -1;
    persist_delete(KEY_CHOSEN);
    persist_delete(KEY_UNTIL);
  }
  const int slot = (t->tm_yday * 24 * 60 + t->tm_hour * 60 + t->tm_min) / s_interval;
  const int automatic = (slot * 7 + t->tm_yday) % STYLE_COUNT;
  const int style = s_chosen >= 0 ? s_chosen : automatic;
  if (style != s_style || !s_atlas) {
    prv_load_style(style);
  }
  layer_mark_dirty(s_layer);
}

static void prv_refresh(void) {
  const time_t now = time(NULL);
  prv_update(localtime(&now));
}

// From the settings page: STYLE (-1: automatic), HOURS (0: for good) and
// INTERVAL (minutes between styles).
static void prv_received(DictionaryIterator *received, void *context) {
  const Tuple *style = dict_find(received, MESSAGE_KEY_STYLE);
  const Tuple *hours = dict_find(received, MESSAGE_KEY_HOURS);
  const Tuple *interval = dict_find(received, MESSAGE_KEY_INTERVAL);
  if (interval && interval->value->int32 >= 2 && interval->value->int32 <= 24 * 60) {
    s_interval = interval->value->int32;
    persist_write_int(KEY_INTERVAL, s_interval);
  }
  if (!style || !hours) {
    return;
  }
  const int32_t chosen = style->value->int32;
  const int32_t lasting = hours->value->int32;
  s_chosen = (chosen >= 0 && chosen < STYLE_COUNT) ? (int)chosen : -1;
  s_until = (s_chosen >= 0 && lasting > 0) ? (int32_t)time(NULL) + lasting * 3600 : 0;
  persist_write_int(KEY_CHOSEN, s_chosen);
  persist_write_int(KEY_UNTIL, s_until);
  prv_refresh();
}

static void prv_tick(struct tm *t, TimeUnits changed) {
  prv_update(t);
}

static void prv_area_changed(void *context) {
  layer_mark_dirty(s_layer);
}

static void prv_load(Window *window) {
  Layer *root = window_get_root_layer(window);
  s_layer = layer_create(layer_get_bounds(root));
  layer_set_update_proc(s_layer, prv_draw);
  layer_add_child(root, s_layer);
  prv_refresh();
}

static void prv_unload(Window *window) {
  layer_destroy(s_layer);
  prv_free_style();
}

int main(void) {
  if (persist_exists(KEY_INTERVAL)) {
    const int interval = persist_read_int(KEY_INTERVAL);
    s_interval = (interval >= 2 && interval <= 24 * 60) ? interval : 2;
  }
  if (persist_exists(KEY_CHOSEN)) {
    const int chosen = persist_read_int(KEY_CHOSEN);
    s_chosen = (chosen >= 0 && chosen < STYLE_COUNT) ? chosen : -1;
    s_until = persist_read_int(KEY_UNTIL);
  }
  s_window = window_create();
  window_set_background_color(s_window, GColorBlack);
  window_set_window_handlers(s_window,
                             (WindowHandlers){.load = prv_load, .unload = prv_unload});
  window_stack_push(s_window, false);
  app_message_register_inbox_received(prv_received);
  app_message_open(96, 16);
  tick_timer_service_subscribe(MINUTE_UNIT, prv_tick);
  unobstructed_area_service_subscribe(
      (UnobstructedAreaHandlers){.did_change = prv_area_changed}, NULL);
  app_event_loop();
  unobstructed_area_service_unsubscribe();
  tick_timer_service_unsubscribe();
  window_destroy(s_window);
}
