"""Run with the project's virtual-environment Python."""
import sys

if __name__ == "__main__":
    try:
        from app.application import main
    except ModuleNotFoundError as exc:
        if exc.name and exc.name.startswith("PySide6"):
            print("Missing PySide6. Run: python -m pip install -r requirements.txt", file=sys.stderr)
            raise SystemExit(1) from exc
        raise
    raise SystemExit(main())
