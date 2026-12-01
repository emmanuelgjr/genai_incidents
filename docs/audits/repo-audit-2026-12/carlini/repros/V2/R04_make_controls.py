"""R04 fire-proof helper (verifier V2): from a published bundle, write (a) a 1,501-object subset as published
(identity + 1,500 incident SDOs with empty labels or empty x_owasp_llm) and (b) the same subset with every empty
list and null removed. R04_stix_validity.py must report invalid objects on (a) and no empty-array/null errors on (b).

Usage: python -I R04_make_controls.py <bundle.json> <out_published.json> <out_stripped.json>
"""
import json,sys
src,outbad,outgood=sys.argv[1:4]
objs=json.load(open(src,encoding='utf-8'))['objects']
sel=[o for o in objs if o['type']=='identity']+[o for o in objs if o['type']=='x-genai-incident' and (not o['labels'] or not o['x_owasp_llm'])][:1500]
def strip(n):
    if isinstance(n,dict): return {k:strip(v) for k,v in n.items() if v is not None and v!=[]}
    if isinstance(n,list): return [strip(v) for v in n]
    return n
json.dump({'type':'bundle','id':'bundle--x','objects':sel},open(outbad,'w',encoding='utf-8'))
json.dump({'type':'bundle','id':'bundle--x','objects':[strip(o) for o in sel]},open(outgood,'w',encoding='utf-8'))
print(len(sel))
