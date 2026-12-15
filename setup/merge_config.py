"""Deep-merge config files (.json / .toml). Later file wins.

Usage:
  merge_config.py merge OUT IN [IN ...]   merge IN files in order, write OUT
  merge_config.py diff A B                print IDENTICAL, or only the differing key paths

Objects merge recursively, arrays are unioned (order kept, duplicates removed)
except `args` (a command line), which the later file replaces; scalars: later wins. Missing or empty input files are skipped. The format comes
from the file extension. The diff never prints values.
"""
import json
import sys
import tomllib
from pathlib import Path


def load(path):
    p = Path(path)
    if not p.is_file() or not p.read_text().strip():
        return None
    if p.suffix == ".toml":
        return tomllib.loads(p.read_text())
    return json.loads(p.read_text())


def dump(data, path):
    p = Path(path)
    if p.suffix == ".toml":
        import tomli_w

        p.write_text(tomli_w.dumps(data))
    else:
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def merge(base, over):
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for key, value in over.items():
            # an `args` array is one command line: the later file replaces it, never unions
            if key in base and not (key == "args" and isinstance(value, list)):
                out[key] = merge(base[key], value)
            else:
                out[key] = value
        return out
    if isinstance(base, list) and isinstance(over, list):
        out = list(base)
        for item in over:
            if item not in out:
                out.append(item)
        return out
    return over


def merge_files(paths):
    result = {}
    for path in paths:
        data = load(path)
        if data is not None:
            result = merge(result, data)
    return result


def diff_paths(a, b, prefix=""):
    """Key paths that differ; arrays and scalars are compared as leaves."""
    if isinstance(a, dict) and isinstance(b, dict):
        paths = []
        for key in list(a) + [k for k in b if k not in a]:
            here = f"{prefix}.{key}" if prefix else str(key)
            if key not in a or key not in b:
                paths.append(here)
            else:
                paths.extend(diff_paths(a[key], b[key], here))
        return paths
    return [] if a == b else [prefix or "<root>"]


def main(argv):
    if len(argv) >= 4 and argv[1] == "merge":
        dump(merge_files(argv[3:]), argv[2])
        return 0
    if len(argv) == 4 and argv[1] == "diff":
        paths = diff_paths(load(argv[2]) or {}, load(argv[3]) or {})
        print("\n".join(paths) if paths else "IDENTICAL")
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
