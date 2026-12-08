"""Valida a presença das credenciais locais sem exibir seus valores."""
import os
import config

REQUIRED_KEYS = (
    "OPENROUTER_API_KEY",
    "TELEGRAM_API_ID",
    "TELEGRAM_API_HASH",
    "TELEGRAM_TOKEN",
)


def main():
    missing = [key for key in REQUIRED_KEYS if not os.getenv(key)]
    if missing:
        raise SystemExit("Credenciais ausentes: " + ", ".join(missing))
    print("Todas as credenciais necessárias estão configuradas.")


if __name__ == "__main__":
    main()
