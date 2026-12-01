"""Load references/rules.yaml, shared by find_candidates.py and test_rules.py."""
import re
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "references" / "rules.yaml"
TYPES = ("regex", "semantic")


def load():
    try:
        import yaml
    except ImportError:
        sys.exit("error: PyYAML is missing; install the venv packages "
                 "(writing-paper.code README, Setup)")
    with open(RULES, encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def compiled(rule):
    return re.compile(rule["pattern"])
