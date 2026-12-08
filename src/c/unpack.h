// Unpacks an atlas as tools/gen.py packs it. No Pebble calls: tested on a PC.
#pragma once
#include <stddef.h>
#include <stdint.h>

// Fills `rows` rows of 20 meaningful bytes, `stride` bytes apart.
void unpack(const uint8_t *in, size_t size, uint8_t *out, int stride, int rows);
