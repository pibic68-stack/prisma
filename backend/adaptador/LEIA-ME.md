# `adaptador/`: o código do servidor, arquivo por arquivo

Leia na ordem em que **um material passa pela PRISMA**: chega pela API, é lido, vira uma lista de blocos, ganha
as regras do Manual, passa pela IA (só onde precisa) e sai como páginas HTML.

```
professor envia ─► api.py ─► pipeline.py ─► leitores.py / leitor_pdf.py ─► modelo.py (Documento)
                                  │
                                  ├─► transformacoes.py + regras.py   (regras do Manual, sem IA)
                                  ├─► ia.py + conceitos.py            (Leitura Fácil, imagens, conceitos)
                                  ├─► simbolos_imagem.py, braille.py  (cor com símbolo, braille)
                                  └─► renderizador.py ─► versões em HTML + revisao.json
```

## 1. Entrada e caminho do material

| Arquivo | O que faz | Mexa aqui quando… |
|---|---|---|
| `api.py` | o servidor (FastAPI): recebe envios, contas, painéis, Administração, e entrega o site `web/` | quer uma rota nova ou mudar o que o site recebe |
| `pipeline.py` | o "maestro": chama cada etapa, gera cada versão e isola as falhas (uma versão quebrada não derruba as outras) | quer uma versão nova ou mudar a ordem das etapas |
| `progresso.py` | o quadro "Acompanhar a produção" (etapas, tempo, pedidos à IA) | quer mostrar mais coisas ao professor durante a produção |
| `diario_erros.py` | guarda o erro completo em `backend/dados/erros.log` | precisa investigar um "Deu errado" |

## 2. Ler o arquivo

| Arquivo | O que faz | Mexa aqui quando… |
|---|---|---|
| `leitores.py` | um leitor por formato (.txt, .md, .pdf, .pptx, áudio, vídeo) → `Documento`; junta linhas em parágrafos, títulos, listas, questões | um formato novo ou um tipo de bloco novo |
| `leitor_pdf.py` | o leitor de PDF: letras com posição, cor e tamanho; **duas colunas e tabelas**; fórmulas (fração, raiz, expoente, vetor); figuras desenhadas e pauta; dois leitores (PyMuPDF e pdfminer) | um PDF sai embaralhado, sem figura ou com fórmula errada. **Rode `testes/test_materiais_teste.py` depois de mexer** |
| `modelo.py` | o formato interno: `Documento` = título + lista de `Bloco` (título, parágrafo, lista, imagem, resposta…) | um tipo de bloco novo |

## 3. Adaptar

| Arquivo | O que faz | Mexa aqui quando… |
|---|---|---|
| `regras.py` | lê os números do Manual (`docs/manual/padroes.json`): tamanho de letra, palavras por frase… | nunca ponha um número do Manual direto no código: ponha no JSON |
| `transformacoes.py` | as regras **sem IA** (sempre funcionam): dividir frases, legenda de cores, linhas de resposta, sumário, estrutura | uma regra nova do Manual que não precisa de IA |
| `ia.py` | a IA (hoje só o Gemini): lotes de até 6 trechos, fórmulas protegidas, conferência de cada resposta, nova tentativa, modelos reserva, plano B | trocar de IA (no futuro, uma paga) ou mudar o pedido feito à IA |
| `conceitos.py` | os conceitos-chave que não podem sumir na Leitura Fácil (professor + IA + regra sem IA) | a conferência de conceitos |
| `simbolos_imagem.py` | desenha símbolos sobre as cores das imagens (só se a turma tem aluno com "Cor sempre com símbolo") | as cores dentro das imagens |
| `braille.py` | o arquivo para o Braille Fácil e a prévia em braille | a grafia braille |
| `cache.py` | guarda as respostas da IA em disco (o mesmo material sai em segundos da 2ª vez) | — |

## 4. Saída

| Arquivo | O que faz | Mexa aqui quando… |
|---|---|---|
| `renderizador.py` | transforma o `Documento` nas páginas de cada versão (Padrão, Letras grandes, Ouvir, Leitura Fácil, Do meu jeito): capa com rótulo, cartões de questão, caixas, tabelas, botão de Libras | a aparência ou o comportamento de uma versão |
| `tipografia.py` | o "jeito LaTeX" (04/11): conta com sinal de igual vira fórmula desenhada (MathML), "01)" e "A)" viram cartão de questão, "Exemplo:" e "Atenção:" viram caixa. Na dúvida, não mexe | uma fórmula sai errada ou um tipo novo de caixa |

## 5. Contas, administração e nuvem

| Arquivo | O que faz |
|---|---|
| `contas.py` | escolas, professores, turmas, alunos, famílias, sessões, planos e códigos de piloto (SQLite em `backend/dados/`) |
| `admin.py` | a página Administração: escolher a IA, começar do zero, códigos de piloto |
| `demo.py` | as contas de demonstração (Bia, Caio, Duda) e os materiais de teste publicados |
| `estado_nuvem.py` | na Vercel: guarda os dados num Postgres para todas as cópias do site enxergarem o mesmo |
| `tunel.py` | o link público pelo `publicar.bat` (Cloudflare), testado antes de aparecer |

## 6. Ferramentas do time

| Arquivo | O que faz |
|---|---|
| `comparar_ias.py` | compara modelos de IA com os mesmos materiais (`ferramentas-do-time/comparar-ias.bat`) |
| `preparar_demo.py` | passa os materiais pela IA antes de uma apresentação |
| `__main__.py` | usar pelo terminal: `python -m adaptador material.pdf --perfil exemplos/perfil-exemplo.json` |

## 7. Para fora da escola (04/11)

| Arquivo | O que faz |
|---|---|
| `raiox.py` | o raio-x de acessibilidade: confere uma página da internet ou um material pelos critérios do Manual (e itens da WCAG), dá nota e diz o que corrigir; o selo SVG. Só busca endereços públicos (nunca a rede interna) |
| `api_fora.py` | as rotas do raio-x (grátis, 15 por dia), do selo e da API de parceiros (`/api/v1/…`, com chave criada na Administração). Para o parceiro, as versões saem como rascunho: a revisão humana continua obrigatória (P10) |

## 8. Para o time (05/11)

| Arquivo | O que faz |
|---|---|
| `relatorio.py` | o relatório do professor (.zip): página de resumo, planilha e as versões. Botão no painel do professor e, para o time, na Administração |
| `copia.py` | cópias de segurança: automática ao ligar e a cada 24 h, "Fazer cópia agora", baixar e restaurar (ver `docs/seguranca.md`) |
| `teste_real.py` | teste com a IA e a internet de verdade, no computador do time (`ferramentas-do-time/testar-com-ia-de-verdade.bat`); gera um .zip para mandar ao Claude |
