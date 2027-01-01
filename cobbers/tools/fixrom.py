"""Pads the ROM to a whole 64 KB and writes the header: title, code, and the checksum that every loader checks."""

import sys

import game

p = sys.argv[1]
d = bytearray(open(p, 'rb').read())
while len(d) % 0x10000:
    d.append(0xFF)
title, code = game.cartridge.rsplit(None, 1)
d[0xA0:0xB0] = title.encode().ljust(12, b'\0') + code.encode()
d[0xBD] = (-(sum(d[0xA0:0xBD]) + 0x19)) & 255
open(p, 'wb').write(d)
print('%s: %.2f MB, title %s, header checksum %02X' % (p, len(d) / 1048576, d[0xA0:0xAC].decode().strip('\0'), d[0xBD]))
