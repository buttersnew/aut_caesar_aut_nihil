"""Analysis process. One process per sandbox, because the module files are imported for real.

python -B -m mstest.worker <request.json> <result.json>
"""
import json
import sys
import traceback


def main():
    with open(sys.argv[1], encoding="utf-8") as f:
        request = json.load(f)
    result = {"ok": False}
    try:
        from . import tasks
        result.update(tasks.run(request))
        result["ok"] = True
    except Exception as e:
        from .loader import LoadError
        if isinstance(e, LoadError):
            result["load_error"] = {"text": str(e), "file": e.file, "line": e.line}
        else:
            result["crash"] = traceback.format_exc()
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(result, f)


if __name__ == "__main__":
    main()
