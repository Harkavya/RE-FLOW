#!/usr/bin/env python3
"""Symbolic interpreter for FLOW song-chart smali (l/k subclasses, method a()V).

Executes the chart-building method with a tiny register machine and returns the
resulting chart as plain Python data, so original charts can be studied and a
generated chart can be round-trip validated against the exact same semantics.
"""
import re, sys, json

FLOW = 'Lspaceware/monkey/flow/'

class Obj:
    _n = 0
    def __init__(self, cls):
        Obj._n += 1
        self.id = Obj._n
        self.cls = cls
        self.f = {}
        if cls == FLOW + 'l/d;' or cls == FLOW + 'l/g;':
            self.f.update(a=1, b={})
            if cls == FLOW + 'l/g;':
                h = Obj('LH'); h.f.update(a=[], b=[], c=[], d=[], e=[])
                self.f.update(m=1.0, n=h)
        elif cls == FLOW + 'l/s;':
            self.f.update(a={}, b=[], c=0, d=0, e=0, g=0, h=False, i=False, j=0, n=0, o=-1, q=0)
        elif cls == FLOW + 'l/ac;':
            self.f.update(a={})
        elif cls == 'Ljava/util/HashMap;':
            self.f.update(map={})
    def __repr__(self):
        return f'<{self.cls.split("/")[-1]}#{self.id}>'

class Pad:
    def __init__(self, i): self.i = i
    def __repr__(self): return f'PAD{self.i}'

class Boxed(int):
    pass

def regs_of(spec):
    spec = spec.strip()
    m = re.fullmatch(r'\{\s*([vp])(\d+)\s*\.\.\s*([vp])(\d+)\s*\}', spec)
    if m:
        a, b = int(m.group(2)), int(m.group(4))
        return [f'{m.group(1)}{k}' for k in range(a, b + 1)]
    inner = spec.strip('{}').strip()
    return [r.strip() for r in inner.split(',')] if inner else []

def parse_lit(s):
    s = s.strip()
    neg = s.startswith('-')
    if neg: s = s[1:]
    s = s.rstrip('L').rstrip('t').rstrip('s')
    v = int(s, 16) if s.lower().startswith('0x') else int(s)
    return -v if neg else v

def extract_method(text, sig='.method public a()V'):
    lines = text.replace('\r', '').split('\n')
    out, on = [], False
    for ln in lines:
        if ln.startswith(sig):
            on = True
        if on:
            out.append(ln)
            if ln.startswith('.end method'):
                break
    return out

def run(text, this_cls=None, sig='.method public a()V'):
    meth = extract_method(text, sig)
    if not meth:
        raise SystemExit('no a()V')
    m = re.search(r'\.locals (\d+)', '\n'.join(meth))
    nloc = int(m.group(1))
    this = Obj('SONG')
    kit = Obj('KIT'); kit.f['a'] = [Pad(i) for i in range(8)]
    this.f['m'] = kit
    R = {}
    def rn(r):
        r = r.strip()
        if r[0] == 'p':
            return f'v{nloc + int(r[1:])}'
        return r
    R[rn('p0')] = this
    # labels + array data
    body = [l.strip() for l in meth[1:]]
    labels, arrays = {}, {}
    i = 0
    while i < len(body):
        l = body[i]
        if l.startswith(':'):
            labels[l] = i
            if i + 1 < len(body) and body[i + 1].startswith('.array-data'):
                vals = []
                j = i + 2
                while not body[j].startswith('.end array-data'):
                    vals.append(parse_lit(body[j].split('#')[0]))
                    j += 1
                arrays[l] = vals
        i += 1
    last = None
    pc = 0
    steps = 0
    while pc < len(body):
        steps += 1
        if steps > 200000: raise RuntimeError('runaway')
        l = body[pc]; pc += 1
        if not l or l.startswith(('.', ':', '#')):
            if l.startswith('.array-data'):
                while not body[pc].startswith('.end array-data'): pc += 1
                pc += 1
            continue
        l = l.split(' #')[0].strip()
        op, _, rest = l.partition(' ')
        if op in ('move-object/from16', 'move-object', 'move/from16', 'move', 'move-object/16', 'move/16'):
            a, b = [x.strip() for x in rest.split(',')]
            R[rn(a)] = R.get(rn(b))
        elif op.startswith('const-string'):
            a, s = rest.split(',', 1)
            R[rn(a)] = json.loads(s.strip())
        elif op == 'const/high16':
            a, v = rest.split(',')
            R[rn(a)] = ('f32bits', parse_lit(v) & 0xffffffff)
        elif op.startswith('const'):
            a, v = rest.split(',')
            R[rn(a)] = parse_lit(v)
        elif op == 'sget':
            a, ref = [x.strip() for x in rest.split(',', 1)]
            R[rn(a)] = 'raw:' + ref.split('->')[1].split(':')[0]
        elif op.startswith('iget'):
            a, b, ref = [x.strip() for x in rest.split(',', 2)]
            fld = ref.split('->')[1].split(':')[0]
            obj = R[rn(b)]
            R[rn(a)] = obj.f.get(fld, False if op == 'iget-boolean' else None)
        elif op.startswith('iput'):
            a, b, ref = [x.strip() for x in rest.split(',', 2)]
            fld = ref.split('->')[1].split(':')[0]
            R[rn(b)].f[fld] = R[rn(a)]
        elif op == 'new-instance':
            a, cls = [x.strip() for x in rest.split(',')]
            R[rn(a)] = Obj(cls)
        elif op == 'new-array':
            a, n, _t = [x.strip() for x in rest.split(',')]
            R[rn(a)] = [None] * R[rn(n)]
        elif op in ('aput-object', 'aput'):
            a, arr, idx = [x.strip() for x in rest.split(',')]
            R[rn(arr)][R[rn(idx)]] = R[rn(a)]
        elif op == 'fill-array-data':
            a, lab = [x.strip() for x in rest.split(',')]
            arr = R[rn(a)]
            for k, v in enumerate(arrays[lab]): arr[k] = v
        elif op == 'check-cast':
            pass
        elif op.startswith('move-result'):
            R[rn(rest.strip())] = last
        elif op.startswith('invoke'):
            spec, ref = rest.rsplit('},', 1)
            ref = ref.strip()
            args = [R.get(rn(r)) for r in regs_of(spec + '}')]
            cls, sig = ref.split('->')
            name = sig.split('(')[0]
            last = None
            if name == '<init>':
                o = args[0]
                if cls == FLOW + 'l/e;':
                    o.f['ctor'] = args[1:]
                elif cls == FLOW + 'l/i;':
                    o.f['ctor'] = args[1:]
                # l/d, l/s, l/ac, l/g defaults already set
            elif ref == 'Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;':
                last = Boxed(args[0])
            elif ref.startswith('Ljava/util/HashMap;->put'):
                tgt = args[0]
                (tgt if isinstance(tgt, dict) else tgt.f['map'])[int(args[1])] = args[2]
            elif ref.startswith('Ljava/util/ArrayList;->get'):
                last = args[0][args[1]]
            elif ref.startswith('Ljava/util/ArrayList;->size'):
                last = len(args[0])
            elif ref.startswith('Ljava/util/List;->add'):
                args[0].append(args[1]); last = 1
            elif cls == FLOW + 'l/ac;' and name == 'a':
                o, step = args[0], args[1]
                if sig == 'a(II)V':
                    ev = ('fix', args[2])
                elif sig == 'a(I[I)V':
                    ev = ('rand', list(args[2]))
                else:
                    ev = ('ad', args[2])
                o.f['a'].setdefault(step, []).append(ev)
            elif cls == FLOW + 'l/g;' and name == 'a':
                args[0].f['g6'] = args[1:]
            elif cls == FLOW + 'l/h;' and name == 'a':
                args[0].f['h_a'] = True
            else:
                raise RuntimeError('unhandled invoke ' + ref)
        elif op.startswith('if-'):
            parts = [x.strip() for x in rest.split(',')]
            lab = parts[-1]
            if op.endswith('z'):
                v = R[rn(parts[0])]; v = 0 if v in (None, False) else (1 if v is True else v)
                cond = {'if-eqz': v == 0, 'if-nez': v != 0, 'if-ltz': v < 0, 'if-gez': v >= 0, 'if-gtz': v > 0, 'if-lez': v <= 0}[op]
            else:
                x, y = R[rn(parts[0])], R[rn(parts[1])]
                cond = {'if-eq': x == y, 'if-ne': x != y, 'if-lt': x < y, 'if-ge': x >= y, 'if-gt': x > y, 'if-le': x <= y}[op]
            if cond: pc = labels[lab]
        elif op.startswith('goto'):
            pc = labels[rest.strip()]
        elif op == 'return-void':
            break
        else:
            raise RuntimeError('unhandled op ' + l)
    return this

def pat_dict(p):
    if p is None: return None
    hits = {}
    for k in sorted(p.f['b']):
        hits[k] = [x.i if isinstance(x, Pad) else repr(x) for x in p.f['b'][k]]
    d = {'len': p.f['a'], 'hits': hits}
    if p.cls != FLOW + 'l/d;': d['cls'] = p.cls.split('/')[-1]
    return d

def ev_str(e):
    kind, v = e
    if kind == 'fix': return v.replace('raw:', '')
    if kind == 'rand': return 'rand[' + ','.join(x.replace('raw:', '') for x in v) + ']'
    return 'ad(' + repr(v.f) + ')'

def summarise(song):
    out = {}
    for k in ('b', 'c', 'j'):
        if k in song.f: out[k] = song.f[k]
    g = song.f.get('g')
    out['fx'] = [x.replace('raw:', '') for x in g] if g else []
    secs = []
    for s in song.f.get('e') or []:
        d = {k: s.f[k] for k in ('q', 'g', 'c', 'd', 'e', 'i') if k in s.f}
        for k in ('c', 'd'):
            if isinstance(d[k], str): d[k] = d[k].replace('raw:', '')
        d['patterns'] = [pat_dict(p) for p in (s.f.get('f') or [])]
        scheds = []
        for sc in (s.f.get('p') or []):
            scheds.append({st: [ev_str(e) for e in evs] for st, evs in sorted(sc.f['a'].items())})
        d['schedulers'] = scheds
        secs.append(d)
    out['sections'] = secs
    return out

if __name__ == '__main__':
    for path in sys.argv[1:]:
        song = run(open(path, encoding='utf-8').read())
        print(json.dumps(summarise(song), indent=None, default=str))
