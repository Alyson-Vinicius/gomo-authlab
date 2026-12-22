
def demonstrate_attempt_limit():
    max_attempts = 5

    print("=" * 55)
    print("AUTHLAB - OWASP A07:2025")
    print("CWE-307 - Limite de tentativas de autenticacao")
    print("=" * 55)

    print("\n[ CENARIO 01 - SEM PROTECAO ]\n")

    for attempt in range(1, 7):
        print(
            f"Tentativa {attempt}: "
            "Credenciais invalidas - HTTP 401"
        )

    print("\n[ CENARIO 02 - COM PROTECAO ]\n")

    for attempt in range(1, 7):
        if attempt > max_attempts:
            print(
                f"Tentativa {attempt}: "
                "Conta bloqueada - HTTP 429"
            )
        else:
            print(
                f"Tentativa {attempt}: "
                "Credenciais invalidas - HTTP 401"
            )

            if attempt == max_attempts:
                print("[ALERTA] Bloqueio temporario acionado.")

    print("\n[ CONCLUSAO ]")
    print("Sem protecao: tentativas continuam permitidas.")
    print("Com protecao: novas tentativas sao bloqueadas.")


if __name__ == "__main__":
    demonstrate_attempt_limit()
