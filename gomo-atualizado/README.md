# Gomo • AuthLab Web
Loja de sucos fictícia para o seminário OWASP A07:2025 do IFPE. A sacola e a finalização são simulações no navegador. Cadastro, sessão, recuperação e bloqueio usam o servidor FastAPI e SQLite. As imagens fazem parte do pacote. Não há dependências externas no navegador.

## Instalação no Ubuntu Server com Docker
No Git Bash do Windows, na pasta do ZIP, execute:

    scp Gomo-AuthLab.zip alyson@192.168.56.10:~/
    ssh alyson@192.168.56.10

Dentro da VM:

    cd ~
    python3 -m zipfile -e Gomo-AuthLab.zip .
    cd Gomo-AuthLab
    sudo sh iniciar.sh

Requer Docker, curl, Python 3 e internet para baixar a imagem e instalar pacotes na primeira montagem. O script recria somente o contêiner gomo-authlab que ele próprio identifica. O volume gomo-authlab-data mantém contas e registros. Não importe o antigo authlab.db. Não é preciso reiniciar o Docker ou parar o Juice Shop.

Em outra janela do Git Bash no Windows, deixe aberto:

    ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8090:127.0.0.1:8090 alyson@192.168.56.10

Visite http://127.0.0.1:8090 no Windows. O terminal do túnel fica sem saída depois da autenticação. Para fechar, pressione Ctrl+C. Se 8090 estiver ocupada no Windows, substitua apenas a primeira porta no túnel por 8091 e ajuste o endereço do navegador. Mantenha o Juice Shop no IP da VM e a Gomo no endereço local. Os cookies não são separados por porta. Para isolar melhor a demonstração, use um perfil de navegador dedicado.

## Roteiro de apresentação
1. Abra AuthLab e clique em **Comparar exemplos**. O backend aplica o mesmo validador do cadastro a três valores fictícios. A aceitação de um exemplo indica somente que passou nas regras locais.
2. Clique em **Verificar sessão** antes de entrar. O painel deve registrar 401. Crie uma conta fictícia e guarde o código fora do projetor. Ele fica oculto inicialmente. Use dados descartáveis.
3. Entre, clique em **Continuar comprando** e verifique a sessão novamente. O perfil deve retornar 200. Acesse a conta, saia e repita a verificação para ver 401. O teste automatizado confere também a revogação no banco.
4. Em **Recuperar conta**, use seu código privado e uma nova senha fictícia. Guarde o novo código. A recuperação troca o código e encerra as sessões da conta. Se perder o código, crie outra conta para a demonstração.
5. Explique o limite de cinco falhas por conta e o bloqueio de cinco minutos. O teste de bloqueio da suíte usa uma conta em estado bloqueado. O painel mostra apenas eventos gerados pela aba desde a abertura, sem histórico global. “Limpar histórico” limpa somente a apresentação local.

## Operação na VM
    sudo docker logs --tail 20 gomo-authlab
    sudo docker stop gomo-authlab
    sudo docker start gomo-authlab

A aplicação reinicia automaticamente com Docker, salvo se parada manualmente. Na próxima aula basta abrir novamente o túnel se o contêiner estiver ativo. Para verificar o serviço dentro da VM use curl http://127.0.0.1:8090/health/database.

## Alternativa sem Docker e testes
Dentro da pasta extraída, com Python 3.12 e suporte a venv, use um ambiente novo:

    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements-test.txt
    .venv/bin/python -m pytest -q
    .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8090 --no-proxy-headers

Esse modo usa data/ local e o mesmo túnel. Escolha só um modo por vez. A suíte usa banco temporário. O servidor grava eventos rotativos em data/security.log. A API antiga com token Bearer foi substituída por cookie HttpOnly e SameSite Strict. As rotas de escrita da interface usam a mesma origem.

## Limites
Ambiente didático de uso local, sem pagamentos, pedidos persistentes, MFA nem envio de e-mail. O código de recuperação é uma chave de reserva de uso único sem prazo, armazenada como hash. A sessão tem validade absoluta de 30 minutos, sem temporizador adicional por inatividade. A lista local de senhas comuns é ilustrativa. O bloqueio por conta não substitui proteção global contra abuso. O modo padrão usa HTTP em loopback com túnel SSH. Não exponha o serviço na internet nem use contas reais. Antes de uso público seriam necessários HTTPS, reforço dos controles de abuso e revisão de segurança.
