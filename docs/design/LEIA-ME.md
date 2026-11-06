# Proposta de design de 05/11 (Ricardo)

**Situação:** pronta e testada no navegador, **ainda não está no site**.
Combinado do time: o Gabriel (Szpigel) aplica no `main`, para não embaralhar o trabalho.
O código está todo no ramo `claude/platform-animations-design-b5fcfc`.

## Como ver antes de aplicar

```bash
python -m http.server 8765 --directory web
```

Abra `http://localhost:8765`. No console do navegador:

- Para ver o pôr do sol e a noite sem esperar 12 minutos, cole isto e troque o número (segundos, de 0 a 720):

```js
document.getAnimations().forEach(a => { if (a.effect.getTiming().duration === 720000) { a.pause(); a.currentTime = 380 * 1000; } });
```

Bons momentos: 0 (tarde, a cena de sempre), 175 (pôr do sol), 380 (noite), 570 (amanhecer).

## O que mudou

| # | O quê | Arquivos |
|---|---|---|
| 1 | **Prisma com mais vida.** Uma faixa azul "lê" a folha. Pedaços da aula entram no prisma. Um reflexo passa pelo vidro. Uma faísca pequena onde a luz se abre. Cada pacotinho tem a cor do seu feixe. O quadradinho da versão na lista "acende" quando o pacotinho chega. | `web/index.html`, `web/css/vitrine.css` |
| 2 | **Fundo bege contínuo no "Como funciona".** Quando o caderno da direita era mais alto que o desenho, sobrava uma faixa branca embaixo. A coluna agora é toda bege e o desenho fica centrado. | `web/css/diagramas.css` |
| 3 | **Laptop da Coruja em grafite e cinza, com teclas visíveis.** A animação é a mesma. A caneca continua azul, para contrastar. A resolução do desenho subiu de 128 para 192 (com 128 as teclas viravam borrão). | `web/assets/anim/computador.js`, `web/index.html`, gerador `docs/design/recolorir_laptop.py` |
| 4 | **Legenda por cima da animação** (achado na varredura). "Prof.ª Coruja" cobria a caneca e "Preguiça, 5º ano" cobria os livros. A animação agora começa abaixo da foto e da legenda. | `web/css/paginas.css` |
| 5 | **Cena do topo animada.** Nuvens andando devagar para a direita (passam por trás da montanha). Brisa nas palmeiras, tulipas e margaridas (menos de 1 grau). Ciclo de dia e noite: o sol se põe atrás do morro, o céu fica laranja e roxo, a noite tem lua, estrelas e as janelas da escola acesas, e o sol nasce à esquerda. O dia inteiro leva 12 minutos, bem devagar. O carcará fica pousado (o voo foi testado e guardado para depois: `docs/design/voo-do-carcara/`). O balão de fala também saiu (o Ricardo preferiu a cena sem ele). | `web/index.html`, `web/css/cena.css`, `web/css/cena-ciclo.css` (gerado), `web/js/cena.js`, `web/assets/img/cena/` (gerado) |

### Como a cena é feita

A imagem `escola.jpg` continua igual (a tela de Entrar e os sites de fachada usam).
O gerador `docs/design/gerar_cena.py` recorta dela as camadas, de trás para a frente:

céu · luz da tarde, da noite e do amanhecer · estrelas · sol · lua · nuvens · frente (montanha, escola, árvores) ·
plantas que balançam · janelas acesas.

- O sol que estava atrás da nuvem foi refeito espelhando a parte de baixo, que estava limpa.
- Mudou alguma regra? Rode `python docs/design/gerar_cena.py` de novo (uns 4 segundos).
  Com `--previa`, ele salva as máscaras em `docs/design/previa/` para conferir (essa pasta não vai para o Git).
- Peso: as 18 imagens somam 332 KB. A `escola.jpg` sozinha tinha 293 KB.

## Acessibilidade (o que foi seguido)

- Tudo é enfeite: `aria-hidden` na cena. O texto alternativo do carcará continua na imagem dele.
- Movimento lento, contínuo e sem piscar. A faísca do prisma aparece uma vez a cada 2,6 segundos, longe do limite
  de 3 por segundo.
- **"Pausar animações"** na barra (ou "menos movimento" no sistema) desliga tudo. A cena volta a ser a de sempre,
  de tarde, parada.
- O texto do topo fica na placa clara, com as mesmas cores a qualquer hora. À noite o contraste do texto não muda.
- Quando a cena sai da tela, tudo pausa (economiza bateria) e continua de onde parou.
- Alto contraste: os pacotinhos do prisma ficam na cor do texto, como os feixes.

## Para aplicar (Gabriel)

1. Trazer o ramo ou copiar os arquivos da tabela acima. As imagens novas estão todas em `web/assets/img/cena/`.
2. Nada no servidor mudou. Nenhum teste do `backend/testes/` olha estes arquivos.
3. Conferir no navegador: o topo de tarde igual ao de antes e "Pausar animações".
4. Se quiser o dia mais curto ou mais longo: `--dia: 720s` no começo de `web/css/cena.css` (e em `web/css/entrar.css`).
   As porcentagens do ciclo acompanham qualquer duração.

### Pontos de atenção

- O filtro de cor da noite roda sobre a imagem grande da cena. Em computador fraco pode pesar. Se pesar, trocar
  `--dia` por um valor maior ou tirar só o `cena-terra` (o céu e a lua continuam mudando).
- Uma nuvem pequena atrás do bondinho da direita ficou parada (está quase toda escondida).

## Varredura de visual: o que foi resolvido (05/11, segunda rodada)

| # | Problema | O que foi feito | Arquivos |
|---|---|---|---|
| D1 | Menu diferente em cada página | Um menu só em todas as páginas públicas (Início, Raio-x, Parceiros, Guia, Compartilhar, Instruções): O que fazemos, Como funciona, Para quem, Instruções, Raio-x, Guia e o botão escuro "Entrar". A página atual fica marcada. A tela de Entrar continua só com "Voltar ao site", como os painéis: é a porta do sistema. | as páginas, `web/prisma-instrucoes/src/pagina.html` (+ `build.py`) |
| D2 | "O PRISMA" e "a PRISMA" | **É "a PRISMA".** Trocado no site inteiro (`web/`), em `docs/pilotos/` e no `README.md`, com a concordância revisada ("tenta de novo sozinha"). Regra gravada no `CLAUDE.md`. | `docs/design/trocar_o_prisma.py` |
| D3 | Raio-x, Parceiros e Guia com metade da tela vazia | Raio-x: ilustração de uma página com a lupa passando e cada barreira virando "certo", com a Coruja. Parceiros: a PRISMA dentro da janela de outra plataforma, com o carcará. Guia: os 10 passos viram um índice fixo à direita, que marca o passo que está na tela; os três botões do topo cabem numa linha. No celular as ilustrações somem (o formulário vem logo). | `web/raio-x.html`, `web/parceiros.html`, `web/css/fora.css`, `web/guia-professor.html` |
| D4 | Uma palavra sozinha na linha dos títulos, no celular | No celular a quebra forçada some e o navegador equilibra as linhas (`text-wrap: balance`). | `web/css/base.css`, títulos com espaço depois do `<br>` |
| D5 | Topo no celular | O rótulo de 4 linhas some no celular (o nome completo está no rodapé). Os dois botões têm a mesma largura. O quadradinho amarelo dos rótulos longos fica na primeira linha em todo o site. | `web/css/paginas.css`, `web/css/componentes.css` |
| D6 | Tela de Entrar com a imagem parada | Mesma cena animada da página inicial (nuvens, brisa, dia e noite). O carcará fica pousado ali. "Voltar ao site" não quebra mais em duas linhas. | `web/entrar.html`, `web/css/entrar.css` |
| D7 | Pixels de tamanhos diferentes em "Para quem" | O livro e os livros subiram de resolução: os três quadros agora têm pixel de 2 px. | `web/index.html` (`data-res`) |

### Falta (fora do alcance desta proposta)

- **PDF do guia do professor**: o HTML mudou, mas o PDF não foi gerado aqui (falta o Chromium do Playwright neste
  computador). Rodar `python docs/pilotos/gerar_guia_pdf.py`.
- **Telas do guia** (`web/assets/guia/`): são fotos da plataforma e ainda mostram "O PRISMA" em alguns textos.
  Somem quando o servidor também usar "a PRISMA" e as fotos forem tiradas de novo.
- **"o PRISMA" no servidor e nos outros documentos**: 52 vezes em `backend/adaptador/` (mensagens que o usuário vê)
  e umas 100 em `docs/`. O mesmo script resolve:
  `python docs/design/trocar_o_prisma.py backend/adaptador --gravar` (rodar os testes depois: alguns podem
  conferir o texto das mensagens). Os PDFs gerados (manual, plano de negócio) precisam ser gerados de novo.
