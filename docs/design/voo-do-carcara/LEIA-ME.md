# Voo do carcará (guardado, fora do site)

Em 05/11 o carcará chegou a voar pela cena do topo, mas o Ricardo achou que ainda não estava no ponto.
O voo saiu do site. Fica guardado aqui para o time retomar.

| Arquivo | O que é |
|---|---|
| `carcara_voo.py` | separa o galho do pássaro (`galho.png` + `carcara-pousado.png`) e desenha os 4 quadros do voo (`carcara-voo.png`, 84 x 56 cada). `python docs/design/voo-do-carcara/carcara_voo.py` gera em `quadros/`. |
| `voo.js` | o código do voo como estava: 4 voos por dia da cena, caminho calculado pela placa do texto, viradas escondidas. |
| `voo.css` | o CSS do pássaro separado e do pássaro voando. |

## O que achamos que falta

- Os quadros do voo são desenhados por código e ficam mais simples que o pássaro pousado.
  Quadros desenhados à mão, no mesmo tamanho, devem ajudar muito.
- Decolagem e pouso: hoje ele troca de imagem de uma vez. Falta um quadro "abrindo as asas" no galho.

## Para religar

1. Rodar `carcara_voo.py` e copiar os três PNG de `quadros/` para `web/assets/img/cena/`.
2. No `web/index.html`, trocar o `<img>` do carcará por:
   ```html
   <div class="mascote-poleiro">
     <img class="pixel galho" src="assets/img/cena/galho.png" alt="" width="78" height="90">
     <img class="pixel passaro" src="assets/img/cena/carcara-pousado.png" alt="Mascote: um carcará pixelado pousado num galho" width="78" height="90">
   </div>
   ```
3. Colar `voo.css` no fim de `web/css/cena.css` e trocar `web/js/cena.js` por `voo.js`.
