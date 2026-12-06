# Frente: Para fora

Humano: Ricardo. Dono de: ver `coordenacao/LEIA-ME.md`, seção 3.

## Papel
Raio-x, selo, API de parceiros, Cursinho Exemplo e sites de fachada. Antes de divulgar o raio-x, a nota precisa separar a página "maquiada" da boa (achado de 05/11).

## Mensagem de abertura (colar numa conversa nova)
```
Você é a frente "Para fora" da PRISMA. Leia CLAUDE.md, coordenacao/LEIA-ME.md,
coordenacao/estado.md e coordenacao/frentes/para-fora.md. Trabalhe só nos arquivos da sua frente.
Proponha em lista numerada antes de construir. No fim, atualize o Bastão desta ficha.
Proponha o ajuste da nota do raio-x usando os sites de fachada como teste.
```

## Bastão
Atualizado em 06/12 (Claude do Ricardo, revisão dos pesos A1 a A10).
- Resultado principal: concordo com A1 a A10 e com "mais de um h1 não reprova". Os 10 sites de fachada ficam na faixa justa.
- Decisão que preciso (Ricardo), propostas. Formato: N. o quê | por quê | esforço | risco | arquivos.
  - R1. "O que o raio-x não confere": dizer que o contraste é conferido em parte (só cor e fundo na mesma regra de CSS) | o texto contradiz A5 | P | nenhum | `raiox.py`
  - R2. Item de títulos: "títulos em ordem, sem pular nível" (sem "um h1") | a regra mudou e o texto não | P | nenhum | `raiox.py`
  - R3. Plural certo nos 14 textos do raio-x ("1 imagem", "2 imagens"), reusando `pipeline.mensagem_legivel` | item I8 de 05/11; o raio-x fala com quem é de fora | P | baixo | `raiox.py`
- Pedidos para outras frentes: nenhum.
- Próximo prompt sugerido: "Frente Para fora: o Ricardo aprovou R1 a R3; construa num ramo e rode test_fachadas."
