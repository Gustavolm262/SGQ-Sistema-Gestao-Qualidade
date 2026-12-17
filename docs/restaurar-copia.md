# Como restaurar uma cópia de segurança

As cópias ficam em `dados/copias` (e na pasta externa, se estiver configurada). Cada cópia guarda também o `config.ini` desse momento.

## Restaurar os dados (o caso normal)
1. Peça às pessoas que não gravem nada durante o restauro.
2. **Configurações › Manutenção › Backup**, lista «Cópias existentes».
3. Na cópia desejada, **Restaurar…**.
4. Escreva **RESTAURAR** e confirme. O sistema faz antes uma cópia do estado atual (`…-antes-restauro`), por isso dá para voltar atrás.
5. A página recarrega. Quem estava ligado tem de iniciar sessão outra vez.

## Restaurar uma máquina inteira (servidor novo ou avariado)
1. Instale o programa no computador novo com `instalar.bat` (ver [mudar-de-servidor.md](mudar-de-servidor.md)).
2. Copie a cópia (`.dump`) **e** o ficheiro `….config.ini` que está ao lado dela para `dados/copias`.
3. Entre no programa, **Configurações › Manutenção › Backup › Restaurar…** e marque **«Restaurar também o config.ini»**.
4. Reinicie o servidor (Configurações › Manutenção › Manutenção/Atualização › Servidor › Reiniciar).

## Se o programa nem abre
Restaure no próprio PostgreSQL: `pg_restore --clean --if-exists --no-owner --dbname "postgresql://UTILIZADOR:SENHA@localhost:5432/sgi" ficheiro.dump`.

Atenção: o `config.ini` guardado tem a **palavra-passe da base de dados**. Guarde as cópias num sítio que só o suporte alcance.
