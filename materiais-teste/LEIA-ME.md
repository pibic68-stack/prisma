# Materiais de teste (ciclo da água, Ciências, 5º ano)

Feitos pelo time para a demonstração: texto e desenhos próprios, sem dados reais. Podem ir para a IA gratuita
e para a apresentação.

| Arquivo | O que mostra no PRISMA |
|---|---|
| `1-texto-leitura-facil.pdf` | Texto longo e sem imagem: Leitura Fácil (frases curtas), instrução em passos, linhas de resposta, quadro "Hoje vamos". Turma com aluno "Texto mais direto". |
| `2-imagem-cores.pdf` | Desenho em que só a cor diz o que é cada seta: símbolos sobre as cores e legenda. Turma com aluno "Cor sempre com símbolo". |
| `3-audio-aula.wav` | Aula falada: a IA transcreve. |
| `4-video-aula.mp4` | Vídeo com 4 slides e narração: transcrição e "O que aparece na tela". |

## Antes da apresentação (uma vez, no computador do time)

1. **Áudio e vídeo:** já vêm prontos, com uma voz sintética.
2. **Deixar a IA pronta:** dois cliques em `preparar-para-apresentacao.bat`. Ele passa os 4 materiais pela IA
   com paciência (até 20 minutos, tentando de novo quando o Google está ocupado) e guarda as respostas.
   Na apresentação, enviar estes mesmos arquivos faz as versões saírem em segundos, sem depender do Google.

## `novos/` (04/11): materiais que acharam defeitos de verdade

Feitos pelo time com `novos/gerar_novos.py` (precisa de pdflatex e python-pptx). Entram sozinhos na rede de
segurança (`backend/testes/test_materiais_teste.py`).

| Arquivo | O que testa | Defeito que achou (corrigido) |
|---|---|---|
| `matematica_7ano_fracoes.pdf` | LaTeX com frações, equações em destaque, tabela com linhas, figura colorida, questões com alternativas na mesma linha | acentos soltos ("Fra¸c˜oes", o til virava vetor); "Atenção:" e a equação grudavam no parágrafo; alternativas "A) … B) …" numa caixa só |
| `ciencias_6ano_slides.pptx` | slide de capa, tópicos, tabela, texto colorido | título saía como nome do arquivo; tabela virava lista com travessões |
