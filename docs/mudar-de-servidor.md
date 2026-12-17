# Como mudar o programa para outro servidor

## No computador novo
1. Copie a pasta do programa (ou descompacte o pacote completo) para um sítio fixo, por exemplo `C:\SGQ`.
2. Instale o PostgreSQL (ou use o servidor de base de dados que já existe) e crie a base e o utilizador `sgi`.
3. Duplo clique em **`instalar.bat`**. Ele cria as pastas, encontra ou instala o Python, instala as dependências, regista o serviço «SGI servidor» (arranca com o Windows) e abre a porta no firewall.
4. Abra o `config.ini` que ele criou e confira a secção `[banco]` (host, nome, utilizador, senha). Reinicie o serviço (`reiniciar-oculto.bat` ou reinicie o computador).

## Levar os dados
1. No servidor antigo: **Configurações › Manutenção › Backup › Fazer cópia agora** e descarregue o `.dump` (e o `config.ini` dessa cópia, se quiser).
2. No novo: coloque o `.dump` em `dados/copias` e use **Restaurar…** (ver [restaurar-copia.md](restaurar-copia.md)).

## Depois
- Os utilizadores passam a abrir o endereço novo: `http://NOME-DO-PC:8080` (o nome e a porta aparecem em **Configurações › Manutenção › Manutenção/Atualização › Servidor**).
- Se o nome do computador mudou, atualize os favoritos e os atalhos dos tablets.
- Desligue o servidor antigo (`instalar.bat desinstalar`) para ninguém gravar lá por engano.
