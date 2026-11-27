"""Static reader for Lua 5.1 (x86) bytecode data files.

Never executes the chunk: it walks the main function's instructions and rebuilds
only constant table constructors and global assignments. Globals read from other
files (JOBID, SKID) stay symbolic, e.g. Sym('JOBID.JT_WIZARD').
"""
import struct, sys


class Sym(str):
    pass


class Reader:
    def __init__(self, data, encoding='cp949'):
        assert data[:5] == b'\x1bLua\x51', 'not Lua 5.1 bytecode'
        assert data[7:12] == b'\x04\x04\x04\x08\x00', data[7:12]
        self.data, self.pos, self.encoding = data, 12, encoding

    def take(self, fmt):
        value = struct.unpack_from(fmt, self.data, self.pos)
        self.pos += struct.calcsize(fmt)
        return value[0] if len(value) == 1 else value

    def string(self):
        size = self.take('<I')
        text = self.data[self.pos:self.pos + size - 1] if size else None
        self.pos += size
        return text.decode(self.encoding, 'replace') if text is not None else None

    def function(self):
        self.string()
        self.take('<ii')
        self.take('<BBBB')
        code = [self.take('<I') for _ in range(self.take('<i'))]
        constants = []
        for _ in range(self.take('<i')):
            kind = self.take('<B')
            constants.append(None if kind == 0 else bool(self.take('<B')) if kind == 1
                             else self.take('<d') if kind == 3 else self.string())
        protos = [self.function() for _ in range(self.take('<i'))]
        lines = self.take('<i')
        self.pos += 4 * lines
        for _ in range(self.take('<i')):
            self.string()
            self.take('<ii')
        for _ in range(self.take('<i')):
            self.string()
        return code, constants, protos


def number(value):
    return int(value) if isinstance(value, float) and value.is_integer() else value


def evaluate(data, encoding='cp949'):
    code, k, _ = Reader(data, encoding).function()
    reg, glob = {}, {}

    def rk(x):
        return number(k[x & 0xFF]) if x & 0x100 else reg.get(x)

    i = 0
    while i < len(code):
        ins = code[i]
        op, a, c, b, bx = ins & 0x3F, (ins >> 6) & 0xFF, (ins >> 14) & 0x1FF, (ins >> 23) & 0x1FF, ins >> 14
        if op == 0:
            reg[a] = reg.get(b)
        elif op == 1:
            reg[a] = number(k[bx])
        elif op == 2:
            reg[a] = bool(b)
            i += 1 if c else 0
        elif op == 3:
            for r in range(a, b + 1):
                reg[r] = None
        elif op == 5:
            name = k[bx]
            reg[a] = glob.get(name, Sym(name))
        elif op == 6:
            base, key = reg.get(b), rk(c)
            reg[a] = Sym(f'{base}.{key}') if isinstance(base, Sym) else (base or {}).get(key)
        elif op == 7:
            glob[k[bx]] = reg.get(a)
        elif op == 9:
            target = reg.get(a)
            if isinstance(target, dict):
                target[rk(b)] = rk(c)
        elif op == 10:
            reg[a] = {}
        elif op == 34:
            if c == 0:
                i += 1
                c = code[i]
            target = reg[a]
            count = b if b else max(r for r in reg if r > a) - a
            for n in range(1, count + 1):
                target[(c - 1) * 50 + n] = reg.get(a + n)
        elif op == 30:
            break
        elif op in (22, 36, 28, 4, 8):
            pass
        else:
            raise ValueError(f'unsupported opcode {op} at {i}')
        i += 1
    return glob


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    for name, value in evaluate(open(sys.argv[1], 'rb').read()).items():
        print(name, type(value).__name__, len(value) if isinstance(value, dict) else value)
