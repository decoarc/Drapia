# FASHN VTON 1.5 no PC

- Código: https://github.com/fashn-AI/fashn-vton-1.5 commit `194a30deb69ebf9acc445a13a8695a0d85aa16ea`
- Pesos: `fashn-ai/fashn-vton-1.5` revisão `b56146615d758bcdfa0af3083b567c459ac8cde5`
  - `model.safetensors` sha256 `d6cd38286885bc29fa487ea9383f80ffeb95862e7747c630d42c5d3c05bdd35a`
  - `dw-ll_ucoco_384.onnx` sha256 `724f4ff2439ed61afb86fb8a1951ec39c6220682803b4a8bd4f598cd913b1843`
  - `yolox_l.onnx` sha256 `7860ae79de6c89a3c1eb72ae9a2756c0ccfbe04b7791bb5880afabd97855a411`
- Instalado em `%LOCALAPPDATA%\drapia` (`fashn/`, `venv-fashn/`, `hf/`), fora do OneDrive. PyTorch 2.11.0+cu128, Python 3.12.

```bash
export HF_HOME="$LOCALAPPDATA/drapia/hf"
"$LOCALAPPDATA/drapia/venv-fashn/Scripts/python.exe" experiments/fashn/run.py experiments/fashn/outputs PESSOA PECA tops flat-lay --seeds 42,7
```

## Medições (2026-12-24, RTX 4070 Laptop 8 GB, bf16, 30 passos, 1 pessoa e 1 jaqueta)

| Item | Valor |
|---|---|
| Carregar os modelos | 21,4 s (primeira vez, inclui baixar o human parser) |
| Gerar uma imagem | 40,0 s e 38,7 s |
| Pico reservado pelo PyTorch | 5,46 GB |
| Memória da placa em uso (total) | 6,78 GB |
| Saída | 576 × 835 |

## Observado

- Resultado natural: dobras, sombras, mangas e gola coerentes; rosto, pose e fundo preservados.
- A foto mostra a jaqueta fechada e o modelo a **abriu e inventou uma camiseta branca** por baixo, nas duas sementes.
- Mexeu na bermuda: cordão alterado; na semente 7, uma mancha azul que parece jeans.
- A detecção de pose rodou na CPU: o onnxruntime-gpu instalado pede CUDA 13 e o PyTorch usa 12.8.

## Peça inventada por baixo da jaqueta (`guided.py`)

Requisito do usuário: nada que não foi informado pode aparecer. A peça pode ficar aberta ou fechada.

- **Uso direto do modelo:** inventou tecido por baixo em 6 de 7 imagens (sementes, `guidance_scale` e máscara variados). Mudar ajustes não resolveu.
- **Correção:** colar a peça de forma automática sobre a silhueta da pessoa, pintar os braços com a cor da peça e só então chamar o modelo. Com isso, 0 de 5 (4 sementes com 12 passos e 1 com 30).
- **Resto da foto:** fora da região da peça, os pixels originais são devolvidos (`restore`), o que preserva calça, rosto e fundo.
- **Verificador (`invented`):** fração da roupa gerada com cor ausente na peça. Imagens ruins: 10,0% a 15,5%. Boas: 2,0% a 8,8%. A folga é pequena e veio de uma única peça; não detecta tecido inventado da mesma cor da peça.
- Com 12 passos leva cerca de 18 s; com 30, cerca de 44 s.
- Limites: só parte de cima, peça sozinha em fundo liso, uma pessoa e uma jaqueta testadas. Uma jaqueta fotografada fechada tende a sair fechada.

## Peça vestida em modelo (`worn.py`, 2026-12-24)

Cinco peças, 12 passos, semente 42, 16 a 17 s por imagem. A comparação é visual.

| Caso | Direto (foto inteira) | Guiado (recorte colado) |
|---|---|---|
| Camiseta branca na mulher | Natural | Manga deformada; copiou as dobras da pose do modelo |
| Camiseta azul no homem de braço erguido | Bom | Restos claros junto à gola |
| Camisa verde de manga dobrada, na mulher | Manga errada: virou longa (`covered_arms` 1,00) | Manga dobrada mantida (0,36), melhor |
| Jaqueta marrom semiaberta, na mulher | Natural, mas trouxe a camiseta do modelo | Igual |
| Jaqueta cinza aberta, na mulher | Ruim: fundiu jaqueta e camiseta | Jaqueta reconhecível, mas trouxe a camiseta do modelo |

- **Nenhum modo venceu em todas:** direto nas camisetas, guiado na camisa e na jaqueta cinza. O recorte carrega a pose de quem veste a peça.
- **Jaqueta aberta reprovada nos dois modos:** a roupa de baixo do modelo aparece na pessoa. O segmentador trata jaqueta e camiseta como uma peça só (`top`), então `invented` não acusa (até 0,008).
- Nos dois modos, o logotipo pequeno virou borrão, as letras do globo ficaram ilegíveis e o cós do jeans da mulher perdeu detalhes.
- A semente pesa: no app, com outra semente, o modo direto manteve a manga dobrada da camisa verde. Por isso o app gera os dois modos e a pessoa escolhe.
- Limites: 5 peças, 1 semente, 2 pessoas; as 3 últimas só na mulher.
- Fotos do Commons, não incluídas no repositório: [jaqueta marrom](https://commons.wikimedia.org/wiki/File:Fashion_Time,_Modeling_Photography_in_Tbilisi_-_Iranian_Model_-_Jorj_Barber_26.jpg) (Mostafameraji, CC0), [jaqueta cinza](https://commons.wikimedia.org/wiki/File:Man_in_distressed_jeans,_grey_jacket_and_T-shirt_with_skull_design.jpg) e [camisa verde](https://commons.wikimedia.org/wiki/File:Man_wearing_green_shirt-jacket,_blue_jeans_and_desert_boots_01.jpg) (May Lee, CC BY-SA 2.0).
