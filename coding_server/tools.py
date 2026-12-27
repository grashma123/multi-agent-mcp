
import subprocess
import tempfile
import os
import sys


# Execution limits
EXECUTION_TIMEOUT = 5
MAX_CODE_SIZE = 50_000
MAX_OUTPUT_SIZE = 100_000


def execute_python_code(code):
    """
    Execute Python code in a temporary directory.

    Includes:
    - Input validation
    - Isolated Python interpreter mode
    - Execution timeout
    - Limited returned output
    - Minimal environment variables
    """

    if not isinstance(code, str):
        return {
            "status": "error",
            "output": "",
            "error": "Code must be provided as a string."
        }

    if not code.strip():
        return {
            "status": "error",
            "output": "",
            "error": "Code cannot be empty."
        }

    if len(code.encode("utf-8")) > MAX_CODE_SIZE:
        return {
            "status": "error",
            "output": "",
            "error": "Code exceeds the 50 KB size limit."
        }

    try:
        with tempfile.TemporaryDirectory() as temp_dir:

            file_path = os.path.join(temp_dir, "program.py")

            with open(file_path, "w", encoding="utf-8") as file:
                file.write(code)

            # Keep only environment variables needed to run Python
            safe_env = {
                "PATH": os.environ.get("PATH", ""),
                "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
                "WINDIR": os.environ.get("WINDIR", ""),
                "TEMP": temp_dir,
                "TMP": temp_dir
            }

            result = subprocess.run(
                [sys.executable, "-I", file_path],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=EXECUTION_TIMEOUT,
                cwd=temp_dir,
                env=safe_env,
                stdin=subprocess.DEVNULL,
                shell=False,
                check=False
            )

            output = result.stdout
            error = result.stderr

            # Limit the amount of output returned to the client
            if len(output) > MAX_OUTPUT_SIZE:
                output = output[:MAX_OUTPUT_SIZE]
                output += "\n[Output truncated: 100 KB limit reached.]"

            if len(error) > MAX_OUTPUT_SIZE:
                error = error[:MAX_OUTPUT_SIZE]
                error += "\n[Error output truncated: 100 KB limit reached.]"

            return {
                "status": "success" if result.returncode == 0 else "error",
                "output": output,
                "error": error,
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
