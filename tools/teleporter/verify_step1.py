#!/usr/bin/env python3
"""Round-trip + static verification of the generated Step1 chart."""
import sys, re, os
sys.path.insert(0, os.path.dirname(__file__))
import chartsim, gen_step1

gen, ref = sys.argv[1], sys.argv[2]   # generated smali root, original smali root (spaceware/...)
txt = open(f'{gen}/spaceware/monkey/flow/l/Step1Chart.smali').read()
song = chartsim.run(txt, sig='.method public static a(Lspaceware/monkey/flow/l/k;)V')
got = chartsim.summarise(song)
errors = []
# 1. round trip against the spec
spec = gen_step1.CHART_SPEC
if len(got['sections']) != len(spec): errors.append('section count')
for i, (g, s) in enumerate(zip(got['sections'], spec)):
    if g['q'] != s['q'] or g['g'] != s['g']: errors.append(f'S{i} q/g')
    if g['c'] or g['d'] or g['e']: errors.append(f'S{i} c/d/e not zero')
    for di, (gp, sp) in enumerate(zip(g['patterns'], s['pats'])):
        want = {k: v for k, v in gen_step1.parse_pat(sp).items()}
        if gp['len'] != 16 or {int(k): v for k, v in gp['hits'].items()} != want:
            errors.append(f'S{i} pattern{di} mismatch')
    want_sched = {}
    for st, snd in s['sched']:
        want_sched[st] = [snd if isinstance(snd, str) else 'rand[' + ','.join(snd) + ']']
    if len(g['schedulers']) != 1 or {int(k): v for k, v in g['schedulers'][0].items()} != want_sched:
        errors.append(f'S{i} scheduler mismatch {g["schedulers"]}')
    # every loop sits on a 2-bar boundary inside the section
    for st, _ in s['sched']:
        if st % 32 or st >= s['q'] * 16: errors.append(f'S{i} bad loop step {st}')
    if s['sched'][-1][0] + 32 != s['q'] * 16: errors.append(f'S{i} loops do not fill section')
# 2. resources exist
raw = open(f'{ref}/spaceware/monkey/flow/as.smali').read()
used = set(re.findall(r'->(song_[a-z0-9_]+):I', txt))
for u in used:
    if f'.field public static final {u}:I' not in raw: errors.append('missing raw ' + u)
all24 = set(re.findall(r'(song_step1_[a-z0-9_]+):I', raw))
if used != all24: errors.append(f'unused/extra loops: {sorted(all24 ^ used)}')
# 3. register / literal sanity for non-range instructions (4-bit regs: v0..v15)
for ln in (txt + open(f'{gen}/spaceware/monkey/flow/song/Step1.smali').read()).splitlines():
    l = ln.strip()
    if not l or l[0] in '.#:': continue
    for r in re.findall(r'\bv(\d+)\b', l):
        if int(r) > 15: errors.append('reg>15: ' + l)
    m = re.match(r'const/4 v\d+, (-?0x[0-9a-f]+)', l)
    if m and not -8 <= int(m.group(1), 16) <= 7: errors.append('const/4 range: ' + l)
    m = re.match(r'const/16 v\d+, (-?0x[0-9a-f]+)', l)
    if m and not -32768 <= int(m.group(1), 16) <= 32767: errors.append('const/16 range: ' + l)
# 4. every member referenced exists in the original smali with the same descriptor
def member_exists(cls, name, desc, kind):
    path = f'{ref}/{cls[1:-1]}.smali'
    if not os.path.exists(path): return None
    t = open(path).read().replace('\r', '')
    if kind == 'f':
        if re.search(rf'^\.field [^\n]*\b{re.escape(name)}:{re.escape(desc)}', t, re.M): return True
        sup = re.search(r'^\.super (L[^;]+;)', t, re.M).group(1)
        return member_exists(sup, name, desc, kind)
    if re.search(rf'^\.method [^\n]*(?<![\w$]){re.escape(name)}{re.escape(desc)}$', t, re.M): return True
    sup = re.search(r'^\.super (L[^;]+;)', t, re.M)
    return member_exists(sup.group(1), name, desc, kind) if sup else False
both = txt + open(f'{gen}/spaceware/monkey/flow/song/Step1.smali').read()
for cls, name, desc in set(re.findall(r'(Lspaceware/[^;]+;)->([a-zA-Z_<>0-9]+)(\([^)]*\)\S+|:\S+)', both)):
    if cls in (gen_step1.CHART, gen_step1.SONG):
        continue
    kind = 'f' if desc.startswith(':') else 'm'
    r = member_exists(cls, name, desc[1:] if kind == 'f' else desc, kind)
    if r is not True: errors.append(f'unresolved {cls}->{name}{desc} ({r})')
# Step1->b/c/l resolve through l/k
for f, d in (('b', 'Ljava/lang/String;'), ('c', 'Ljava/lang/String;'), ('l', 'F')):
    if member_exists('Lspaceware/monkey/flow/l/k;', f, d, 'f') is not True: errors.append('l/k field ' + f)
print('sections:', len(got['sections']), '| loops used:', len(used), '| members checked OK' if not errors else '')
for i, s in enumerate(got['sections']):
    print(f"  S{i} q={s['q']} g={s['g']} hits={[sum(len(v) for v in p['hits'].values()) for p in s['patterns']]} sched={s['schedulers'][0]}")
print('ERRORS:' if errors else 'ALL CHECKS PASSED', *errors, sep='\n  ')
sys.exit(1 if errors else 0)
