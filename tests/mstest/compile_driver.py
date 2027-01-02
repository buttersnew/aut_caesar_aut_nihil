"""Runs compile.py inside a sandbox and dumps the compiler's own message lists as JSON.

Started as a separate process: python -B compile_driver.py <module_system> <result.json> [compiler args]
"""
import json
import os
import runpy
import sys

ms, result_path = sys.argv[1], sys.argv[2]
sys.dont_write_bytecode = True
sys.argv = ["compile.py"] + sys.argv[3:]
os.chdir(ms)
sys.path[0] = ms

crash = None
try:
    runpy.run_path(os.path.join(ms, "compile.py"), run_name="__main__")
except SystemExit as e:
    crash = "compiler exited early (%s)" % e.code
except BaseException:
    import traceback
    crash = traceback.format_exc()

result = {"crash": crash, "successful": False, "errors": [], "warnings": [], "notices": []}
compiler = sys.modules.get("compiler")
if compiler is not None and hasattr(compiler, "WRECK"):
    wreck = compiler.WRECK
    result["successful"] = bool(wreck.successful) and crash is None and wreck.time_export is not None
    result["errors"] = list(wreck.errors)
    result["warnings"] = list(wreck.warnings)
    result["notices"] = list(wreck.notices)
with open(result_path, "w", encoding="utf-8") as f:
    json.dump(result, f)
