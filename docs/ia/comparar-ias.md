# Comparar modelos de IA com os mesmos materiais

Hoje o PRISMA usa só o Gemini (veja `trocar-de-ia.md`). O comparador mede **os modelos do Gemini** entre si
(o principal e os reservas), com os critérios do Manual. Serve para escolher o modelo e, no futuro, para comparar
uma IA paga antes de contratar.

1. Ligue o Gemini na página **Administração** e clique em **Testar agora**.
2. Dois cliques em **`ferramentas-do-time/comparar-ias.bat`** (raiz do repositório). Ele roda o modelo principal e os 2 primeiros
   reservas em até 6 materiais de teste e abre o relatório.
3. No terminal, dá para escolher:
   ```
   cd backend
   python -m adaptador.comparar_ias --ias gemini:gemini-3.1-flash-lite,gemini:gemini-flash-latest --max 4
   python -m adaptador.comparar_ias --materiais ../materiais-teste/listas/fisica --max 4
   python -m adaptador.comparar_ias --sem-guardadas      # pede tudo de novo, sem usar respostas guardadas
   ```

O relatório (`backend/comparacoes/<data>/relatorio.html`) mostra, por modelo: se a Leitura Fácil saiu, tempo,
falhas, novas tentativas, trechos no plano B, frases longas, conceitos que sumiram, palavras por frase e quanto ficou
parecido com o original. As versões ficam em `backend/comparacoes/<data>/<modelo>/<material>/`.
**Abra e leia algumas antes de decidir.** Os números ajudam; a leitura de uma pessoa decide.

Cuidados:
- Cada modelo roda sem os reservas (senão um modelo "ganharia" com a ajuda do outro).
- O plano grátis tem limite por minuto: 3 modelos em 6 materiais levam de 5 a 15 minutos.
- As listas escaneadas (`[ESCANEADA]` no `LEIA-ME.txt` das listas) testam a leitura de imagem.
- Os gabaritos ficam de fora sozinhos.
