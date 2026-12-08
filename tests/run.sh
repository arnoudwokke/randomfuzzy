#!/bin/sh
# Run from the project root. Needs gcc, Pillow and the fonts of tools/gen.py.
set -e
gcc -shared -fPIC -Wall -Werror -o /tmp/unpack.so src/c/unpack.c src/c/fill.c
PYTHONDONTWRITEBYTECODE=1 python3 tests/test_unpack.py /tmp/unpack.so
