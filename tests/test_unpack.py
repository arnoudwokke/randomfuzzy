"""The C unpacker must give back exactly what tools/gen.py packed."""
import ctypes
import sys

sys.path.insert(0, 'tools')
import gen

lib = ctypes.CDLL(sys.argv[1])
for i in range(len(gen.STYLES)):
    data = open(f'resources/styles/s{i:02d}.bin', 'rb').read()
    out = ctypes.create_string_buffer(20 * gen.ATLAS_H)
    lib.unpack(data, ctypes.c_size_t(len(data)), out, 20, gen.ATLAS_H)
    expected = b''.join(gen.rows(gen.atlas(i)))
    assert out.raw == expected, f'style {i} differs'
print('test_unpack:', len(gen.STYLES), 'styles identical')
