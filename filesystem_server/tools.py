
from pathlib import Path

# Always use the main project directory as the root
PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ==========================================
# SAFE PATH VALIDATION
# ==========================================

def is_safe_path(path):

    try:

        resolved_path = (PROJECT_ROOT / path).resolve()

        if not resolved_path.is_relative_to(PROJECT_ROOT):
            return None

        return resolved_path

    except (OSError, RuntimeError, ValueError):

        return None


# ==========================================
# LIST FILES
# ==========================================

def list_files(path="."):

    target_path = is_safe_path(path)

    if target_path is None:

        return {
            "error": "Access denied: path is outside the project directory."
        }

    if not target_path.exists():

        return {"error": "Path does not exist."}

    if not target_path.is_dir():

        return {"error": "The specified path is not a directory."}

    try:

        files = []

        for item in target_path.iterdir():

            safe_item = is_safe_path(
                str(item.relative_to(PROJECT_ROOT))
            )

            if safe_item is not None:

                files.append(item.name)

        return {"files": sorted(files)}

    except PermissionError:

        return {"error": "Permission denied."}

    except OSError as error:

        return {"error": str(error)}


# ==========================================
# READ FILE
# ==========================================

def read_file(filename):

    target_path = is_safe_path(filename)

    if target_path is None:

        return {
            "error": "Access denied: file is outside the project directory."
        }

    if not target_path.exists():

        return {"error": "File does not exist."}

    if not target_path.is_file():

        return {"error": "The specified path is not a file."}

    try:

        max_size = 1_000_000

        if target_path.stat().st_size > max_size:

            return {
                "error": "File is too large. Maximum allowed size is 1 MB."
            }

        with open(target_path, "r", encoding="utf-8") as file:

            return {"content": file.read()}

    except UnicodeDecodeError:

        return {"error": "File is not a valid UTF-8 text file."}

    except PermissionError:

        return {"error": "Permission denied."}

    except OSError as error:

        return {"error": str(error)}
