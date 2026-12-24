# Protótipo do provador geométrico

Foto da pessoa + foto da camiseta → foto composta, sem IA generativa e sem 3D. Roda no desktop, só na CPU. Não vale como PASS da Fase 0.

Etapas: pose → segmentação da pessoa → recorte da peça → tronco (thin-plate spline) e mangas (perspectiva) deformados separadamente → remoção da roupa antiga → sombra e composição.

## Rodar

```bash
# na raiz do repositório; o ambiente fica fora do OneDrive
export UV_PROJECT_ENVIRONMENT="$LOCALAPPDATA/drapia/venv-geometric"
uv run --project experiments/geometric python experiments/geometric/run_all.py   # tudo + outputs/comparativo.jpg
uv run --project experiments/geometric python experiments/geometric/tryon.py PESSOA PECA SAIDA.jpg --debug
```

## Modelos (em `weights/`, fora do git)

- https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task
- https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/1/selfie_multiclass_256x256.tflite
- https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx

Total: cerca de 30 MB. Licenças dos pesos **ainda não verificadas** para redistribuição no APK.

```
5134a3aad27a58b93da0088d431f366da362b44e3ccfbe3462b3827a839011b1 *pose_landmarker_full.task
c6748b1253a99067ef71f7e26ca71096cd449baefa8f101900ea23016507e0e0 *selfie_multiclass_256x256.tflite
309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8 *u2netp.onnx
```

## Limites observados (2 pessoas × 4 camisetas)

- Só camiseta de manga curta, de frente, com a peça fotografada aberta.
- Comprimento da peça e das mangas é esticado para cobrir a roupa que a pessoa já veste: não indica caimento nem tamanho.
- Ombros ficam angulosos; a manga pode cobrir a borda de um logotipo; bordas serrilhadas em peças de baixa resolução.
- Restos da cor antiga em contornos finos e manchas perto do cabelo.
- A parte interna de trás da gola aparece na frente do pescoço quando o decote novo é mais aberto.
- Braço levantado funciona com falhas na axila.
- As fotos de teste têm roupa justa e de manga curta. Roupa antiga larga ou de manga longa não foi testada.

## Jaqueta (`jacket.py`)

Teste real: jaqueta fechada de manga longa, de uma página de loja, sobre foto sem camisa. Entradas e saídas ficam em pastas ignoradas pelo git (`fixtures/private/`, `outputs/`).

- **Os pontos da peça foram marcados à mão** em um `.json` ao lado da foto (gola, ombros, axilas, barra, mangas). Recorte, pose e encaixe no corpo são automáticos.
- As proporções da peça (`1.46` ombros, altura `.86`) foram ajustadas com um único exemplo.
- Importação por URL: a loja testada responde 403 a acesso por script, na página e na imagem. A foto veio de um print do navegador. O importador (F03) precisa do caminho manual: print ou compartilhamento de imagem.
