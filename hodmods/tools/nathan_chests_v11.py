"""Nathan v11, second step (after drops_slot_b.py): his Hard boss chest cards at 3% a chest (30; they were 10).

    python -I nathan_chests_v11.py      apply to hodmods/nathan/ and pack it (the version stays 11)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hodmod_dropin as dropin  # noqa: E402
from glyphs_v10 import read_work  # noqa: E402

WEIGHT = 30
# (hodtools 0.7.0 on the stock stage files)
HASHES = {
    "chest-stage00-01": "e85d01f9bc13da49ce2186b5aa85c9c81494957de469a4c5817afed1ab43d2cb",
    "chest-stage00-02": "4ef2ce3687d8c062202d025f50e0e2fa5c946466c5ba266cad6ee2c762ed66d0",
    "chest-stage00-05": "77c805d8c31dd7b5ff0480f320b517fc7186a57390e7589fbd130b5382099720",
    "chest-stage00-07": "e80027f3987f47be8301f1d2e3e6558677dd5b22973103d77cc358e9c9cd060a",
    "chest-stage00-08": "e8c396e211431eccf8f040c4c5262981f1fb7ebf831284a4c602f59ec1a553c5",
    "chest-stage00-04": "17cd05fea5c9a017a6f8e3080a064cdcfd3d42d81f24b8fba2415816d38fd316",
    "chest-stage00-03": "cd170b3a6f2ffdfcd01fa3043fecbd9415c46c365a8eca9b053e729e4a20e7d4",
    "chest-stage00-09": "67bc08835b8d52819f8d12650b56108116b570ed83bfddc86744f8a57e43f47c",
    "chest-stage00-10": "15dbbfdf490fc3e7689b8e214c6cd6e8bb58e4b41f5fabaf362c8d73c08c849b",
    "chest-stage00-11": "c91c9a4e8f5c63f2bcdd639056d4c5745b6f986c5865b09f8e13668cd3935b68",
}

if __name__ == "__main__":
    d = os.path.join(dropin.WORK, "nathan")
    m, files = read_work(d)
    assert m["version"] == 11
    chests = [o for o in m["overlays"] if o["build"]["kind"] == "chest-items"]
    assert len(chests) == 10
    for o in chests:
        for a in o["build"]["params"]["add"]:
            assert a[2] in (10, WEIGHT)
            a[2] = WEIGHT
        o["sha256"] = HASHES.get(o["id"], "0" * 64)
    dropin.write_work(d, m, files)
    sys.exit(dropin.main(["pack", "nathan"]))
