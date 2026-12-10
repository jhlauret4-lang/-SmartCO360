#!/usr/bin/env python3
"""Offline Qonto page export converter; no credentials or HTTP calls."""
import argparse, importlib.util, json, pathlib
p=pathlib.Path(__file__).resolve().parents[1]/'odoo_addons/smartco_pos_core/rm_accounting_contract.py'
s=importlib.util.spec_from_file_location('contract',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
a=argparse.ArgumentParser();a.add_argument('--account',required=True);a.add_argument('--start',required=True);a.add_argument('--stop',required=True);a.add_argument('pages',nargs='+');args=a.parse_args()
try:
    pages=[]
    for path in args.pages:
        f=pathlib.Path(path)
        if f.stat().st_size>10_000_000:raise ValueError('file size')
        pages.append(json.loads(f.read_text(),parse_float=m.Decimal))
    print(json.dumps(m.normalize_qonto_pages(pages,args.account,'EUR',m.day(args.start),m.day(args.stop)),ensure_ascii=False,indent=2))
except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError):a.exit(2,'Export Qonto refusé : vérifier pages, statut, compte, devise et période.\n')
