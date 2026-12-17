# Como atualizar o programa

0. (Suporte) Em **Configurações › Manutenção**, use **Aviso de atualização**: os outros utilizadores veem a contagem, gravam o trabalho e, no fim do tempo, só o suporte fica ligado.
1. **Configurações › Manutenção › Manutenção/Atualização › Atualizar o programa › Escolher pacote (.zip)**.
2. O programa verifica o pacote e mostra o que muda. Deixe marcado **cópia da base de dados** e **reiniciar automaticamente**.
3. **Aplicar atualização**. O servidor reinicia sozinho e a página recarrega.
4. Depois de reiniciar, o servidor **testa-se a si próprio** (página, ficheiros do site, modelos, rotas, base de dados e versões) e só então confirma a atualização. Pode repetir esse teste quando quiser em **Configurações › Manutenção › Geral › Verificar agora**.
5. Se o servidor novo **não arrancar** ou **não passar nesse teste**, ao fim de 3 tentativas os ficheiros antigos são repostos sozinhos e os administradores recebem um aviso. O motivo fica em **Configurações › Manutenção › Diagnóstico**.
6. Depois de atualizar, o administrador vê uma janela «O que mudou». O histórico fica em **Configurações › Manutenção › Diagnóstico › O que mudou**.

Para desfazer à mão uma atualização que já está confirmada: na lista de atualizações, **Reverter** (só a mais recente) e reinicie.

No fim, depois de confirmar que está tudo bem, carregue em **Encerrar manutenção** para devolver o acesso a todos.
