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
