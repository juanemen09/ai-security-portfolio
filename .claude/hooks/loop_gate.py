"""Stop hook for /ciclo: keeps Claude working while TASKS.md has open tasks or tests fail.

Opt-in: does nothing unless `--start` created the state file, so normal sessions in this
project can stop freely. A hard cap on blocks prevents an endless loop.

    python .claude/hooks/loop_gate.py --start [N]   # activate, cap N blocks (default 25)
    python .claude/hooks/loop_gate.py --stop        # cancel
    python .claude/hooks/loop_gate.py               # hook mode (reads hook JSON on stdin)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".claude" / "loop" / "state.json"
OPEN_TASK = re.compile(r"^- \[ \] (.+)$", re.M)


def open_tasks():
    tasks = ROOT / "TASKS.md"
    return OPEN_TASK.findall(tasks.read_text(encoding="utf-8")) if tasks.exists() else []


def tests_pass():
    r = subprocess.run([sys.executable, str(ROOT / "run_tests.py")], cwd=ROOT,
                       capture_output=True, text=True)
    return r.returncode == 0


def finish(message):
    STATE.unlink(missing_ok=True)
    print(json.dumps({"systemMessage": message}))
    return 0


def hook():
    sys.stdin.read()  # hook payload is not needed; state lives in STATE
    if not STATE.exists():
        return 0  # loop not active: let Claude stop
    state = json.loads(STATE.read_text(encoding="utf-8"))
    pending, green = open_tasks(), tests_pass()
    if not pending and green:
        return finish("Bucle terminado: cola vacía y pruebas en verde.")
    if state["blocks"] >= state["max_blocks"]:
        return finish(f"Bucle detenido: tope de {state['max_blocks']} iteraciones alcanzado.")
    state["blocks"] += 1
    STATE.write_text(json.dumps(state), encoding="utf-8")
    next_step = pending[0].split(":")[0] if pending else "arreglar las pruebas"
    reason = (f"Bucle /ciclo activo (iteración {state['blocks']}/{state['max_blocks']}). "
              f"Tareas abiertas: {len(pending)}. Pruebas: {'OK' if green else 'FALLAN'}. "
              f"Sigue con: {next_step}. Investiga, planea, ejecuta, verifica y marca la tarea. "
              "Si falla dos veces, márcala [!] con evidencia.")
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def main(argv):
    if argv[:1] == ["--start"]:
        cap = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else 25
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps({"blocks": 0, "max_blocks": cap}), encoding="utf-8")
        print(f"Bucle activo: tope {cap} iteraciones, {len(open_tasks())} tareas abiertas.")
        return 0
    if argv[:1] == ["--stop"]:
        STATE.unlink(missing_ok=True)
        print("Bucle cancelado.")
        return 0
    return hook()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
