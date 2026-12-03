"""Zero Global memorial maps that rAthena and the kRO lab client lack.

Each map in zerolab.ZERO_MAPS is read from the Zero client's GRF and becomes:
- an entry in db/import/map_cache.dat and map_index.txt (rAthena reads that
  cache first). db/import is git-ignored, so data derived from the Zero
  client stays out of the repository and is rebuilt from the client;
- <runtime_dir>/openkore/fields/<map>.fld2.gz. That folder also holds every
  field of the OpenKore tree (hard links, or copies across drives), so the lab
  bots point --fields at it and the tree stays untouched;
- its .gat, .gnd and .rsw in the client overlay (client.py calls
  client_files); their textures and models already exist in the lab client.

The original cistern encounter uses the server's Prontera Culvert terrain. Its OpenKore
field is generated from the server cache so Water Ball sees the same water.

The server and OpenKore get water from the same rule, rAthena's mapcache one:
a walkable cell whose bottom-left corner lies below the RSW water level is
water. OpenKore's shipped fields use another rule and disagree with rAthena
on about 15% of the water cells of 1@pump, which made Water Ball fail on cells
OpenKore took for water.

Usage: zero_maps.py
"""
import gzip, os, shutil, struct, zlib
import config, zerolab
from grf import Grf

IMPORTS = zerolab.REPO / "db" / "import"
FIELDS = config.OPENKORE / "fields"
RSW_NO_WATER = 1000000
GAT_WATER = 3
# OpenKore's .fld2 tile for each .gat cell type, as in the fields it ships.
FIELD_TILES = {0: 1, 1: 0, 3: 5, 5: 10}


def water_level(rsw):
    version = (rsw[4] << 8) | rsw[5]
    if rsw[:4] != b"GRSW" or not 0x104 <= version <= 0x205:
        return RSW_NO_WATER
    offset = 171 if version >= 0x205 else 167 if version >= 0x202 else 166
    return int(struct.unpack_from("<f", rsw, offset)[0])


def cells(gat, rsw):
    width, height = struct.unpack_from("<II", gat, 6)
    level = water_level(rsw)
    types = bytearray()
    for i in range(width * height):
        corner, = struct.unpack_from("<f", gat, 14 + i * 20)
        kind, = struct.unpack_from("<I", gat, 14 + i * 20 + 16)
        types.append(GAT_WATER if kind == 0 and level != RSW_NO_WATER and corner > level else kind)
    return width, height, bytes(types)


def map_cache(maps):
    body = b""
    for name, (width, height, types) in maps.items():
        packed = zlib.compress(types)
        body += struct.pack("<12shhi", name.encode(), width, height, len(packed)) + packed
    return struct.pack("<IHH", 8 + len(body), len(maps), 0) + body


def cells_from_cache(path, name):
    data = path.read_bytes()
    offset = 8
    for _ in range(struct.unpack_from("<H", data, 4)[0]):
        raw_name, width, height, size = struct.unpack_from("<12shhi", data, offset)
        offset += 20
        if raw_name.rstrip(b"\0") == name.encode("ascii"):
            return width, height, zlib.decompress(data[offset:offset + size])
        offset += size
    raise ValueError(f"{name} is missing from {path}")


def field(width, height, types):
    return gzip.compress(struct.pack("<HH", width, height) + bytes(FIELD_TILES.get(t, 0) for t in types), mtime=0)


def client_files(grf):
    return {f"data\\{name}.{ext}": grf.read(f"data\\{name}.{ext}") for name in zerolab.ZERO_MAPS for ext in ("gat", "gnd", "rsw")}


def link_tree_fields():
    FIELDS.mkdir(parents=True, exist_ok=True)
    for source in (config.path("openkore_tree") / "fields").iterdir():
        target = FIELDS / source.name
        if source.is_file() and not target.exists():
            try:
                os.link(source, target)
            except OSError:  # the tree is on another drive
                shutil.copyfile(source, target)


def write_if_changed(path, data):
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def write_server_field(name, cache):
    # The bundled OpenKore field can be a hard link. Replace the runtime copy.
    path = FIELDS / f"{name}.fld2.gz"
    data = field(*cells_from_cache(cache, name))
    if not path.exists() or path.read_bytes() != data:
        staged = path.with_suffix(".gz.tmp")
        staged.write_bytes(data)
        staged.replace(path)


def main():
    grf = Grf(config.path("zero_global_grf"))
    maps = {name: cells(grf.read(f"data\\{name}.gat"), grf.read(f"data\\{name}.rsw")) for name in zerolab.ZERO_MAPS}
    write_if_changed(IMPORTS / "map_cache.dat", map_cache(maps))
    write_if_changed(IMPORTS / "map_index.txt", ("\n".join(maps) + "\n").encode())
    link_tree_fields()
    for name, (width, height, types) in maps.items():
        write_if_changed(FIELDS / f"{name}.fld2.gz", field(width, height, types))
        print(f"{name}: {width}x{height}, {types.count(GAT_WATER)} water cells")
    write_server_field("prt_sewb2", zerolab.REPO / "db" / "map_cache.dat")
    write_server_field("prt_fild05", zerolab.REPO / "db" / "re" / "map_cache.dat")


if __name__ == "__main__":
    main()
