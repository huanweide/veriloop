"""VeriLoop 判别测试：锁住两道「文档承诺、代码缺失」的核心刹车。

baseline（旧代码）：必红 —— BrakeCore 无 discrimination_test，
oracle_gate 不验 evidence，run_loop 没接判别闸门。
candidate（修复后）：必绿。
"""
import os
import shutil
import tempfile

import veriloop.engine as eng
from veriloop.engine import BrakeCore


def _green(name="security"):
    return {"name": name, "passed": True, "score": 100, "evidence": "checked"}


def _red(name="security"):
    return {"name": name, "passed": False, "score": 0, "evidence": "eval found"}


def test_discrimination_test_exists_and_is_binary():
    brake = BrakeCore()
    assert hasattr(brake, "discrimination_test"), "[FAIL] BrakeCore 缺 discrimination_test"
    assert brake.discrimination_test(None, [_green()]) is True, "[FAIL] 初始全绿应放行"
    assert brake.discrimination_test([_red()], [_green()]) is True, "[FAIL] 旧红新绿应放行"
    assert brake.discrimination_test([_red()], [_red()]) is False, "[FAIL] 旧红仍红必须拦截"
    print("[ok] discrimination_test 二态正确")


def test_oracle_gate_requires_evidence():
    brake = BrakeCore()
    no_ev = [{"name": "security", "passed": True, "score": 100, "evidence": ""}]
    passed, red = brake.oracle_gate(no_ev)
    assert passed is False, "[FAIL] 无 evidence 的绿轴被放行（证据锚点缺失）"
    assert any(r.get("missing_evidence") for r in red), "[FAIL] 未标注 missing_evidence"
    print("[ok] oracle_gate 证据锚点生效")


def test_run_loop_wires_discrimination_gate():
    """干净项目本该 ALL GREEN；把判别闸门强制判 False 后必须不放行。"""
    orig = BrakeCore.discrimination_test
    BrakeCore.discrimination_test = lambda self, prev, now: False
    d = tempfile.mkdtemp(prefix="veriloop-brake-test-")
    try:
        open(os.path.join(d, "LICENSE"), "w").write("MIT")
        open(os.path.join(d, "README.md"), "w").write("# demo\n")
        os.makedirs(os.path.join(d, "src"), exist_ok=True)
        open(os.path.join(d, "src", "clean.py"), "w").write("def g():\n    return 1 + 1\n")
        os.makedirs(os.path.join(d, "tests"), exist_ok=True)
        open(os.path.join(d, "tests", "test_smoke.py"), "w").write(
            "def test_ok():\n    assert 1 + 1 == 2\n")
        os.makedirs(os.path.join(d, ".github", "workflows"), exist_ok=True)
        open(os.path.join(d, ".github", "workflows", "ci.yml"), "w").write(
            "name: ci\non: [push]\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n")
        open(os.path.join(d, "CONTRIBUTING.md"), "w").write("# Contributing\n")
        open(os.path.join(d, "CHANGELOG.md"), "w").write("# Changelog\n")
        rep = eng.run_loop(d, max_rounds=2)
        assert not rep["verdict"].startswith("ALL GREEN"), (
            "[FAIL] run_loop 未接判别闸门，强制 False 仍交付: " + rep["verdict"])
        print("[ok] run_loop 判别闸门已接线")
    finally:
        BrakeCore.discrimination_test = orig
        shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    test_discrimination_test_exists_and_is_binary()
    test_oracle_gate_requires_evidence()
    test_run_loop_wires_discrimination_gate()
    print("\nBRAKE TESTS PASSED")
