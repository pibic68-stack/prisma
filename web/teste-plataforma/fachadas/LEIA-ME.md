# Sites de fachada para testar o raio-x

Dez sites **fictícios** (escola, cursinho, blog, editora, portal antigo, plataforma de curso…) para ver se a nota
do raio-x faz sentido. A lista com links está em `index.html`. A nota esperada de cada um está em `fachadas.json`.

## Como testar

1. Abra a PRISMA pelo **link da nuvem** (o raio-x recusa `localhost` e endereços internos, de propósito).
2. Abra `<link da nuvem>/teste-plataforma/fachadas/` e escolha um site.
3. Copie o link do site e cole no raio-x (`<link da nuvem>/raio-x.html`).
4. Compare a nota com a tabela abaixo.

Sem internet, a mesma conta roda no computador (dentro de `backend/`):

```bash
python testes/test_fachadas.py --tabela
```

## As notas de hoje (05/11)

"Justa" é a nota que uma pessoa daria olhando a página. "Raio-x" é o que o raio-x deu.

| Site | Grupo | Justa | Raio-x |
|---|---|---|---|
| `escola-girassol.html` | alta | alta | 100 |
| `cursinho-trilha.html` | alta | alta | 100 |
| `blog-professora-lia.html` | alta | alta | 95 |
| `editora-horizonte.html` | meio | meio | 74 |
| `portal-colegio-antigo.html` | baixa | baixa | 9 |
| `ead-turbo.html` | baixa | baixa | 26 |
| `lista-em-imagem.html` | baixa | baixa | **58** |
| `armadilha-maquiada.html` | armadilha | baixa | **100** |
| `armadilha-javascript.html` | armadilha | baixa | **75** |
| `armadilha-injusta.html` | armadilha | alta | **74** |

## O que os testes mostraram sobre o sistema de notas

- **Separa bem os extremos.** Os sites bons ganham 95 a 100 e o selo. Os ruins de verdade ganham 9 e 26.
- **A lista em foto ganha 58.** Para quem usa leitor de tela, a página é vazia. Como tem pouco texto, quase nada
  "falha". A barreira mais grave (todo o conteúdo em imagem) pesa só 3 pontos.
- **A página maquiada ganha 100.** O raio-x confere se o `alt` existe, não se ele descreve algo. Também não vê
  letra em `rem`, contraste, `all-small-caps`, legenda vazia, vídeo que toca pelo JavaScript e zoom travado pelo CSS.
- **App montado por JavaScript ganha 75**, seja bom ou ruim: o raio-x lê só o HTML que chega do servidor.
- **A página boa com detalhes perde o selo (74).** Dois `h1`, uma etiqueta "novo" em maiúsculas, um "etc." e o
  rodapé de 11 px tiram 6 pontos. Detalhe pesa quase o mesmo que imagem sem descrição.

Ideias para o time decidir (nada disso foi feito):
alt genérico ("imagem", "foto") contar como sem alt; letra em `rem` e `em` também ser conferida; página com quase
nenhum texto e muita imagem ganhar aviso; pesos maiores para as barreiras que impedem o acesso (imagem, vídeo,
campo) do que para as de conforto (abreviação, maiúsculas); dizer no relatório quando a página parece montada por
JavaScript.

## Regras

- Tudo aqui é fictício. Nenhuma escola, empresa ou pessoa real.
- Criou ou mudou um site? Atualize `fachadas.json`. O teste `backend/testes/test_fachadas.py` confere que cada nota
  fica na faixa esperada.
- Melhorou o raio-x e uma armadilha mudou de nota? Ótimo: atualize a faixa no `fachadas.json` e a tabela acima.
