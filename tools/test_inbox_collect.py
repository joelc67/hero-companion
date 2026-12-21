"""Battery: inbox collect() rolls compacted parts under the size cap and loses
nothing (2026-12-21: a single 111 MB compacted file was refused by GitHub).
Run: python tools/test_inbox_collect.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inbox_render as ir  # noqa: E402


def run():
    with tempfile.TemporaryDirectory() as root:
        ir.INBOX = root
        src = os.path.join(root, "sources", "abc123")
        os.makedirs(src)
        # an existing compacted file from before the fix, plus 6 chunks
        with open(os.path.join(src, "compacted.jsonl"), "w", newline="\n") as f:
            f.write('{"n": "old"}\n')
        want = ['{"n": "old"}']
        for c in range(6):
            with open(os.path.join(src, f"c{c * 100:09d}.jsonl"), "w", newline="\n") as f:
                for i in range(20):
                    ln = '{"n": "%d-%d", "pad": "%s"}' % (c, i, "x" * 40)
                    f.write(ln + "\n")
                    if c < 5:
                        want.append(ln)
        ir.COMPACT_PART_BYTES = 1500  # tiny cap so the roll happens

        ir.collect()

        parts = ir._compacted_parts(src)
        names = [os.path.basename(p) for p in parts]
        assert names[0] == "compacted.jsonl" and len(names) > 2, names
        assert names[1] == "compacted-001.jsonl", names
        for p in parts:
            assert os.path.getsize(p) <= ir.COMPACT_PART_BYTES, (p, os.path.getsize(p))
        got = []
        for p in parts:
            got += ir._read_lines(p)
        assert got == want, "order or content changed"
        # newest chunk stays untouched
        assert [n for _o, n in ir._chunks(src)] == ["c000000500.jsonl"]

        # second collect with nothing to fold changes nothing
        before = {p: os.path.getsize(p) for p in parts}
        ir.collect()
        assert {p: os.path.getsize(p) for p in ir._compacted_parts(src)} == before
    print("test_inbox_collect: 7 checks OK")


if __name__ == "__main__":
    run()
