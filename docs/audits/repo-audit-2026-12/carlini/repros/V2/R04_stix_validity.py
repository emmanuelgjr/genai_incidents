"""R04 repro (verifier V2): the published STIX bundle is not valid STIX 2.1 by the reference validator.

Independent route: the auditor validated a 1,457-object sample and counted empties with an own scan. This runs
the reference `stix2-validator` (stix2validator.validate_instance, version 2.1) on EVERY object of the bundle given
(the live Pages copy), aggregates error messages by property, and separately does a generic recursive scan for
empty lists and nulls at any depth (not a fixed list of property names).

Usage: <venv with stix2-validator>/python -I R04_stix_validity.py <bundle.json> [--sample N]
Fire input (no-defect): a bundle with no empty lists and no nulls -> invalid_objects=0 (shown on a scratch build
that omits empty lists/nulls; see V2-round1.md).
"""
import collections
import json
import re
import sys

from stix2validator import ValidationOptions, validate_instance


def scan(node, path, empties, nulls):
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            if v is None:
                nulls[p] += 1
            elif isinstance(v, list) and not v:
                empties[p] += 1
            scan(v, p, empties, nulls)
    elif isinstance(node, list):
        for v in node:
            scan(v, path + "[]", empties, nulls)


def main():
    path = sys.argv[1]
    sample = None
    if "--sample" in sys.argv:
        sample = int(sys.argv[sys.argv.index("--sample") + 1])
    with open(path, encoding="utf-8") as f:
        objs = json.load(f)["objects"]
    empties, nulls = collections.Counter(), collections.Counter()
    for o in objs:
        scan(o, o["type"], empties, nulls)
    print(f"CLAIM R04 empty_lists_by_path {dict(empties.most_common())}")
    print(f"CLAIM R04 nulls_by_path {dict(nulls.most_common())}")

    opts = ValidationOptions(version="2.1")
    todo = objs if sample is None else objs[:sample]
    bad = 0
    errs = collections.Counter()
    bad_types = collections.Counter()
    uri_examples = []
    for o in todo:
        r = validate_instance(o, opts)
        if not r.is_valid:
            bad += 1
            bad_types[o["type"]] += 1
            for e in r.errors:
                msg = str(e).split(": ", 1)[-1]                 # drop the "<object id>: " prefix
                msg = re.sub(r"\[\d+\]", "[n]", msg)            # external_references[7] -> [n]
                msg = re.sub(r"^(\S+): '.*' is not a '(\w+)'$", r"\1: <value> is not a '\2'", msg)
                errs[msg[:110]] += 1
                if "is not a 'uri'" in msg and len(uri_examples) < 5:
                    uri_examples.append(str(e)[:160])
    print(f"CLAIM R04 validated={len(todo)} invalid_objects={bad} by_type={dict(bad_types)}")
    for m, n in errs.most_common(25):
        print(f"CLAIM R04 error {n} :: {m}")
    for ex in uri_examples:
        print(f"CLAIM N01 uri_error_example {ascii(ex)}")


if __name__ == "__main__":
    main()
