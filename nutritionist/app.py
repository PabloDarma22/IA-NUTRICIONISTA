"""Entrada do bot e validação offline reproduzível."""
import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke-test", action="store_true", help="Executa um fluxo offline, sem chaves ou chamadas externas")
    args = parser.parse_args()
    if args.smoke_test:
        from smoke import run
        run()
        return
    from test_env import main as validate_env
    validate_env()
    from chat.telegram import TelegramBot
    TelegramBot().run()


if __name__ == "__main__":
    main()
