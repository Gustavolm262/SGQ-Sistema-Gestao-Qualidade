# O que fazer se não abre

Siga pela ordem; pare quando voltar a funcionar.

1. **Só um computador não abre?** Experimente outro. Se os outros abrem, o problema é a rede/navegador desse computador: confira o endereço (`http://NOME:PORTA`), Ctrl+F5, e se está na mesma rede.
2. **Ninguém abre.** No computador do servidor, abra `http://localhost:8080`.
   - Abre → é o firewall ou o nome do servidor. Rode `instalar.bat` outra vez (reabre a porta).
   - Não abre → o servidor está parado. Passo 3.
3. **Reinicie o servidor:** `reiniciar-oculto.bat` (ou reinicie o computador; o serviço «SGI servidor» arranca sozinho).
4. **Ainda não abre:** veja o registo. Abra `dados\servidor.log` (últimas linhas) e `dados\servico.log`. Procure linhas `ERROR` ou `CRITICAL`.
   - «Não foi possível ligar ao PostgreSQL» → o serviço do PostgreSQL está parado, ou a senha/host do `config.ini` mudou. Inicie o serviço **postgresql** em *Serviços* do Windows.
   - «Address already in use» / porta ocupada → outro programa usa a porta; mude `porta` no `config.ini`.
   - Erro de Python/`ModuleNotFoundError` → `python -m pip install -r requirements.txt`.
5. **Depois de uma atualização:** o programa reverte sozinho se não arrancar, ou se não passar no teste da instalação (3 tentativas). As linhas «Verificação da instalação falhou» no registo dizem o que faltava. Quando voltar, **Configurações › Manutenção › Diagnóstico** mostra o motivo.
6. **Se o programa abre mas dá erro:** entre como administrador em **Configurações › Manutenção › Diagnóstico**, escolha «Erros do programa» em *Mostrar* e use **Descarregar registo completo** para enviar ao suporte.
7. **Último recurso:** restaure uma cópia (ver [restaurar-copia.md](restaurar-copia.md)).

## Códigos no registo do servidor

Cada linha importante do registo (Diagnóstico e `dados\servidor.log`) traz um código entre parênteses retos. O que significa e o que fazer:

| Código | O que é | O que fazer |
|---|---|---|
| `SGQ-PORTA` | A porta (8080) já está em uso, ou outro SGQ já responde nela | Feche os `python.exe` a mais ou use um só iniciador do servidor; se for outro programa, mude `porta` no `config.ini` |
| `SGQ-BD` | Problema com a base de dados (PostgreSQL parado, senha ou host mudaram) | Inicie o serviço **postgresql**; confira a secção `[banco]` do `config.ini` |
| `SGQ-EMAIL` | Falha ao enviar e-mails | Confira o servidor, a porta e a senha em Configurações › Alertas (e-mail; em Configurações, no ecrã inicial); o programa tenta de novo sozinho (até 5 vezes) |
| `SGQ-COPIA` | Falha numa cópia de segurança | Veja o espaço livre em disco e se o `pg_dump` existe; faça uma cópia manual em Manutenção › Backup |
| `SGQ-ATUAL` | Algo na atualização (ou reversão automática) | Veja Manutenção/Atualização; se reverteu, o motivo está na linha |
| `SGQ-REDE` | O navegador fechou a ligação a meio ou houve tempo esgotado | Normalmente é inofensivo (página recarregada); se repetir muito, confira a rede |
| `SGQ-REINICIO` | Arranque ou reinício do servidor | Informativo |
| `SGQ-PROG` | Erro do próprio programa | Descarregue o registo completo e envie ao suporte |
