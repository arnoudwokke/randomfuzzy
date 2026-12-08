"""The C unpacker must give back exactly what tools/gen.py packed."""
import ctypes
import sys

sys.path.insert(0, 'tools')
import gen

lib = ctypes.CDLL(sys.argv[1])
items = [(f'a{i:02d}', gen.atlas(i)) for i in range(len(gen.ATLASES))]
items += [(f'd{i:02d}', s().convert('1')) for i, s in enumerate(gen.decor.SCENES)]
for name, image in items:
    data = open(f'resources/styles/{name}.bin', 'rb').read()
    out = ctypes.create_string_buffer(20 * image.height)
    lib.unpack(data, ctypes.c_size_t(len(data)), out, 20, image.height)
    assert out.raw == b''.join(gen.rows(image)), f'{name} differs'
print('test_unpack:', len(items), 'pictures identical')

import preview

count = 0
for name, (grid, effect) in gen.FILLS.items():
    index = next(s[1] for s in gen.STYLES if s[0] == name)
    image = gen.atlas(index).convert('L')
    boxes = gen.LAYOUTS[gen.ATLASES[index][3]][0]
    for text in preview.NAMES + ['HAPPY', 'LEET', '1337', '7']:
        word = preview.fill_word(image, boxes, text, grid, effect, 40)
        left, _, right, _ = word.getbbox()
        assert left <= 6 and right >= 132, f'{name} {text} is not wide: {left}..{right}'
        count += 1
print('test_fill:', count, 'words fill the width')
