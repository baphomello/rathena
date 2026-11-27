"""GRF 0x200/0x300 reader and a minimal 0x200 writer (stdlib only, no encryption)."""
import re, struct, zlib


class Grf:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            head = f.read(46)
            assert head[:15] == b"Master of Magic" or head[:13] == b"Event Horizon", path
            if struct.unpack_from("<I", head, 42)[0] == 0x300:
                offset, = struct.unpack_from("<Q", head, 30)
                count, = struct.unpack_from("<I", head, 38)
                f.seek(offset + 46 + 4)
                wide = True
            else:
                offset, seed, raw, _ = struct.unpack_from("<IIII", head, 30)
                count = raw - seed - 7
                f.seek(offset + 46)
                wide = False
            packed, _ = struct.unpack("<II", f.read(8))
            table = zlib.decompress(f.read(packed))
        self.entries = {}
        pos = 0
        for _ in range(count):
            end = table.index(b"\0", pos)
            name = table[pos:end].decode("cp949", "replace")
            pos = end + 1
            layout = "<IIIBQ" if wide else "<IIIBI"
            self.entries[name.lower()] = (name, *struct.unpack_from(layout, table, pos))
            pos += struct.calcsize(layout)

    def find(self, pattern):
        rx = re.compile(pattern, re.I)
        return [entry[0] for key, entry in self.entries.items() if rx.search(key)]

    def read(self, name):
        _, packed, aligned, real, flags, offset = self.entries[name.lower()]
        assert flags & 1 and not flags & 6, "encrypted or not a file"
        with open(self.path, "rb") as f:
            f.seek(offset + 46)
            data = f.read(aligned)
        return zlib.decompress(data[:packed]) if packed != real else data[:real]


def build_grf(files):
    body, table = bytearray(), bytearray()
    for name, data in files.items():
        packed = zlib.compress(data)
        table += name.encode("cp949") + b"\0" + struct.pack("<IIIBI", len(packed), len(packed), len(data), 1, len(body))
        body += packed
    packed_table = zlib.compress(bytes(table))
    header = b"Master of Magic\0" + bytes(14) + struct.pack("<IIII", len(body), 0, len(files) + 7, 0x200)
    return header + bytes(body) + struct.pack("<II", len(packed_table), len(table)) + packed_table
