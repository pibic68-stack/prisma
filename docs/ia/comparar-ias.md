# Comparar as IAs com os mesmos materiais

1. Escolha e teste pelo menos duas IAs na página Administração (cada uma precisa da sua chave no `backend/.env`).
2. Dois cliques em **`comparar-ias.bat`** (raiz do repositório). Ele roda todas as IAs com chave em até 6 materiais
   de teste (o texto do ciclo da água e as 5 fichas de teoria de `materiais-teste/listas/teoria`) e abre o relatório.
3. No terminal, dá para escolher:
   ```
   cd backend
   python -m adaptador.comparar_ias --ias groq,cerebras --materiais ../materiais-teste/listas/fisica --max 4
   python -m adaptador.comparar_ias --sem-guardadas      # pede tudo de novo, sem usar respostas guardadas
   ```

O relatório (`backend/comparacoes/<data>/relatorio.html`) mostra, por IA: se a Leitura Fácil saiu, tempo, falhas,
novas tentativas, trechos no plano B, frases longas, conceitos que sumiram, palavras por frase, quanto ficou parecido
com o original, imagens sem descrição e se a IA pode treinar com o conteúdo. As versões de cada IA ficam em
`backend/comparacoes/<data>/<ia>/<material>/`: abra e leia algumas antes de decidir. Os números ajudam; a leitura
de uma pessoa decide.

Cuidados:
- Os planos grátis têm limite por minuto: comparar 3 IAs em 6 materiais pode levar de 5 a 15 minutos.
- As listas escaneadas (`[ESCANEADA]` no `LEIA-ME.txt` das listas) testam a leitura de imagem: só IAs com imagem.
- Os gabaritos ficam de fora sozinhos.
