import sys

from database import init_db


def main():
    """주소록 실행. 기본은 CLI, '--gui'/'-g' 옵션이면 tkinter GUI."""
    init_db()

    if any(arg in ("--gui", "-g") for arg in sys.argv[1:]):
        from app import run_gui
        run_gui()
    else:
        from menu import run_main_menu
        run_main_menu()


if __name__ == "__main__":
    main()
