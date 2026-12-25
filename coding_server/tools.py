
import subprocess
import tempfile
import os
import sys


def execute_python_code(code):
    """
    Execute Python code in a temporary directory
    with a time limit.
    """

    try:
        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "program.py")

            with open(file_path, "w", encoding="utf-8") as file:
                file.write(code)

            result = subprocess.run(
                [sys.executable, "-I", file_path],
                capture_output=True,
                text=True,
                timeout=5,
                cwd=temp_dir
            )

            return {
                "status": "success" if result.returncode == 0 else "error",
                "output": result.stdout,
                "error": result.stderr,
                "return_code": result.returncode
            }

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "output": "",
            "error": "Execution exceeded the 5-second time limit."
        }

    except Exception as e:
        return {
            "status": "error",
            "output": "",
            "error": str(e)
        }
