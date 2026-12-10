import ast,json,re
from pathlib import Path
root=Path(__file__).resolve().parent.parent
m=json.loads((root/'src/alignment.json').read_text()); server=json.loads((root/'odoo_addons/smartco_pos_core/mapping.json').read_text());assert m==server
src=(root/'src/main.tsx').read_text(); nav=re.search(r'const pages=\[(.*?)\];',src,re.S).group(1)
expected=set(re.findall(r"'([^']+)'",nav))
expected.update(re.findall(r"^'([^']+)':\{title:", (root/'src/management/index.tsx').read_text(),re.M)); expected.update(re.findall(r"'([^']+)'",re.search(r'omniPages=\[(.*?)\]',(root/'src/omnichannel/index.tsx').read_text()).group(1)))
keys=[r['screen'] for r in m];assert len(keys)==len(set(keys));assert set(keys)==expected,(expected-set(keys),set(keys)-expected)
tree=ast.parse((root/'odoo_addons/smartco_pos_core/controllers/core.py').read_text()); fields=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FIELDS' for t in n.targets));assert all(x in fields for r in m for x in r['models'])
print(f'{len(keys)} navigation entries; {len(set(x for r in m for x in r["models"]))} model candidates; static mapping only')
customer=json.loads((root/'docs/customer-mapping.json').read_text())
assert len(customer)==7 and len({r['screen'] for r in customer})==7
assert all(r['models'] and all(isinstance(m,str) and re.fullmatch(r'[a-z_]+(?:\.[a-z_]+)+',m) for m in r['models']) for r in customer)
print('7 public customer mappings; separate from authenticated navigation; fields require registry audit')
