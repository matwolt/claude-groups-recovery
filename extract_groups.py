#!/usr/bin/env python3
"""
Extract custom sidebar groups + chat assignments from a BACKUP of the Claude
Desktop app's `Local Storage/leveldb` folder.

Pure-Python LevelDB (SST) + Snappy reader — no native dependencies.

Usage:
    python extract_groups.py "PATH/TO/backup/Local Storage/leveldb" -o groups.json
"""
import struct, re, glob, os, json, argparse


# ---------- Snappy block decompression (pure python) ----------
def snappy_decompress(data):
    pos = shift = 0
    while True:
        b = data[pos]; pos += 1
        shift += 7
        if not (b & 0x80):
            break
    out = bytearray()
    while pos < len(data):
        tag = data[pos]; pos += 1
        t = tag & 3
        if t == 0:
            l = tag >> 2
            if l < 60:
                length = l + 1
            else:
                nb = l - 59
                length = int.from_bytes(data[pos:pos + nb], 'little') + 1
                pos += nb
            out += data[pos:pos + length]; pos += length
        else:
            if t == 1:
                length = 4 + ((tag >> 2) & 7)
                offset = ((tag >> 5) << 8) | data[pos]; pos += 1
            elif t == 2:
                length = (tag >> 2) + 1
                offset = int.from_bytes(data[pos:pos + 2], 'little'); pos += 2
            else:
                length = (tag >> 2) + 1
                offset = int.from_bytes(data[pos:pos + 4], 'little'); pos += 4
            s = len(out) - offset
            for i in range(length):
                out.append(out[s + i])
    return bytes(out)


def _rvarint(d, p):
    r = s = 0
    while True:
        b = d[p]; p += 1
        r |= (b & 0x7f) << s
        if not (b & 0x80):
            break
        s += 7
    return r, p


def _read_block(f, off, size):
    f.seek(off); raw = f.read(size)
    f.seek(off + size); ctype = f.read(1)[0]
    if ctype == 0:
        return raw
    if ctype == 1:
        return snappy_decompress(raw)
    return b''


def _entries(block):
    nr = struct.unpack('<I', block[-4:])[0]
    end = len(block) - 4 - nr * 4
    p, prev, out = 0, b'', []
    while p < end:
        sh, p = _rvarint(block, p)
        ns, p = _rvarint(block, p)
        vl, p = _rvarint(block, p)
        k = prev[:sh] + block[p:p + ns]; p += ns
        v = block[p:p + vl]; p += vl
        out.append((k, v)); prev = k
    return out


def dump_ldb(path):
    """Return the concatenated decompressed data blocks of one .ldb SST file."""
    buf = bytearray()
    with open(path, 'rb') as f:
        f.seek(0, 2); fsize = f.tell()
        f.seek(fsize - 48); footer = f.read(48)
        p = 0
        _, p = _rvarint(footer, p); _, p = _rvarint(footer, p)      # metaindex handle
        idx_off, p = _rvarint(footer, p); idx_size, p = _rvarint(footer, p)  # index handle
        index_block = _read_block(f, idx_off, idx_size)
        for _, v in _entries(index_block):
            vp = 0
            d_off, vp = _rvarint(v, vp); d_size, vp = _rvarint(v, vp)
            try:
                buf += _read_block(f, d_off, d_size)
            except Exception:
                pass
    return bytes(buf)


def extract(leveldb_dir):
    text = bytearray()
    for path in glob.glob(os.path.join(leveldb_dir, '*.ldb')):
        try:
            text += dump_ldb(path)
        except Exception as e:
            print(f'  (skip {os.path.basename(path)}: {e})')
    for path in glob.glob(os.path.join(leveldb_dir, '*.log')):
        with open(path, 'rb') as f:
            text += f.read()
    s = text.decode('latin-1')

    # group definitions  {"id":"cg-...","name":"..."}
    groups = {}
    for m in re.finditer(r'\{"id":"(cg-[0-9a-f-]+)","name":"((?:[^"\\]|\\.)*)"', s):
        groups.setdefault(m.group(1), m.group(2))

    # richest assignments blob (chatKey -> cg-id). Handles both the flat
    # "customGroupAssignments":{...} and per-scope "assignments":{...} shapes.
    best = {}
    for key in ('customGroupAssignments', 'assignments'):
        for m in re.finditer(r'"' + key + r'":\{([^{}]*)\}', s):
            pairs = dict(re.findall(r'"([^"]+)":"(cg-[0-9a-f-]+)"', m.group(1)))
            if len(pairs) > len(best):
                best = pairs

    custom_groups = [{"id": cg, "name": nm} for cg, nm in groups.items()]
    return {"customGroups": custom_groups, "customGroupAssignments": best}


def main():
    ap = argparse.ArgumentParser(description="Extract Claude sidebar groups from a backup leveldb folder.")
    ap.add_argument("leveldb_dir", help="Path to backup 'Local Storage/leveldb' folder")
    ap.add_argument("-o", "--out", default="groups.json")
    args = ap.parse_args()

    if not os.path.isdir(args.leveldb_dir):
        raise SystemExit(f"Not a directory: {args.leveldb_dir}")

    data = extract(args.leveldb_dir)
    with open(args.out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    print(f"Groups found     : {len(data['customGroups'])}")
    print(f"Assignments found: {len(data['customGroupAssignments'])}")
    print(f"Written          : {args.out}")
    print("\nGroup names:")
    for g in data["customGroups"]:
        n = sum(1 for v in data["customGroupAssignments"].values() if v == g["id"])
        print(f"  - {g['name']}  ({n} chats)")


if __name__ == "__main__":
    main()
