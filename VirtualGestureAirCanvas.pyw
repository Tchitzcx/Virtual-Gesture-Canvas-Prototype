import os
import sys
import subprocess
import traceback
import shutil
import json

# ── CONFIGURATION ────────────────────────────────────────────────
DESIRED_PY = "3.10"
VENV_DIR = "venv"
REQUIREMENTS_FILE = os.path.join("requirements", "requirement.txt")
# ─────────────────────────────────────────────────────────────────

def debug(msg):
    print(f"[bootstrap] {msg}")

def setup_paths():
    """Ensure the project root is in Python path"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    os.chdir(project_root)  # Set working directory
    debug(f"Project root: {project_root}")

def find_python(version: str):
    try:
        out = subprocess.check_output(
            ["py", f"-{version}", "-c", "import sys, json; print(json.dumps(sys.executable))"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        path = json.loads(out)
        if os.path.exists(path):
            return path
    except Exception:
        pass

    exe = shutil.which(f"python{version.replace('.', '')}")
    if exe:
        return exe

    guess = fr"C:\Users\{os.getlogin()}\AppData\Local\Programs\Python\Python{version.replace('.', '')}\python.exe"
    return guess if os.path.exists(guess) else None

def winget_install_python(version: str):
    pkg_id = f"Python.Python.{version}"
    debug(f"✔ Installing Python {version} using winget (this may take a few minutes)...")
    try:
        subprocess.check_call(["winget", "install", "--exact", "--silent", "-e", pkg_id])
        return True
    except Exception:
        traceback.print_exc()
        return False

def ensure_python(version: str):
    python = find_python(version)
    if python:
        debug(f"✔ Found Python {version} at {python}")
        return python

    if sys.platform != "win32":
        sys.exit(f"✖ Python {version} not found. Please install it manually from python.org.")

    if not winget_install_python(version):
        sys.exit(f"✖ Could not install Python {version} via winget. Please install manually.")

    python = find_python(version)
    if not python:
        sys.exit("✖ Python installed, but not found. Check your PATH.")

    return python

def create_venv(python_exe: str, venv_dir: str):
    if os.path.exists(os.path.join(venv_dir, "Scripts", "python.exe")):
        debug("✔ Virtual environment already exists.")
        return
    debug("✔ Creating virtual environment...")
    subprocess.check_call([python_exe, "-m", "venv", venv_dir])

def install_requirements(python_exe: str):
    debug(f"✔ Installing pip packages from {REQUIREMENTS_FILE} ...")
    if not os.path.exists(REQUIREMENTS_FILE):
        alt_location = os.path.join(os.getcwd(), "requirement.txt")
        if os.path.exists(alt_location):
            debug(f"✔ Found fallback requirement.txt at {alt_location}")
            os.makedirs(os.path.dirname(REQUIREMENTS_FILE), exist_ok=True)
            shutil.copy(alt_location, REQUIREMENTS_FILE)
        else:
            sys.exit(f"✖ {REQUIREMENTS_FILE} not found.")

    try:
        subprocess.check_call([python_exe, "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"])
        subprocess.check_call([python_exe, "-m", "pip", "install", "-r", REQUIREMENTS_FILE])
    except Exception:
        with open("install_error.log", "w") as f:
            f.write(traceback.format_exc())
        sys.exit("✖ Package installation failed – see install_error.log")

def run_main(python_exe):
    project_root = os.path.dirname(__file__)
    env = os.environ.copy()
    env["PYTHONPATH"] = project_root + os.pathsep + env.get("PYTHONPATH", "")

    debug("✔ Launching main.py from project root so assets load correctly...")
    subprocess.run(
        [python_exe, os.path.join(project_root, "pages", "main.py")],
        env=env,
        cwd=project_root
    )

if __name__ == "__main__":
    print("====== Virtual Gesture Air Canvas Setup ======")
    setup_paths()
    python_bin = ensure_python(DESIRED_PY)
    create_venv(python_bin, VENV_DIR)

    python_in_venv = os.path.join(
        VENV_DIR,
        "Scripts" if sys.platform == "win32" else "bin",
        "python.exe" if sys.platform == "win32" else "python"
    )

    if not os.path.exists(python_in_venv):
        sys.exit(f"✖ Python executable not found in venv at: {python_in_venv}")

    install_requirements(python_in_venv)
    run_main(python_in_venv)
 