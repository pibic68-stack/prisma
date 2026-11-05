# Site da PRISMA (protótipo de interface)

**PRISMA**: Plataforma de Recursos Inclusivos e Sala de Materiais Acessíveis.
Só interface por enquanto: dados fictícios, sem backend, login falso.

## Como abrir

Dê **duplo clique em `index.html`**. Não precisa instalar nada nem ter internet:
fontes, ícones e a biblioteca de animação estão dentro da pasta.

Se preferir um servidor local (a partir da raiz do repositório):

```bash
python -m http.server 8765 --directory web
```

e abra http://localhost:8765.

## Páginas

| Arquivo | O que é |
|---|---|
| `index.html` | Página inicial: escola pixel, **prisma animado "É isso que fazemos"** (`css/vitrine.css`, `js/vitrine.js`, imagens em `assets/vitrine/`), diagrama radial, antes e depois, públicos, princípios |
| `raio-x.html` | **Raio-x de acessibilidade** grátis (página ou material), com nota, o que corrigir e selo (`js/raiox.js`, `css/fora.css`) |
| `teste-plataforma/` | **Cursinho Exemplo**, plataforma de mentira para testar: `painel.html` usa a API passo a passo; `ruim.html` e `boa.html` para o raio-x; `fachadas/`: dez sites fictícios (nota alta, baixa e armadilhas) para avaliar a nota do raio-x |
| `parceiros.html` | **PRISMA para plataformas**: o que oferecemos, a API em três pedidos, cuidados (`css/fora.css`) |
| `entrar.html` | Login: escolher perfil → formulário (professor, família, aluno com senha de figurinhas) |
| `painel/escola.html` | Painel da escola (só leitura): professores, turmas, alunos e materiais |
| `painel/professor.html`, `aluno.html`, `familia.html` | Painel de cada perfil (turmas, envio, aprovação, biblioteca, estrelas, feedbacks) |
| `guia-professor.html` | **Guia do professor**, passo a passo, com telas reais (`assets/guia/`). O PDF em `docs/pilotos/` sai desta página |
| `admin.html` | **Administração** (só no computador do time ou com senha): IA, códigos de piloto, **chaves de parceiros**, começar do zero, planilha do piloto |
| `compartilhar.html` | QR code e link para abrir a PRISMA em outro aparelho; contas de demonstração (só no próprio computador) |
| `prisma-instrucoes/index.html` | Aba **Instruções**: mini curso interativo + manual com PDF para baixar. Usa o CSS e a barra de acessibilidade do site. Gerada por `prisma-instrucoes/build.py` a partir de `docs/manual/padroes.json` (ver `prisma-instrucoes/LEIA-ME.md`) |

## Onde mexer

| Quero mudar… | Arquivo |
|---|---|
| Cores, fontes, tamanhos | `css/tokens.css` |
| Botões, cartões, barra de acessibilidade | `css/componentes.css` |
| Necessidades do seletor, regras, alunos fictícios, textos das 5 etapas | `js/dados.js` |
| A ficha de exemplo e suas versões adaptadas | `js/material.js` + `css/ficha.css` |
| Diagrama radial | `js/diagrama.js` + `css/diagramas.css` |
| Diagrama antes e depois | `js/fluxo.js` + `index.html` (seção `#antes-depois`) |
| Login (formato dos dados, para o backend) | `js/auth.js` |

### Ligar ao backend depois

O envio e a revisão de materiais **já falam com a API** (`js/api.js`, `js/professor.js`, `js/biblioteca.js`).
Para ver funcionando, rode o servidor do backend, que também entrega este site:

```bash
cd backend
python -m adaptador.api      # abra http://127.0.0.1:8000/painel/professor.html
```

Abrindo o site por duplo clique ou por outro servidor, ele procura a API em `http://127.0.0.1:8000`
(para outro endereço, abra a página com `?api=http://endereco:porta`). O login continua falso: só
`js/auth.js` precisa mudar quando existir login de verdade. As regras de `js/dados.js` ainda são fictícias.

## Arte e animações (geradas por script)

Rodar dentro de `web/`, com Python e Pillow (`pip install pillow`):

| Script | Gera |
|---|---|

As animações ficam com cara de pixel art no navegador: `js/lottie-pixel.js` desenha em baixa resolução,
troca cada pixel pela cor da paleta que mais aparece em volta dele e amplia sem suavizar, sempre por um número
inteiro (2x, 3x) para todos os pixels terem o mesmo tamanho.

A escola do topo (`assets/img/escola.jpg`), os personagens (coruja = professor, preguiça = aluno,
urso = família) e o carcará (mascote do time) vieram das ilustrações do time e estão em `assets/img/`.

## Acessibilidade (a interface pratica o que a PRISMA prega)

- Barra no topo: aumentar letra, alto contraste, fonte para dislexia, daltonismo (protanopia, deuteranopia,
  tritanopia, acromatopsia) e pausar animações (fica salvo no navegador). As cores de cada modo ficam em `css/tokens.css`.
- Respeita "reduzir movimento" do sistema.
- Tudo navegável por teclado, com foco visível; o seletor de necessidade funciona com as setas.
- Cor nunca sozinha: todo status tem ícone ou palavra.

Licenças de fontes, ícones e biblioteca: [`assets/LICENCAS.md`](assets/LICENCAS.md).
