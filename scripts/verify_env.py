"""Verify the Phase 1 environment is set up correctly."""

import shutil
import subprocess
import sys


def check(name: str, ok: bool, detail: str = "") -> None:
    status = "PASS" if ok else "FAIL"
    line = f"[{status}] {name}"
    if detail:
        line += f"  -  {detail}"
    print(line)
    if not ok:
        check.any_failed = True


check.any_failed = False


def main() -> int:
    print(f"Python version:    {sys.version.splitlines()[0]}")
    print(f"Python executable: {sys.executable}")
    print("-" * 70)

    check(
        "Python >= 3.11",
        sys.version_info >= (3, 11),
        f"got {sys.version_info.major}.{sys.version_info.minor}",
    )

    packages = [
        ("pandas", None),
        ("numpy", None),
        ("sklearn", "scikit-learn"),
        ("joblib", None),
        ("matplotlib", None),
        ("pytest", None),
        ("pytesseract", None),
        ("PIL", "Pillow"),
        ("django", None),
        ("rest_framework", "djangorestframework"),
    ]
    for module, display in packages:
        label = f"import {module}" + (f"  ({display})" if display else "")
        try:
            __import__(module)
            check(label, True)
        except ImportError as e:
            check(label, False, str(e))

    tesseract_path = shutil.which("tesseract")
    if tesseract_path:
        try:
            result = subprocess.run(
                [tesseract_path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            first_line = (result.stdout + result.stderr).splitlines()[0]
            check("Tesseract binary on PATH", True, f"{tesseract_path}  -  {first_line}")
        except Exception as e:
            check("Tesseract binary executes", False, f"{type(e).__name__}: {e}")
    else:
        check("Tesseract binary on PATH", False, "Not found")

    try:
        import pytesseract
        version = pytesseract.get_tesseract_version()
        check("pytesseract -> Tesseract handshake", True, f"version {version}")
    except Exception as e:
        check("pytesseract -> Tesseract handshake", False, f"{type(e).__name__}: {e}")

    print("-" * 70)
    if check.any_failed:
        print("RESULT: One or more checks failed.")
        return 1
    print("RESULT: Environment is ready. Proceed to Phase 2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())