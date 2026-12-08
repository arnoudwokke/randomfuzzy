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

lib.fill_word.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int,
                          ctypes.c_char_p, ctypes.c_int]
count = 0
for index in sorted({s[1] for s in gen.STYLES[gen.FILLED:]}):
    image = gen.atlas(index)
    boxes = gen.LAYOUTS[gen.ATLASES[index][3]][0]
    for text in preview.NAMES + ['HAPPY', 'LEET', '1337', '7']:
        cells = (ctypes.c_int16 * (4 * len(text)))(*[v for c in text for v in boxes[c]])
        out = ctypes.create_string_buffer(20 * 80)
        lib.fill_word(b''.join(gen.rows(image)), 20, cells, len(text), out, 20)
        want = preview.fill_word(image.convert('L'), boxes, text).convert('1', dither=0)
        assert out.raw == b''.join(gen.rows(want)), f'fill differs: {index} {text}'
        count += 1
print('test_fill:', count, 'words identical')
