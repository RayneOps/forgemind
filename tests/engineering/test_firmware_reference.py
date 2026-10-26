"""
Engineering reference tests — firmware compilation.
Tests use real GCC; assertions verify actual compiler behavior.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../apps/api"))

from app.workers.firmware_worker import compile_firmware


def test_valid_c_compiles():
    result = compile_firmware({
        "language": "c",
        "board": "generic",
        "description": "Simple test",
    })
    assert result["success"] is True, f"Expected success: {result.get('error')}"
    assert result["verification_state"] == "compilation_verified"
    assert result["return_code"] == 0
    assert result["error_count"] == 0


def test_valid_cpp_compiles():
    result = compile_firmware({
        "language": "cpp",
        "board": "generic",
        "description": "C++ test",
    })
    assert result["success"] is True
    assert result["error_count"] == 0


def test_invalid_c_fails():
    result = compile_firmware({
        "language": "c",
        "board": "generic",
        "description": "broken",
        "source_code": "int main() { SYNTAX ERROR !!!; }",
    })
    assert result["success"] is False
    assert result["error_count"] >= 1


def test_peripherals_included():
    result = compile_firmware({
        "language": "c",
        "board": "generic",
        "description": "Motor controller",
        "peripherals": ["gpio", "uart", "pwm"],
    })
    assert result["success"] is True
    src = result["source_code"]
    assert "gpio" in src.lower() or "GPIO" in src
    assert "uart" in src.lower() or "UART" in src


def test_custom_valid_code():
    code = """
#include <stdio.h>
int add(int a, int b) { return a + b; }
int main() {
    int result = add(3, 4);
    (void)result;
    return 0;
}
"""
    result = compile_firmware({
        "language": "c",
        "board": "generic",
        "description": "custom",
        "source_code": code,
    })
    assert result["success"] is True
    assert result["return_code"] == 0


def test_verification_state():
    result = compile_firmware({"language": "c", "board": "generic", "description": "t"})
    assert result["verification_state"] == "compilation_verified"
    assert result["tool"] in ("gcc", "g++")


def test_limitations_documented():
    result = compile_firmware({"language": "c", "board": "generic", "description": "t"})
    assert len(result["limitations"]) > 0
    # Must state hardware not verified
    assert any("hardware" in l.lower() or "physical" in l.lower() for l in result["limitations"])


if __name__ == "__main__":
    print("Running firmware reference tests...")
    tests = [
        test_valid_c_compiles, test_valid_cpp_compiles, test_invalid_c_fails,
        test_peripherals_included, test_custom_valid_code,
        test_verification_state, test_limitations_documented,
    ]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✓ {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
