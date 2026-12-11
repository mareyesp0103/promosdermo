"""Convierte el Excel mensual de promociones en data.json para la app de impulso.
Uso: python3 -I build_data.py <excel> <año> <mes> <salida.json>
"""
import sys, json, re, unicodedata, datetime, calendar
import openpyxl

src, YEAR, MONTH, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
MESES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
NDAYS = calendar.monthrange(YEAR, MONTH)[1]

def na(v):
    return v is None or (isinstance(v, str) and v.strip() in ('', '#N/A', '#VALUE!', '#REF!'))

def num(v):
    if na(v): return None
    try: return float(v)
    except (TypeError, ValueError): return None

def txt(v):
    return None if na(v) else re.sub(r'\s+', ' ', str(v)).strip()

def fold(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.upper()) if unicodedata.category(c) != 'Mn')

# ---------- leer hoja principal ----------
wb = openpyxl.load_workbook(src, data_only=True, read_only=True)
ws = next(w for w in wb.worksheets if w.sheet_state == 'visible')
hdr, rows, empty = None, [], 0
for r in ws.iter_rows(max_col=40, values_only=True):
    if hdr is None:
        if r and any(isinstance(v, str) and fold(v).strip() in ('CODIGO',) for v in r):
            hdr = [fold(str(h)).strip() if h else '' for h in r]
        continue
    if any(not na(v) for v in r):
        rows.append(dict(zip(hdr, r))); empty = 0
    else:
        empty += 1
        if empty > 300: break

def col(r, *names):
    for n in names:
        for k in r:
            if k.startswith(n): return r[k]
    return None

# ---------- normalizaciones ----------
def campaign(c):
    f = fold(c or '')
    if 'SKIN' in f: return 'Skin Care Days'
    if 'SEMANA' in f: return 'Semana de descuento'
    if 'LIQUIDACION' in f: return 'Liquidación mensual'
    if f in ('MENSUAL', 'PROMOCION MENSUAL'): return 'Mensual'
    if 'CARTELERA' in f: return 'Cartelera ' + ('principal' if 'PRINCIPAL' in f else 'secundaria')
    if 'DIAS ESPECIALES' in f: return 'Días especiales'
    if 'SMART' in f: return 'SmartClub'
    return (c or 'Sin campaña').strip().capitalize()

def vigencia(v):
    f = fold(v or '')
    if 'VIERNES' in f or 'SABADO' in f:
        days = [d for d in range(1, NDAYS + 1) if datetime.date(YEAR, MONTH, d).weekday() in (4, 5)]
        return {'k': 'vs', 'label': 'Viernes y sábados', 'days': days}
    nums = [int(n) for n in re.findall(r'\d+', f)]
    if len(nums) >= 2:
        a, b = nums[0], nums[1]
    elif len(nums) == 1:
        a = b = nums[0]
    else:
        a, b = 1, NDAYS
    b = min(b, NDAYS)
    label = 'Todo el mes' if (a, b) == (1, NDAYS) else f'{a} al {b} de {MESES[MONTH-1]}'
    return {'k': f'{a}-{b}', 'label': label, 'days': list(range(a, b + 1))}

def cadenas(c):
    f = fold(c or 'TODAS')
    if f == 'TODAS': return ['MED', 'ECO'], 'Todas las cadenas'
    if 'ECO' in f and 'MED' in f: return ['MED', 'ECO'], 'Medicity y Económicas'
    if 'ECO' in f: return ['ECO'], 'Solo Económicas'
    return ['MED'], 'Solo Medicity'

ACR = {'BDF', 'S.A.', 'NAOS', 'SA', 'ISDIN', 'UV', 'SPF'}
def nice(s):
    if not s: return s
    out = re.sub(r"[^\s/]+", lambda m: m.group(0) if m.group(0) in ACR else m.group(0).capitalize(), s)
    return out.replace('Dermocosmetica', 'Dermocosmética')

def mechanic(m, lab, fe, pvp):
    """Devuelve (tipo, valor, %descuento total)."""
    tot = (lab or 0) + (fe or 0)
    tot = round(tot, 3) if tot else None
    if isinstance(m, str) and num(m.strip().replace(',', '.')) is not None:
        m = num(m.strip().replace(',', '.'))
    if isinstance(m, str):
        s = m.strip()
        p = re.search(r'\$\s*([\d.,]+)', s)
        pc = re.search(r'(\d+(?:[.,]\d+)?)\s*%', s)
        if p:
            return 'precio', float(p.group(1).replace(',', '.')), (float(pc.group(1)) / 100 if pc else tot)
        if pc and len(s) <= 5:
            return 'pct', float(pc.group(1)) / 100, None
        return 'texto', re.sub(r'\s+', ' ', s), None
    v = num(m)
    if v is None: return 'texto', 'Ver mecánica', None
    if v < 1: return 'pct', v, None
    # >1: porcentaje escrito como entero (p.ej. 35) o precio especial
    if pvp and v > pvp * 1.15: return 'pct', v / 100, None
    return 'precio', v, tot

# ---------- construir ----------
products, promos = {}, []
for r in rows:
    code = txt(col(r, 'CODIGO'))
    if not code: continue
    desc = txt(col(r, 'DESCRIPCION')) or code
    lab, brand = txt(col(r, 'LABORATORIO')), txt(col(r, 'MARCA'))
    inferred = False
    if not lab and 'EUCERIN' in fold(desc) or (not lab and 'HYALURON' in fold(desc)):
        lab, brand, inferred = 'BDF DERMOCOSMETICA', brand or 'EUCERIN', True
    lab = lab or 'SIN LABORATORIO'; brand = brand or 'SIN MARCA'
    pvp = num(col(r, 'PVP'))
    if code not in products:
        products[code] = {
            'c': code, 'n': desc, 'lab': nice(lab), 'b': nice(brand),
            'cat': (txt(col(r, 'CATEGORIA')) or 'Sin categoría').capitalize(),
            'sub': (txt(col(r, 'SUBCATEGORIA')) or '').capitalize() or None,
            'v': num(col(r, 'VENTA 3M', 'VENTA 4M')) or 0,
            've': num(col(r, 'VENTA ECO')) or 0,
            'vm': num(col(r, 'VENTA MEDI')) or 0,
            'top': fold(txt(col(r, 'TOP')) or '') == 'SI',
            'inf': inferred,
        }
    t, val, tot = mechanic(col(r, 'MECANICA'), num(col(r, 'ASUME LAB')), num(col(r, 'ASUME FE')), pvp)
    ch, chl = cadenas(txt(col(r, 'CADENA')))
    vg = vigencia(txt(col(r, 'VIGENCIA')))
    p = {'c': code, 'camp': campaign(txt(col(r, 'CAMPANA'))), 't': t, 'val': val, 'tot': tot,
         'ch': ch, 'chl': chl, 'vk': vg['k'], 'vl': vg['label'], 'days': vg['days']}
    key = json.dumps([p['c'], p['camp'], p['t'], p['val'], p['vk'], p['ch']])
    if any(json.dumps([q['c'], q['camp'], q['t'], q['val'], q['vk'], q['ch']]) == key for q in promos):
        continue  # fila duplicada exacta
    promos.append(p)

data = {
    'year': YEAR, 'month': MONTH, 'mesLabel': f'{MESES[MONTH-1].capitalize()} {YEAR}', 'ndays': NDAYS,
    'firstDow': datetime.date(YEAR, MONTH, 1).weekday(),
    'generado': datetime.date.today().isoformat(), 'fuente': src.split('/')[-1],
    'products': list(products.values()), 'promos': promos,
}
with open(out, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
print(f'{len(rows)} filas -> {len(products)} productos, {len(promos)} promociones')
