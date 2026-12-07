"""Entry point: uv run main.py"""


def main() -> None:
    from chess_game.gui.app import run

    run()


if __name__ == "__main__":
    main()
