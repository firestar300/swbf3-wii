"""Apply a community .res mod (FRD resource sources) to the Wii disc's compiled .war files.

The PC releases of these mods ship .res text and expect a resource compiler; the Wii build only
reads the compiled files in assets/bf/embed_wi_v4. This tool does that compile:

  templates/*.res  ->  templates.war. Every templates source of the disc is in data_wii.pak; the
                       tool compiles the originals and the mod's versions the way FRD's compiler
                       does (inheritance, |=, field definitions, arrays), and writes only the
                       records that differ: changed templates get new records (their path-table
                       entry is repointed), new templates and components get new entries. The
                       compiler rebuilds the original sources of the affected files record for
                       record (checked on all of them).
  mgrsetup/X.res,  ->  mgrsetup/X.war, setup/M/M.war: the mod file (decompiled with FRD's
  setup/M/M.res        decompiler) is compared with the disc file field by field; new fields and
                       records are added, changed values rewritten, fields the mod removed are
                       dropped (not root entries: those stay; nor the soundPad* music pads).

Each file it changes is kept as <file>.pre_<name>; --revert --name <name> puts them back.
Revert mods in the reverse order they were applied.

usage:  python res_mod.py <DATA> <mod folder> --name vehicles [--dry-run] [--skip setup/x/y.res]
                [--keep RECORD] [--set RECORD.FIELD=VALUE] [--no-delete NAME] [--leave PATH]
        python res_mod.py <DATA> --name vehicles --revert
"""
import argparse, os, re, shutil, struct, sys


u32 = lambda d, o: struct.unpack('>I', d[o:o + 4])[0]


class War:
    def __init__(s, p):
        d = open(p, 'rb').read() if isinstance(p, str) else p
        h = [u32(d, 4 * i) for i in range(17)]
        s.hdr = h
        ds, dsz, nm, nsz, st, ssz, bl, bn, tb, tn = h[4:14]
        assert ds == 0x44 and nm == ds + dsz and st == nm + nsz and bl == st + ssz and tb == bl + 4 * bn
        s.data = bytearray(d[ds:ds + dsz])
        s.names = bytearray(d[nm:nm + nsz])
        s.strs = bytearray(d[st:st + ssz])
        s.blocks = [u32(d, bl + 4 * i) for i in range(bn)]
        ps = tb + 8 * tn
        s.pstr = bytearray(d[ps:h[0]])
        s.table = [(u32(d, tb + 8 * i), u32(d, tb + 8 * i + 4) - ps) for i in range(tn)]
        tr = h[0]
        cnt = u32(d, tr)
        s.fix_hdr = [u32(d, tr + 4 + 4 * i) for i in range(cnt - tn)]
        assert [u32(d, tr + 4 + 4 * (cnt - tn + i)) for i in range(tn)] == [tb + 8 * i + 4 for i in range(tn)]
        assert tr + 4 + 4 * cnt == len(d)
        s._names_idx = None; s._strs_idx = None; s._pidx = None

    # ---------- serialize
    def to_bytes(s):
        ds = 0x44
        nm = ds + len(s.data); st = nm + len(s.names); bl = st + len(s.strs)
        tb = bl + 4 * len(s.blocks); ps = tb + 8 * len(s.table)
        pstr = bytes(s.pstr)
        tr = ps + len(pstr)
        assert tr % 4 == 0
        h = list(s.hdr)
        h[0] = tr; h[4:14] = [ds, len(s.data), nm, len(s.names), st, len(s.strs), bl, len(s.blocks), tb, len(s.table)]
        out = bytearray(struct.pack('>17I', *h))
        out += s.data + s.names + s.strs
        out += struct.pack('>%dI' % len(s.blocks), *s.blocks)
        for a, b in s.table: out += struct.pack('>II', a, b + ps)
        out += pstr
        fx = s.fix_hdr + [tb + 8 * i + 4 for i in range(len(s.table))]
        out += struct.pack('>I', len(fx)) + struct.pack('>%dI' % len(fx), *fx)
        return bytes(out)

    # ---------- helpers
    def u(s, o): return u32(s.data, o)
    def f(s, o): return struct.unpack('>f', s.data[o:o + 4])[0]

    @staticmethod
    def cstr(b, o):
        return b[o:b.index(b'\0', o)].decode('latin1')

    def name(s, off): return s.cstr(s.names, off)
    def string(s, off): return s.cstr(s.strs, off)
    def path(s, i): return s.cstr(s.pstr, s.table[i][1])

    def pidx(s):
        if s._pidx is None:
            s._pidx = {}
            for i in range(len(s.table)):
                s._pidx.setdefault(s.path(i), i)
        return s._pidx

    def name_off(s, n, add=True):
        if s._names_idx is None:
            s._names_idx = {}
            o = 0
            for part in bytes(s.names).split(b'\0'):
                s._names_idx.setdefault(part.decode('latin1'), o); o += len(part) + 1
        if n in s._names_idx: return s._names_idx[n]
        if not add: return None
        # append (keep 4-byte padded size)
        while s.names.endswith(b'\0\0'): s.names = s.names[:-1]
        o = len(s.names); s.names += n.encode('latin1') + b'\0'
        while len(s.names) % 4: s.names += b'\0'
        s._names_idx[n] = o
        return o

    def str_off(s, v):
        if s._strs_idx is None:
            s._strs_idx = {}
            o = 0
            for part in bytes(s.strs).split(b'\0'):
                s._strs_idx.setdefault(part.decode('latin1'), o); o += len(part) + 1
        if v in s._strs_idx: return s._strs_idx[v]
        while s.strs.endswith(b'\0\0'): s.strs = s.strs[:-1]
        o = len(s.strs); s.strs += v.encode('latin1') + b'\0'
        while len(s.strs) % 4: s.strs += b'\0'
        s._strs_idx[v] = o
        return o

    # ---------- semantic decode
    def rec_fields(s, off):
        assert s.u(off) == 8, hex(off)
        cls = s.u(off + 4); n = s.u(off + 8) >> 16
        fl = []
        for i in range(n):
            h = s.u(off + 12 + 8 * i); v = s.u(off + 16 + 8 * i); t = h >> 24
            fl.append((s.name(h & 0xffffff), t, s.value(t, v, off + 16 + 8 * i)))
        return cls, fl

    def value(s, t, v, p):
        if t == 0x10: return s.string(v) if v < len(s.strs) else ('G', v)
        if t == 0x08: return round(struct.unpack('>f', s.data[p:p + 4])[0], 5)
        if t == 0x04: return v if v < 0x80000000 else v - 2 ** 32
        if t == 0x20:
            cls, fl = s.rec_fields(v)
            if not fl and 0 < cls <= len(s.table): return ('ref', s.path(cls - 1))
            return ('inline', s.clsname(cls), fl)
        if t == 0x40:
            w = s.u(v + 4); ty = w >> 24; n = w & 0xffff
            assert s.u(v) == 0x10
            els = []
            for k in range(n):
                e = s.u(v + 8 + 4 * k)
                if ty == 2: els.append(round(s.f(v + 8 + 4 * k), 5))
                elif ty == 0x04: els.append(s.string(e))
                elif ty == 0x01: els.append(e if e < 0x80000000 else e - 2 ** 32)
                elif ty == 0x20:
                    cls, fl = s.rec_fields(e)
                    els.append(('ref', s.path(cls - 1)) if not fl and 0 < cls <= len(s.table) else ('inline', s.clsname(cls), fl))
                else: els.append(('?', ty, e))
            return ('arr', ty, (w >> 16) & 0xff, els)
        return ('?', t, v)

    def clsname(s, cls):
        return s.path(cls - 1) if 0 < cls <= len(s.table) else None

    def decode(s, path):
        i = s.pidx()[path]
        cls, fl = s.rec_fields(s.table[i][0])
        return s.clsname(cls), fl


# ------------------------------------------------------------- .res parser
def strip_comments(t):
    t = t.replace('\r', ''); o = []; i = 0; n = len(t)
    while i < n:
        c = t[i]
        if c == '"':
            j = i + 1
            while t[j] != '"': j += 2 if t[j] == chr(92) else 1
            o.append(t[i:j + 1]); i = j + 1
        elif t.startswith('//', i):
            j = t.find('\n', i); i = n if j < 0 else j
        elif t.startswith('/*', i):
            j = t.find('*/', i + 2); i = n if j < 0 else j + 2
        else: o.append(c); i += 1
    return ''.join(o)


TOK = re.compile(r'"(?:\\.|[^"\\])*"|\|=|\+=|[{}\[\]=,:;]|[^\s{}\[\]=,:;"|]+|\|')


class Node:
    """kind: F (field), A (array), B (block)"""
    def __init__(s, kind, **kw): s.kind = kind; s.__dict__.update(kw)
    def __repr__(s): return '%s(%s)' % (s.kind, {k: v for k, v in s.__dict__.items() if k not in ('kind', 'items')})
    def __eq__(s, o): return isinstance(o, Node) and s.__dict__ == o.__dict__


def parse_res(text, top_items=False):
    toks = TOK.findall(strip_comments(text))
    i = 0; tpls = []

    def items_until_close(i):
        items = []; pend = []
        while True:
            t = toks[i]
            if t == '}':
                assert not pend or pend == [';'], (pend, toks[i - 10:i + 3])
                return items, i + 1
            if t == ';': i += 1; continue
            if t in ('=', '|=', '+='):
                key = pend[-1]; assert len(pend) == 1, (pend, toks[i - 5:i + 5])
                v = toks[i + 1]; pend = []
                items.append(Node('F', key=key, op=t, val=v)); i += 2; continue
            if t == '[':
                assert toks[i + 1] == ']', toks[i - 3:i + 5]
                key = pend[-1]; typ = pend[0] if len(pend) == 2 else None
                assert len(pend) in (1, 2), pend
                pend = []; j = i + 2
                if toks[j] == '=': j += 1
                assert toks[j] == '{', toks[i - 3:j + 5]
                j += 1; vals = []
                while toks[j] != '}':
                    if toks[j] == ',': j += 1; continue
                    if toks[j] == '{':
                        sub, j = items_until_close(j + 1); vals.append(('rec', sub)); continue
                    vals.append(toks[j]); j += 1
                items.append(Node('A', key=key, typ=typ, vals=vals)); i = j + 1; continue
            if t == '{':
                assert len(pend) in (1, 2), (pend, toks[i - 5:i + 5])
                typ = pend[0] if len(pend) == 2 else None; name = pend[-1]; pend = []
                sub, i = items_until_close(i + 1)
                items.append(Node('B', typ=typ, name=name, items=sub)); continue
            pend.append(t); i += 1

    if top_items:
        toks.append('}')
        return items_until_close(0)[0]
    while i < len(toks):
        t = toks[i]
        if t == 'template':
            name = toks[i + 1]; i += 2; parent = None
            if toks[i] == ':': parent = toks[i + 1]; i += 2
            assert toks[i] == '{', (name, toks[i:i + 5])
            items, i = items_until_close(i + 1)
            tpls.append(Node('T', name=name, parent=parent, items=items))
        elif t == ';': i += 1
        elif t == '#include': i += 2
        else:
            raise ValueError('top level token %r near %r' % (t, toks[i:i + 8]))
    return tpls


# ------------------------------------------------------------- compiler (semantic)
NUM = re.compile(r'^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?[fF]?$')


def scalar(tok):
    if tok.startswith('"'): return 0x10, re.sub(r'\\(.)', r'\1', tok[1:-1], flags=re.S)
    if NUM.match(tok):
        if re.search(r'[.fFeE]', tok): return 0x08, round(struct.unpack('>f', struct.pack('>f', float(tok.rstrip('fF'))))[0], 5)
        return 0x04, int(tok)
    return 0x10, tok


class Compiler:
    def __init__(s, war):
        s.war = war; s.recs = {}

    def get(s, path):
        if path in s.recs: return s.recs[path]
        if path in s.war.pidx(): return s.war.decode(path)
        return None

    def lookup(s, cls, key, depth=0):
        while cls and depth < 64:
            r = s.get(cls)
            if r is None: return None
            for k, t, v in reversed(r[1]):
                if k == key: return (t, v)
            cls = r[0]; depth += 1
        return None

    def field_def(s, cls, name, depth=0):
        while cls and depth < 64:
            p = '.%s.%s' % (cls, name)
            if p in s.recs or p in s.war.pidx(): return p
            r = s.get(cls)
            if r is None: return None
            cls = r[0]; depth += 1
        return None

    def template(s, T):
        s.comp(T.name, T.parent, T.items)

    def comp(s, path, cls, items):
        fields = []

        def put(k, t, v):
            for i, f in enumerate(fields):
                if f[0] == k: fields[i] = (k, t, v); return
            fields.append((k, t, v))

        for nd in items:
            if nd.kind == 'F':
                t, v = scalar(nd.val)
                if nd.op == '|=':
                    inh = None
                    for f in fields:
                        if f[0] == nd.key: inh = (f[1], f[2])
                    if inh is None: inh = s.lookup(cls, nd.key)
                    if inh and inh[0] == 0x10 and isinstance(inh[1], str) and inh[1]:
                        v = inh[1] + '|' + v
                put(nd.key, t, v)
            elif nd.kind == 'A':
                els = []; ty = None
                for x in nd.vals:
                    if isinstance(x, tuple):
                        ty = 0x20; sub = '%s.%s.%d' % (path, nd.key, len(els)); els.append(('rec', x[1])); continue
                    t, v = scalar(x)
                    if nd.typ == 'float' and t == 0x04: t, v = 0x08, float(v)
                    els.append(v); ty = t if ty is None or ty == t else (0x08 if {ty, t} == {0x04, 0x08} else ty)
                if ty == 0x08: els = [float(e) for e in els]
                aty = {0x08: 2, 0x10: 4, 0x04: 1, 0x20: 0x20, None: 2}[ty]
                put(nd.key, 0x40, ('arr', aty, 0xff, els))
            else:
                if nd.typ and '-field' in nd.typ:
                    fcls = nd.typ
                    if fcls == 'inherited-field': fcls = s.field_def(cls, nd.name)
                    dflt = [x for x in nd.items if x.kind == 'F' and x.key == 'default']
                    if dflt:
                        t, v = scalar(dflt[-1].val); put(nd.name, t, v)
                    sub = Compiler(s.war); sub.recs = s.recs
                    sub.comp('.%s.%s' % (path, nd.name), fcls, [x for x in nd.items if not (x.kind == 'F' and x.key == 'default')])
                    continue
                child = path + '.' + nd.name
                if nd.typ: ccls = nd.typ
                else:
                    inh = None
                    for f in fields:
                        if f[0] == nd.name: inh = (f[1], f[2])
                    if inh is None: inh = s.lookup(cls, nd.name)
                    ccls = inh[1][1] if inh and inh[0] == 0x20 and inh[1][0] == 'ref' else None
                s.comp(child, ccls, nd.items)
                put(nd.name, 0x20, ('ref', child))
        s.recs[path] = (cls, fields)


# ------------------------------------------------------------- whole-set compile + diff + emit
def compile_all(war, texts, passes=2):
    c = Compiler(war); errs = []
    for _ in range(passes):
        for name, text in texts:
            for T in parse_res(text):
                try: c.template(T)
                except Exception as e: errs.append((name, T.name, repr(e)[:100]))
    return c.recs, errs


def emit(war, recs, paths):
    """append records for `paths` (semantic recs) to war; repoint/add path table entries"""
    pidx = war.pidx()
    # allocate indices for new paths
    for p in paths:
        if p not in pidx:
            war.name_off(p)  # the game interns path names through the names section
            o = len(war.pstr); war.pstr += p.encode('latin1') + b'\0'
            war.table.append((0, o)); pidx[p] = len(war.table) - 1
    while len(war.pstr) % 4: war.pstr += b'\0'
    newrec, newarr = [], []

    def idx1(name):
        if name is None: return 0xffffffff
        if name not in pidx: raise KeyError('class/path not found: %s' % name)
        return pidx[name] + 1

    def alloc(words, lst):
        off = len(war.data); war.data += struct.pack('>%dI' % len(words), *words); lst.append(off); return off

    def fbits(x): return struct.unpack('>I', struct.pack('>f', x))[0]

    for p in paths:
        cls, fl = recs[p]
        body = []
        for k, t, v in fl:
            key = (t << 24) | war.name_off(k)
            if t == 0x10: val = war.str_off(v)
            elif t == 0x08: val = fbits(v)
            elif t == 0x04: val = v & 0xffffffff
            elif t == 0x20:
                assert v[0] == 'ref', v
                val = alloc([8, idx1(v[1]), 0x0000ffff], newrec)
            elif t == 0x40:
                _, aty, b2, els = v
                if aty == 2: ws = [fbits(e) for e in els]
                elif aty == 4: ws = [war.str_off(e) for e in els]
                elif aty == 1: ws = [e & 0xffffffff for e in els]
                else: raise ValueError('array type %x in %s.%s' % (aty, p, k))
                val = alloc([0x10, (aty << 24) | (b2 << 16) | len(ws)] + ws, newarr)
            else: raise ValueError(t)
            body += [key, val]
        off = alloc([8, idx1(cls), (len(fl) << 16) | 0xffff] + body, newrec)
        war.table[pidx[p]] = (off, war.table[pidx[p]][1])
    # block list: records after the last record entry, arrays at the end
    last = max(i for i, b in enumerate(war.blocks) if b >> 24 == 0x20)
    war.blocks[last + 1:last + 1] = [0x20000000 | o for o in newrec]
    war.blocks += [0x40000000 | o for o in newarr]
    war._pidx = None
class GWar:
    def __init__(s, data, name='?'):
        s.name = name
        s.d = bytearray(data)
        t = s.u(0); n = s.u(t)
        s.fix = [s.u(t + 4 + 4 * i) for i in range(n)]
        assert len(s.d) == t + 4 + 4 * n, name
        del s.d[t:]

    def u(s, o): return struct.unpack('>I', s.d[o:o + 4])[0]
    def w(s, o, v): struct.pack_into('>I', s.d, o, v)
    def sec(s, i): return s.u(0x10 + 8 * i), s.u(0x14 + 8 * i)
    def cstr(s, o): return s.d[o:s.d.index(b'\0', o)].decode('latin1')

    def keyname(s, h):
        t = h >> 24
        if t & 2: return GLOB.tpl.name(h & 0xffffff)
        return s.cstr(s.sec(1)[0] + (h & 0xffffff))

    def sval(s, v):
        if v >= 0x1000000:
            assert v >> 24 == 2, hex(v)
            return GLOB.tpl.string(v & 0xffffff)
        return s.cstr(s.sec(2)[0] + v)

    def fields(s, roff):
        a = s.sec(0)[0] + roff
        assert s.u(a) == 8, (s.name, hex(roff))
        n = s.u(a + 8) >> 16
        return s.u(a + 4), [(s.u(a + 12 + 8 * k), s.u(a + 16 + 8 * k), a + 16 + 8 * k) for k in range(n)]

    def node(s, roff):
        """('rec', cls, [(key, type, value)])"""
        cls, fl = s.fields(roff)
        out = []
        for h, v, p in fl:
            t = h >> 24; k = s.keyname(h); bt = t & ~2
            if bt == 0x10: val = s.sval(v)
            elif bt == 0x08: val = round(struct.unpack('>f', s.d[p:p + 4])[0], 5)
            elif bt == 0x04: val = v if v < 0x80000000 else v - 2 ** 32
            elif bt == 0x20: val = s.node(v)
            elif bt == 0x40: val = s.arr(v)
            else: val = ('?', t, v)
            out.append((k, t, val))
        return ('rec', cls, out)

    def arr(s, aoff):
        a = s.sec(0)[0] + aoff
        assert s.u(a) == 0x10
        w = s.u(a + 4); ty = w >> 24; n = w & 0xffff
        els = []
        for k in range(n):
            e = s.u(a + 8 + 4 * k)
            if ty == 2: els.append(round(struct.unpack('>f', s.d[a + 8 + 4 * k:a + 12 + 4 * k])[0], 5))
            elif ty == 4: els.append(s.sval(e))
            elif ty == 1: els.append(e if e < 0x80000000 else e - 2 ** 32)
            elif ty == 8: els.append(s.node(e))
            else: els.append(('?', ty, e))
        return ('arr', ty, (w >> 16) & 0xff, els)

    def root(s): return s.node(0)

    def grow(s, i, data):
        off, size = s.sec(i)
        pos = off + size
        s.d[pos:pos] = data
        fix = []
        for p in s.fix:
            q = p + len(data) if p >= pos else p
            v = s.u(q)
            if v >= pos: s.w(q, v + len(data))
            fix.append(q)
        s.fix = fix
        s.w(0x14 + 8 * i, size + len(data))
        s.w(0, len(s.d))
        return size

    def bytes(s):
        n = len(s.d)
        assert s.u(0) == n and all(0 <= p <= n - 4 and 0 <= s.u(p) <= n for p in s.fix)
        return bytes(s.d) + struct.pack('>I', len(s.fix)) + b''.join(struct.pack('>I', p) for p in s.fix)


def fbits(x): return struct.unpack('>I', struct.pack('>f', x))[0]


class Merger:
    def __init__(s, g):
        s.g = g; s.log = []; s.blob = bytearray(); s.base = None
        s.newstr = {}; s.newname = {}; s.delete = False; s.keep_prefix = ('soundPad',); s.leave = set()

    # ---- string / name allocation (local sections grow at the end)
    def name_key(s, k, t):
        if k in GLOB.tn: return ((t | 2) << 24) | GLOB.tn[k]
        o = s.local(1, k); return (t << 24) | o

    def local(s, sec, txt):
        g = s.g
        off, size = g.sec(sec)
        b = txt.encode('latin1') + b'\0'
        p = off - 1
        while True:
            p = g.d.find(b, p + 1, off + size)
            if p < 0: break
            if p == off or g.d[p - 1] == 0: return p - off
        return g.grow(sec, b)

    def sref(s, v):
        if v in GLOB.ts: return 0x02000000 | GLOB.ts[v]
        return s.local(2, v)

    # ---- encoding of new data (appended to the data section)
    def put(s, words):
        off = s.base + len(s.blob)
        s.blob += b''.join(struct.pack('>I', w) if isinstance(w, int) else struct.pack('>I', 0) for w in words)
        s.pend += [(off + 4 * i, w) for i, w in enumerate(words) if not isinstance(w, int)]
        return off

    def enc_field(s, nd):
        """-> (keyword, valueword)"""
        if nd.kind == 'F':
            t, v = scalar(nd.val)
            val = s.sref(v) if t == 0x10 else (fbits(v) if t == 0x08 else v & 0xffffffff)
            return s.name_key(nd.key, t), val
        if nd.kind == 'A':
            return s.name_key(nd.key, 0x40), s.enc_arr(nd)
        return s.name_key(nd.name, 0x20), s.enc_rec(nd.typ, nd.items)

    def enc_arr(s, nd):
        els = nd.vals
        if els and isinstance(els[0], tuple):
            offs = [s.enc_rec(None, e[1]) for e in els]
            return s.put([0x10, 0x08ff0000 | len(offs)] + offs)
        sc = [scalar(x) for x in els]
        if nd.typ == 'float' or any(t == 0x08 for t, _ in sc): return s.put([0x10, 0x02ff0000 | len(sc)] + [fbits(float(v)) for _, v in sc])
        if nd.typ == 'int' or (sc and all(t == 0x04 for t, _ in sc)): return s.put([0x10, 0x01ff0000 | len(sc)] + [v & 0xffffffff for _, v in sc])
        if not sc: return s.put([0x10, 0x02ff0000])
        return s.put([0x10, 0x04ff0000 | len(sc)] + [s.sref(v) for _, v in sc])

    def enc_rec(s, typ, items):
        cls = 0xffffffff
        if typ:
            if typ not in GLOB.tp: raise KeyError('class %s not in templates.war' % typ)
            cls = GLOB.tp[typ] + 1
        pairs = []
        for nd in items:
            pairs += list(s.enc_field(nd))
        n = len(pairs) // 2
        return s.put([8, cls, (n << 16) | 0xffff] + pairs)

    # ---- diff
    def same(s, h, v, p, nd):
        g = s.g; t = (h >> 24) & ~2
        if nd.kind == 'F':
            tt, vv = scalar(nd.val)
            if t != tt:
                if t == 0x08 and tt == 0x04: return abs(struct.unpack('>f', g.d[p:p + 4])[0] - vv) < 1e-4
                return False
            if t == 0x10: return g.sval(v) == vv
            if t == 0x08: return abs(struct.unpack('>f', g.d[p:p + 4])[0] - vv) <= 1e-4 * max(1, abs(vv))
            return v == (vv & 0xffffffff)
        if nd.kind == 'A':
            if t != 0x40: return False
            a = g.arr(v)
            if nd.vals and isinstance(nd.vals[0], tuple): return None  # record arrays: compared elsewhere
            sc = [scalar(x) for x in nd.vals]
            if len(sc) != len(a[3]): return False
            for (tt, vv), e in zip(sc, a[3]):
                if isinstance(e, float) or isinstance(vv, float):
                    if abs(float(e) - float(vv)) > 1e-4 * max(1, abs(float(vv))): return False
                elif e != vv: return False
            return True
        return t == 0x20

    def diff(s, roff, items, path, edits):
        g = s.g
        cls, fl = g.fields(roff)
        byname = {}
        for i, (h, v, p) in enumerate(fl): byname.setdefault(g.keyname(h), []).append(i)
        used = set(); add = []
        for nd in items:
            k = nd.key if nd.kind != 'B' else nd.name
            idx = [i for i in byname.get(k, []) if i not in used]
            if path + '/' + k in s.leave:  # --leave: this field or record stays as the disc has it
                if idx: used.add(idx[0])
                continue
            if not idx:
                if nd.kind == 'B' and nd.typ and nd.typ not in GLOB.tp:
                    # an unknown class name (a typo in the mod, e.g. chrTempleEntry): use the class
                    # its siblings in this record have, as the PC compiler does for a known field
                    sib = [g.u(g.sec(0)[0] + v + 4) for h, v, p in fl if (h >> 24) & ~2 == 0x20]
                    if not sib: raise KeyError('class %s not in templates.war (%s/%s)' % (nd.typ, path, k))
                    c = max(set(sib), key=sib.count)
                    nm = [n for n, i in GLOB.tp.items() if i + 1 == c]
                    s.log.append("NOTE  %s/%s: unknown class %s, using the siblings' class %s" % (path, k, nd.typ, nm[0] if nm else hex(c)))
                    nd.typ = nm[0] if nm else nd.typ
                add.append(nd); s.log.append('NEW   %s/%s' % (path, k)); continue
            i = idx[0]; used.add(i); h, v, p = fl[i]
            if nd.kind == 'B':
                if (h >> 24) & ~2 != 0x20: s.log.append('KIND  %s/%s' % (path, k)); continue
                s.diff(v, nd.items, path + '/' + k, edits); continue
            sm = s.same(h, v, p, nd)
            if sm is None:
                a = g.arr(v)
                recs = [e for e in nd.vals]
                if len(recs) != len(a[3]): s.log.append('RARR  %s/%s %d->%d' % (path, k, len(a[3]), len(recs))); edits.append(('set', p, h, nd)); continue
                aoff = g.sec(0)[0] + v
                for j, e in enumerate(recs): s.diff(g.u(aoff + 8 + 4 * j), e[1], '%s/%s#%d' % (path, k, j), edits)
                continue
            if not sm:
                s.log.append('VAL   %s/%s' % (path, k)); edits.append(('set', p, h, nd))
        dels = set()
        for i, (h, v, p) in enumerate(fl):
            if i not in used:
                s.log.append('GONE  %s/%s' % (path, g.keyname(h)))
                if s.delete and roff != 0 and not g.keyname(h).startswith(s.keep_prefix): dels.add(i)
        if add or dels: edits.append(('add', roff, add, path, dels))

    def run(s, items, apply=True):
        edits = []
        s.diff(0, items, '', edits)
        if not apply or not edits: return edits
        g = s.g
        s.base = g.sec(0)[1]; s.pend = []
        moved = {}
        for e in edits:
            if e[0] == 'set':
                _, p, h, nd = e
                kw, vw = s.enc_field(nd)
                s.pend.append((('abs', p - 4), kw)) if not isinstance(kw, int) else g.w(p - 4, kw)
                if isinstance(vw, int): g.w(p, vw)
                else: s.pend.append((('abs', p), vw))
            else:
                _, roff, add, path, dels = e
                cls, fl = g.fields(roff)
                pairs = []
                for i, (h, v, p) in enumerate(fl):
                    if i not in dels: pairs += [h, v]
                for nd in add: pairs += list(s.enc_field(nd))
                n = len(pairs) // 2
                if not add:  # only deletions: rewrite in place (smaller)
                    a = g.sec(0)[0] + roff
                    g.w(a + 8, (n << 16) | 0xffff)
                    for j, w in enumerate(pairs): g.w(a + 12 + 4 * j, w)
                    continue
                new = s.put([8, cls, (n << 16) | 0xffff] + pairs)
                moved[roff] = new
        # repoint references to moved records (parse-based)
        allrefs = {}
        for old in moved:
            if old == 0: raise ValueError('root record cannot move')
            refs = s.refs(old)
            if len(refs) != 1: raise ValueError('record %x has %d references' % (old, len(refs)))
            allrefs[old] = refs[0]
        d0 = g.sec(0)[0]
        for old, new in moved.items():
            p = allrefs[old]
            g.w(p, new)
            for R, RN in moved.items():
                Ra = d0 + R; Rl = 12 + 8 * (g.u(Ra + 8) >> 16)
                if Ra <= p < Ra + Rl:  # the parent moved too: patch its copy
                    struct.pack_into('>I', s.blob, RN - s.base + (p - Ra), new)
        # strings / names: grow sections, then resolve pending words
        names = list(s.newname); strs = list(s.newstr)
        nmap, smap = {}, {}
        if names:
            o = g.sec(1)[1]; b = b''
            for n in names: nmap[n] = o + len(b); b += n.encode('latin1') + b'\0'
            g.grow(1, b + b'\0' * (-len(b) % 8))
        if strs:
            o = g.sec(2)[1]; b = b''
            for n in strs: smap[n] = o + len(b); b += n.encode('latin1') + b'\0'
            g.grow(2, b + b'\0' * (-len(b) % 8))

        def res(w):
            if isinstance(w, int): return w
            if w[0] == 'pending': return (nmap if w[1] == 1 else smap)[w[2]]
            raise ValueError(w)
        blob = s.blob
        for pos, w in s.pend:
            if isinstance(pos, tuple):
                # key word of an in-place edit: keep its type byte
                continue
            val = res(w)
            struct.pack_into('>I', blob, pos - s.base, val)
        # in-place pending
        for pos, w in s.pend:
            if isinstance(pos, tuple):
                p = pos[1]; val = res(w)
                if p % 8 == 0 + (g.sec(0)[0] % 8) and False: pass
                g.w(p, val)
        # key words of new data carry the type in the top byte: pending names were stored as (t<<24)|off
        g.grow(0, bytes(blob))
        pad = -len(g.d) % 4  # the relocation table that follows must stay word-aligned
        if pad: g.grow(2, bytes(pad))
        return edits

    def refs(s, target):
        g = s.g; out = []
        def walk(roff, seen):
            if roff in seen: return
            seen.add(roff)
            cls, fl = g.fields(roff)
            for h, v, p in fl:
                t = (h >> 24) & ~2
                if t == 0x20:
                    if v == target: out.append(p)
                    walk(v, seen)
                elif t == 0x40:
                    a = g.sec(0)[0] + v; w = g.u(a + 4)
                    if w >> 24 == 8:
                        for k in range(w & 0xffff):
                            e = g.u(a + 8 + 4 * k)
                            if e == target: out.append(a + 8 + 4 * k)
                            walk(e, seen)
        walk(0, set())
        return out




# ------------------------------------------------------------- driver
class GLOB:
    tpl = tn = ts = tp = None


def set_templates(war):
    GLOB.tpl = war
    war._names_idx = None; war._strs_idx = None; war._pidx = None
    war.name_off('', add=False); war.str_off('true')
    GLOB.tn, GLOB.ts, GLOB.tp = war._names_idx, war._strs_idx, war.pidx()


def pak_sources(assets):
    """every templates .res source in data_wii.pak: [(entry, text, set of template names)]"""
    d = open(os.path.join(assets, 'data_wii.pak'), 'rb').read()
    n = struct.unpack('>I', d[4:8])[0]
    ents = [struct.unpack('>IIII', d[0x10 + i * 16:0x20 + i * 16]) for i in range(n)]
    pak = open(os.path.join(assets, 'data_wii.pak.00'), 'rb').read()
    out = []
    for i, (sz, _, o, _) in enumerate(ents):
        b = pak[o:o + sz]
        if not re.search(rb'^\s*template\s+\w', b, re.M): continue
        text = b.decode('latin1')
        try: tp = parse_res(text)
        except Exception: continue
        if tp: out.append(('data_wii.pak entry %d' % i, text, {t.name for t in tp}))
    return out


def backup_path(p, name): return p + '.pre_' + name


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('data', help='the extracted disc DATA folder')
    ap.add_argument('mod', nargs='?', help="the mod's folder that holds data/bf (not needed with --revert)")
    ap.add_argument('--name', required=True, help='short name of the mod (used for the backup files)')
    ap.add_argument('--revert', action='store_true', help='restore the files this mod changed')
    ap.add_argument('--dry-run', action='store_true', help='only print the differences')
    ap.add_argument('--skip', action='append', default=[], help='a mod file to leave out (path under data/bf)')
    ap.add_argument('--no-delete', action='append', default=[], metavar='NAME',
                    help='keep this entry of a mgrsetup/setup file even if the mod removed it')
    ap.add_argument('--leave', action='append', default=[], metavar='PATH',
                    help='a field or record of a mgrsetup/setup file the mod changes that stays as on the disc, '
                         'as the differences list prints it, e.g. /cato_hammock/vehicleSlots/slotsPrequel/team0/vehicleSlot03/vehicle')
    ap.add_argument('--keep', action='append', default=[], help='a template record to keep as the disc has it (e.g. rep_atte.render)')
    ap.add_argument('--set', action='append', default=[], metavar='RECORD.FIELD=VALUE',
                    help='override one field (string, float or int) of a template record after the mod, e.g. rep_atte.physics.footIK=false')
    a = ap.parse_args()
    assets = os.path.join(a.data, 'files', 'assets', 'bf')
    E = os.path.join(assets, 'embed_wi_v4', 'data', 'bf')
    if not os.path.isdir(E): sys.exit('not a DATA folder: ' + a.data)

    if a.revert:
        n = 0
        for root, _, files in os.walk(E):
            for f in files:
                if f.endswith('.pre_' + a.name):
                    b = os.path.join(root, f); t = b[:-len('.pre_' + a.name)]
                    shutil.copyfile(b, t); os.remove(b); n += 1; print('restored', os.path.relpath(t, E))
        print(n, 'files restored' if n else 'nothing to restore')
        return

    src = a.mod
    for cand in (src, os.path.join(src, 'files'), os.path.join(src, 'files', 'data', 'bf'), os.path.join(src, 'data', 'bf')):
        if os.path.isdir(os.path.join(cand, 'templates')) or os.path.isdir(os.path.join(cand, 'mgrsetup')) or os.path.isdir(os.path.join(cand, 'setup')):
            src = cand; break
    else: sys.exit('no data/bf folder (templates, mgrsetup, setup) in ' + a.mod)

    jobs = []  # (mod .res, target .war)
    for root, _, files in os.walk(src):
        for f in sorted(files):
            if not f.endswith('.res'): continue
            rel = os.path.relpath(os.path.join(root, f), src).replace(os.sep, '/')
            if rel in a.skip: print('skipped (--skip):', rel); continue
            if ' - Copy' in f: print('skipped (a copy):', rel); continue
            jobs.append(rel)
    tpl_jobs = [r for r in jobs if r.startswith('templates/')]
    war_jobs = []
    for r in jobs:
        if r.startswith('templates/'): continue
        w = os.path.join(E, r[:-4] + '.war')
        if not os.path.isfile(w): print('skipped (no %s on the disc):' % (r[:-4] + '.war'), r); continue
        war_jobs.append((r, w))

    tpath = os.path.join(E, 'templates.war')
    targets = [w for _, w in war_jobs] + ([tpath] if tpl_jobs else [])
    if not a.dry_run:
        for t in targets:
            if os.path.exists(backup_path(t, a.name)):
                sys.exit('%s: already applied (backup %s exists); run --revert first' % (a.name, os.path.basename(backup_path(t, a.name))))
    tw = War(open(tpath, 'rb').read())
    set_templates(tw)  # global names/strings/classes as the game has them now
    outputs = {}

    for r, w in war_jobs:
        g = GWar(open(w, 'rb').read(), w)
        items = parse_res(open(os.path.join(src, r), encoding='latin1').read(), top_items=True)
        m = Merger(g); m.delete = True; m.keep_prefix = ('soundPad',) + tuple(a.no_delete); m.leave = set(a.leave)
        m.run(items, apply=not a.dry_run)
        shown = [l for l in m.log if not l.split('/')[-1].startswith('soundPad')]
        print('%s: %d differences' % (r, len(shown)))
        for l in shown: print('   ', l)
        if a.dry_run: continue
        out = g.bytes()
        g2 = GWar(out, w); m2 = Merger(g2); m2.leave = set(a.leave); m2.run(items, apply=False)
        left = [l for l in m2.log if not l.startswith('GONE')]
        if left: sys.exit('%s: still different after the merge: %s' % (r, left[:5]))
        outputs[w] = out

    if tpl_jobs:
        srcs = pak_sources(assets)
        orig = [(n, t) for n, t, _ in srcs]
        mod = list(orig)
        for r in tpl_jobs:
            text = open(os.path.join(src, r), encoding='latin1').read()
            names = {t.name for t in parse_res(text)}
            best = max(range(len(srcs)), key=lambda i: len(names & srcs[i][2]) / (1 + len(names | srcs[i][2])))
            print('%s replaces %s (%d of its %d templates in common)' % (r, srcs[best][0], len(names & srcs[best][2]), len(srcs[best][2])))
            mod[best] = (r, text)
        rO, eO = compile_all(tw, orig)
        rM, eM = compile_all(tw, mod)
        new_errs = [e for e in eM if e not in eO]
        if new_errs: sys.exit('templates that do not compile: %s' % new_errs[:5])
        changed = [p for p in rM if rM[p] != rO.get(p)]
        for k in a.keep:
            if k not in changed: sys.exit('--keep %s: the mod does not change that record' % k)
            changed.remove(k); print('kept as on the disc (--keep):', k)
        for st in a.set:
            lhs, val = st.split('=', 1); rec, field = lhs.rsplit('.', 1)
            if rec not in rM: sys.exit('--set %s: no template record %s' % (st, rec))
            cls, fl = rM[rec]
            hit = [i for i, (k, t, v) in enumerate(fl) if k == field]
            t = fl[hit[-1]][1] if hit else None
            if t not in (0x10, 0x08, 0x04): sys.exit('--set %s: %s has no string, float or int field %s' % (st, rec, field))
            v = val if t == 0x10 else float(val) if t == 0x08 else int(val, 0)
            fl = list(fl); fl[hit[-1]] = (field, t, v); rM[rec] = (cls, fl)
            if rM[rec] != rO.get(rec) and rec not in changed: changed.append(rec)
            if rM[rec] == rO.get(rec) and rec in changed: changed.remove(rec)
            print('set (--set): %s.%s = %s' % (rec, field, val))
        gap = [p for p in changed if p in rO and p in tw.pidx() and tw.decode(p) != rO[p]]
        if gap: print('note: %d changed records are ones the original sources do not rebuild exactly: %s' % (len(gap), gap[:8]))
        tops = sorted(set(p.lstrip('.').split('.')[0] for p in changed))
        new = [p for p in changed if p not in tw.pidx()]
        print('templates.war: %d records (%d new) in %d templates: %s' % (len(changed), len(new), len(tops), ', '.join(tops)))
        if not a.dry_run:
            emit(tw, rM, changed)
            out = tw.to_bytes()
            w2 = War(out)
            bad = [p for p in changed if w2.decode(p) != rM[p]]
            if bad: sys.exit('templates.war: records read back differently: %s' % bad[:5])
            outputs[tpath] = out

    if a.dry_run: return
    for t, out in outputs.items():
        shutil.copyfile(t, backup_path(t, a.name))
        open(t, 'wb').write(out)
        print('wrote', os.path.relpath(t, E), len(out), 'bytes')


if __name__ == '__main__':
    main()
