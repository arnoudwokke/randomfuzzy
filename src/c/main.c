// Random Fuzzy: "tussen twee en drie", in another style every quarter of an hour.
//
// Each style is one 1-bit atlas of letters and small words (tools/gen.py).
// tools/preview.py draws the face the same way: keep the two alike.
#include <pebble.h>
#include "atlas.h"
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
static int s_style = -1;
static int s_chosen = -1;       // the style picked in the settings, or -1
static int32_t s_until;         // until when (seconds since 1970); 0: for good

#define KEY_CHOSEN 1
#define KEY_UNTIL 2
static struct tm s_now;

// A part of the atlas in white, with a black edge so it can overlap others.
static void prv_stamp(GContext *ctx, GRect box, int x, int y) {
  static const int8_t EDGE[][2] = {{-2, -1}, {-2, 1}, {2, -1}, {2, 1}, {-1, -2}, {1, -2},
                                   {-1, 2},  {1, 2},  {-2, 0}, {2, 0}, {0, -2},  {0, 2}};
  GBitmap *part = gbitmap_create_as_sub_bitmap(s_atlas, box);
  if (!part) {
    return;
  }
  graphics_context_set_compositing_mode(ctx, GCompOpClear);
  for (unsigned i = 0; i < ARRAY_LENGTH(EDGE); i++) {
    graphics_draw_bitmap_in_rect(
        ctx, part, GRect(x + EDGE[i][0], y + EDGE[i][1], box.size.w, box.size.h));
  }
  graphics_context_set_compositing_mode(ctx, GCompOpOr);
  graphics_draw_bitmap_in_rect(ctx, part, GRect(x, y, box.size.w, box.size.h));
  gbitmap_destroy(part);
}

static GRect prv_glyph(char c) {
  const char *found = strchr(GLYPH_CHARS, c);
  return GLYPHS[found ? found - GLYPH_CHARS : 0];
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
    prv_stamp(ctx, box, x, y + (i % 2 ? 2 : 0));
    x += box.size.w + gap;
  }
}

static void prv_ruler(GContext *ctx, int minute) {
  const int x0 = 8, width = 127, y = 157;
  graphics_context_set_stroke_color(ctx, GColorWhite);
  graphics_context_set_fill_color(ctx, GColorWhite);
  graphics_draw_line(ctx, GPoint(x0, y), GPoint(x0 + width, y));
  for (int quarter = 0; quarter <= 4; quarter++) {
    const int x = x0 + width * quarter / 4;
    const int half = (quarter == 0 || quarter == 4) ? 6 : 3;
    graphics_draw_line(ctx, GPoint(x, y - half), GPoint(x, y + half));
  }
  graphics_fill_circle(ctx, GPoint(x0 + width * minute / 60, y), 5);
}

static void prv_draw(Layer *layer, GContext *ctx) {
  graphics_context_set_fill_color(ctx, GColorBlack);
  graphics_fill_rect(ctx, layer_get_bounds(layer), 0, GCornerNone);
  if (!s_atlas) {
    return;
  }
  // With Timeline Quick View the words move together and the ruler goes.
  const bool obstructed =
      layer_get_unobstructed_bounds(layer).size.h < layer_get_bounds(layer).size.h;
  const int y1 = obstructed ? 4 : 17;
  const int y2 = obstructed ? 55 : 87;
  const int middle = obstructed ? 52 : 78;
  const int hour = s_now.tm_hour, minute = s_now.tm_min;

  if (hour == LEET_HOUR && minute >= LEET_FROM && minute <= LEET_MINUTE) {
    const int left = LEET_MINUTE - minute;
    if (left == 0) {
      prv_big_word(ctx, "HAPPY", y1);
      prv_big_word(ctx, "LEET", y2);
    } else {
      const char digit[2] = {(char)('0' + left), '\0'};
      prv_big_word(ctx, digit, y1);
      prv_big_word(ctx, "1337", y2);
      prv_stamp(ctx, WORDS[WORD_NOG], 8, -1);
      const GRect words = WORDS[left > 1 ? WORD_MINUTEN_NAAR : WORD_MINUUT_NAAR];
      prv_stamp(ctx, words, (144 - words.size.w) / 2, middle);
    }
  } else {
    prv_big_word(ctx, NAMES[hour % 12], y1);
    prv_big_word(ctx, NAMES[(hour + 1) % 12], y2);
    prv_stamp(ctx, WORDS[WORD_TUSSEN], 24, -1);
    prv_stamp(ctx, WORDS[WORD_EN], 106, middle);
  }
  if (!obstructed) {
    prv_ruler(ctx, minute);
  }
}

// The style's atlas, unpacked from its resource into memory.
static bool prv_load_style(int style) {
  if (!s_atlas) {
    s_atlas = gbitmap_create_blank(GSize(144, ATLAS_HEIGHT), GBitmapFormat1Bit);
  }
  if (!s_atlas) {
    return false;
  }
  const ResHandle handle = resource_get_handle(STYLE_RESOURCES[style]);
  const size_t size = resource_size(handle);
  uint8_t *packed = malloc(size);
  if (!packed) {
    return false;
  }
  resource_load(handle, packed, size);
  unpack(packed, size, gbitmap_get_data(s_atlas), gbitmap_get_bytes_per_row(s_atlas),
         ATLAS_HEIGHT);
  free(packed);
  return true;
}

// The picked style while it lasts; otherwise another style every quarter, and
// the same time looks different the next day.
static void prv_update(const struct tm *t) {
  s_now = *t;
  if (s_chosen >= 0 && s_until != 0 && time(NULL) >= s_until) {
    s_chosen = -1;
    persist_delete(KEY_CHOSEN);
    persist_delete(KEY_UNTIL);
  }
  const int automatic = (t->tm_yday * 7 + t->tm_hour * 4 + t->tm_min / 15) % STYLE_COUNT;
  const int style = s_chosen >= 0 ? s_chosen : automatic;
  if (style != s_style && prv_load_style(style)) {
    s_style = style;
  }
  layer_mark_dirty(s_layer);
}

static void prv_refresh(void) {
  const time_t now = time(NULL);
  prv_update(localtime(&now));
}

// From the settings page: STYLE (-1: automatic) and HOURS (0: for good).
static void prv_received(DictionaryIterator *received, void *context) {
  const Tuple *style = dict_find(received, MESSAGE_KEY_STYLE);
  const Tuple *hours = dict_find(received, MESSAGE_KEY_HOURS);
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
  if (s_atlas) {
    gbitmap_destroy(s_atlas);
    s_atlas = NULL;
  }
}

int main(void) {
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
  app_message_open(64, 16);
  tick_timer_service_subscribe(MINUTE_UNIT, prv_tick);
  unobstructed_area_service_subscribe(
      (UnobstructedAreaHandlers){.did_change = prv_area_changed}, NULL);
  app_event_loop();
  unobstructed_area_service_unsubscribe();
  tick_timer_service_unsubscribe();
  window_destroy(s_window);
}
