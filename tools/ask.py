"""Used by OLLAMA-CHAT.cmd: takes the task from the TASK variable, so quotes and symbols are safe."""
import os, sys, subprocess
here = os.path.dirname(os.path.abspath(__file__))
sys.exit(subprocess.call([sys.executable, os.path.join(here, 'skills.py'), 'ollama', '--', os.environ.get('TASK', '')]))
