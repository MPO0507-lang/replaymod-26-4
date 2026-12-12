import os, sys, zipfile, json, re
HOME = os.path.expanduser('~')
PREFIXES = ('com/mojang/', 'net/minecraft/client/')
cands = []
for root in (HOME + '/.gradle/caches', os.getcwd()):
    for dp, dn, fn in os.walk(root):
        for f in fn:
            if f.endswith('.jar'):
                p = os.path.join(dp, f)
                try:
                    if os.path.getsize(p) > 20_000_000: cands.append(p)
                except OSError: pass

def info(p):
    try:
        z = zipfile.ZipFile(p)
        names = z.namelist()
        if 'net/minecraft/client/Minecraft.class' not in names: return None
        ver = None
        if 'version.json' in names:
            try:
                j = json.loads(z.read('version.json')); ver = j.get('id') or j.get('name')
            except Exception: pass
        if not ver:
            m = re.search(r'26\.[0-9]+(?:\.[0-9]+)?', p)
            ver = m.group(0) if m else '?'
        return ver, names
    except Exception:
        return None

found = {}
print('## jars candidatos')
for p in sorted(cands):
    r = info(p)
    if r:
        ver, names = r
        print(f'{ver}\t{os.path.getsize(p)//1048576}MB\t{p}')
        if ver not in found or ('sources' not in p and len(names) > len(found[ver][1])):
            found[ver] = (p, names)

def classes(names):
    out = {}
    for n in names:
        if n.endswith('.class') and '$' not in n and n.startswith(PREFIXES):
            fq = n[:-6].replace('/', '.')
            out.setdefault(fq.rsplit('.', 1)[1], []).append(fq)
    return out

old, new = found.get('26.3'), found.get('26.4')
if not (old and new):
    print('## ERRO: jars 26.3/26.4 nao encontrados. versoes achadas:', list(found)); sys.exit(0)
co, cn = classes(old[1]), classes(new[1])
print('\n## MOVIDAS (mesmo nome simples, pacote diferente): 26.3 -> 26.4')
for s in sorted(set(co) & set(cn)):
    a, b = sorted(co[s]), sorted(cn[s])
    if a != b and len(a) == 1 and len(b) == 1:
        print(f'{a[0]} -> {b[0]}')
print('\n## REMOVIDAS (nome simples existia no 26.3 e nao existe no 26.4)')
for s in sorted(set(co) - set(cn)):
    for fq in co[s]: print(fq)
print('\n## NOVAS no 26.4 (nome simples inexistente no 26.3)')
for s in sorted(set(cn) - set(co)):
    for fq in cn[s]: print(fq)
