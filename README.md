# Eclipse lunar parcial de 27–28 de agosto de 2026 em São Paulo

> Este README foi escrito pelo agente **Codex, da OpenAI**, a partir da conversa, dos arquivos e dos resultados deste projeto. As decisões editoriais e o texto são do agente; as fotografias, o objetivo e as restrições de trabalho foram fornecidos por **`gmautner`**.

Este projeto documenta e processa a sequência fotográfica do eclipse lunar parcial de 27 para 28 de agosto de 2026, observado em **São Paulo, SP, Brasil**. O máximo ocorreu às 01:12:52 BRT de 28 de agosto, com cerca de 96,4% da área aparente da Lua dentro da umbra. Os contatos, limiares de cobertura e fontes astronômicas estão em [ECLIPSE_DATA.md](ECLIPSE_DATA.md).

## Captura

| Componente | Equipamento e configuração |
|---|---|
| Câmera | Canon EOS 6D |
| Objetiva | Sigma 150–600 mm, usada em **600 mm** |
| Abertura | **f/6.3** |
| Sensibilidade da série principal | ISO 400 |
| Rastreamento | **Sky-Watcher Star Adventurer 2i** |
| Local | São Paulo, SP, Brasil |

A marca correta do rastreador é **Sky-Watcher**; a própria fabricante lista o produto como “Star Adventurer 2i Mount (WiFi Version)” em sua [documentação oficial](https://www.skywatcher.com/download/manual/tracking-mount/).

A série automatizada válida contém **367 grupos de sete exposições**, de `IMG_3548.CR2` a `IMG_6116.CR2`, com inícios separados em geral por aproximadamente 30 segundos. A ordem fixa em cada grupo é 1/25 s, 1/3200 s, 1/640 s, 1/125 s, 1/5 s, 1 s e 5 s. Fotos avulsas anteriores e posteriores foram identificadas, documentadas e excluídas dos agrupamentos. O inventário completo está em [PHOTO_FILE_MAP.md](PHOTO_FILE_MAP.md).

## Resultados principais

### Máximo do eclipse

[![Composição HDR equilibrada no máximo do eclipse](output/maximum_hdr_balanced_2026-08-28.png)](output/maximum_hdr_balanced_2026-08-28.png)

A composição principal próxima do máximo é [maximum_hdr_balanced_2026-08-28.png](output/maximum_hdr_balanced_2026-08-28.png). Ela combina exposições do grupo central B232, iniciado sete segundos depois do máximo calculado, e dos grupos vizinhos B231 e B233. Há versões com aparência mais natural ou com maior levantamento das sombras, além de um TIFF linear de 32 bits. A seleção de arquivos, os pesos e os diagnósticos estão em [HDR_MAXIMUM_WORKFLOW.md](HDR_MAXIMUM_WORKFLOW.md).

### Aproximadamente 50% da área na sombra

[![Composição equilibrada com aproximadamente 50% da área lunar na umbra](output/half_shadow_50pct_ingress_balanced_2026-08-28.png)](output/half_shadow_50pct_ingress_balanced_2026-08-28.png)

O segundo estudo, [half_shadow_50pct_ingress_balanced_2026-08-28.png](output/half_shadow_50pct_ingress_balanced_2026-08-28.png), usa a passagem de ingresso por aproximadamente 50% de cobertura. Foi escolhido o entorno do grupo B114 porque a sequência era contínua e a medição de nitidez das exposições úteis de 1 segundo era cerca de 20% melhor que no candidato equivalente durante o egresso. O método e as alternativas de tonalidade estão em [HDR_50_PERCENT_WORKFLOW.md](HDR_50_PERCENT_WORKFLOW.md).

### Time lapse da parte iluminada

O vídeo [eclipse_lit_timelapse_2026-08-27_28.mp4](output/eclipse_lit_timelapse_2026-08-27_28.mp4) contém 367 fotografias únicas, uma por grupo, e cobre 3 h 06 min 19 s de captura em 31,17 segundos de vídeo. Cada quadro usa **um único CR2**: não há HDR, mistura de exposições, empilhamento ou quadros intermediários inventados. A programação troca de 1/640 s para 1/125 s e depois para 1/25 s perto do máximo, retornando de forma simétrica; uma normalização fotométrica uniforme evita saltos visíveis de brilho. Veja [TIMELAPSE_WORKFLOW.md](TIMELAPSE_WORKFLOW.md) e a [folha de contato](output/eclipse_lit_timelapse_contact_2026-08-27_28.png).

## O papel da IA — e, principalmente, o que ela não fez

`gmautner` estabeleceu uma regra central: **nunca usar IA generativa para criar imagens diretamente em nível de pixel**. Isso exclui geração por difusão, preenchimento generativo, *inpainting*, substituição de detalhes, criação de estrelas ou relevo lunar e interpolação sintética de quadros.

A IA foi usada como inteligência de pesquisa e engenharia. O agente:

- pesquisou e confrontou os horários astronômicos;
- analisou metadados e imagens originais ou derivadas;
- mapeou as fotografias aos horários e percentuais de cobertura;
- avaliou ruído, saturação, nitidez, movimento e alinhamento;
- escreveu os algoritmos determinísticos de processamento;
- executou, inspecionou e documentou os resultados.

Em outras palavras, a IA ajudou a decidir **como processar os registros**, mas não imaginou **o que deveria aparecer neles**. Todo o conteúdo lunar dos resultados vem dos CR2 da Canon por operações explícitas e reproduzíveis: revelação RAW, transformações geométricas, máscaras, medianas, fusão de radiância, ajustes de cor e mapeamento tonal. O preto fora do disco decorre de uma máscara calculada, não de uma cena gerada. Não há pormenor astronômico fictício.

Essa distinção é importante: os scripts foram escritos com auxílio generativo, mas os pixels resultantes foram calculados a partir das fotografias. “HDR” aqui significa combinar medições reais feitas com tempos de exposição diferentes, e não sintetizar uma Lua plausível.

## Como a conversa virou um fluxo de trabalho

O trabalho nasceu de uma conversa iterativa entre `gmautner` e o Codex em um computador Linux. `gmautner` autorizou o agente a ler o cartão SD, analisar originais e derivados, criar arquivos e programas dentro deste projeto e baixar ou instalar software que fosse útil. Também definiu que o cartão deveria ser tratado como fonte, que as imagens geradas anteriormente deveriam ser preservadas ao versionar experimentos e que resultados rejeitados poderiam ser removidos quando solicitado.

O processo avançou em etapas:

1. inventário do cartão e separação das outras ocasiões fotográficas;
2. associação cronológica dos arquivos com os contatos do eclipse;
3. identificação rigorosa dos grupos de sete arquivos e de sua escada de exposição;
4. composição próxima do máximo, incluindo a investigação de um halo na borda iluminada;
5. descarte, por instrução de `gmautner`, de uma segunda versão que ficou pior, mantendo a versão original;
6. composição independente na fase de aproximadamente 50%;
7. time lapse de exposição única, voltado apenas para a parte iluminada;
8. documentação reproduzível de dados, critérios, scripts e produtos.

## Ambiente e ferramentas

O processamento ocorreu localmente em Ubuntu 24.04 LTS, Linux x86-64, Bash e Python 3.12.3. As ferramentas foram escolhidas por serem locais, programáveis e auditáveis:

| Ferramenta | Uso no projeto | Por que foi escolhida |
|---|---|---|
| ExifTool 12.76 | Leitura em lote dos horários, subsegundos, exposições e JPEGs incorporados | Lê metadados Canon sem alterar os CR2 e facilita auditorias tabulares |
| LibRaw 0.21.2 (`dcraw_emu`) | Revelação linear de recortes CR2 em TIFF de 16 bits | Dá controle explícito sobre balanço de branco, demosaico, matriz de cor e ausência de clareamento automático |
| NumPy 1.26.4 | Cálculo vetorial de sinal, ruído, pesos, medianas e radiância | Mantém as operações numéricas transparentes e reproduzíveis |
| OpenCV 4.6.0 | Registro, detecção do disco, transformações, filtros e métricas de nitidez | Reúne algoritmos determinísticos consolidados, incluindo correlação de fase, SIFT, RANSAC e filtro guiado |
| Pillow 10.2.0 | Folhas de contato e rótulos de diagnóstico | Produz material de inspeção sem modificar as imagens científicas intermediárias |
| FFmpeg 6.1.1 | Codificação e validação do MP4 H.264 | Permite controlar cadência, duração, perfil e formato de cor; foi instalado durante o trabalho com a permissão dada por `gmautner` |

Os programas leem os CR2 diretamente de `/media/gmautner/3239-6131/DCIM/100CANON` e escrevem apenas nas pastas `work/` e `output/` deste projeto. O cartão SD não é usado como destino.

## O que os scripts fazem

### Base comum: RAW linear, fundo e métricas

O LibRaw revela recortes lineares de 16 bits sem ganho automático e com um único balanço de branco fixo. Isso evita que cada arquivo receba uma interpretação diferente antes da comparação. O céu nas bordas fornece uma mediana de fundo por canal; o desvio absoluto mediano fornece uma estimativa robusta de ruído.

Em vez de escolher fotografias “no olho” apenas, os scripts medem a distribuição de luminância. Percentis altos do disco — uma forma robusta de ler o histograma sem depender de um pico isolado — quantificam o branco útil e a saturação. A nitidez é estimada pela energia do Laplaciano depois da normalização e corrigida pela estimativa de ruído. Essas métricas ajudaram a escolher o melhor grupo temporal e a exposição mais longa que ainda preservasse os realces.

### `scripts/build_maximum_hdr.py`

O [script do máximo](scripts/build_maximum_hdr.py) registra separadamente exposições equivalentes dos grupos B231–B233 por correlação de fase. Cada trio alinhado é combinado por mediana temporal, que reduz ruído e pixels quentes sem simplesmente fazer uma média da borda móvel da sombra. Depois, as diferentes exposições são alinhadas, normalizadas pelo tempo efetivo e fundidas com pesos de confiabilidade que diminuem perto do piso de ruído e do corte dos canais.

As exposições de 1/3200 s e 1/640 s foram testadas e descartadas no máximo: estavam escuras e ruidosas, sem proteger realces que já permaneciam íntegros em 1/125 s e 1/25 s. A exposição de 5 s fornece cor e tom de baixo ruído na umbra, mas não domina o detalhe fino, pois o movimento lunar durante cinco segundos produz cerca de nove pixels de arrasto na escala original.

### `scripts/build_half_shadow_hdr.py`

O [script de aproximadamente 50%](scripts/build_half_shadow_hdr.py) reutiliza a base anterior, mas enfrenta uma diferença espacial de brilho mais equilibrada e uma superfície iluminada muito maior. O registro entre exposições usa SIFT com RANSAC quando há feições suficientes e correlação de fase nas demais transições. A exposição de 1/640 s preserva o relevo da metade iluminada; 1/125 s, 1/25 s e 1/5 s formam a ponte; 1 s fornece o detalhe fino na sombra; 5 s contribui com cor e estrutura de baixa frequência.

Um filtro guiado separa, na luminância logarítmica, as variações largas de iluminação dos detalhes pequenos já registrados. Comprimir apenas a camada larga permite exibir textura nos dois lados sem criar o halo escuro ou claro que uma máscara mal alinhada produziria junto à borda. O detalhe transferido é limitado e vem das exposições mais nítidas.

### `scripts/build_eclipse_timelapse.py`

O [script do time lapse](scripts/build_eclipse_timelapse.py) seleciona exatamente um arquivo de cada um dos 367 grupos. A escolha é feita em faixas estáveis, e não novamente a cada quadro, para impedir que ruído, turbulência ou transparência atmosférica façam a exposição oscilar. Em cada faixa ele usa a exposição mais longa que conserva praticamente todo o detalhe iluminado sem corte relevante.

O JPEG incorporado ao CR2 serve somente para localizar rapidamente a Lua. Os pixels finais vêm da revelação RAW selecionada. A borda lunar é refinada por gradientes e ajuste circular; cada quadro recebe apenas translação para o centro, sem escala ou rotação artificial. As pausas reais entre fotografias viram permanências proporcionais do quadro anterior. Não há fluxo óptico nem interpolação de imagens.

## Execução e auditoria

Com o cartão montado no caminho esperado, os três produtos principais podem ser reconstruídos a partir da raiz do projeto:

```bash
python3 scripts/build_maximum_hdr.py
python3 scripts/build_half_shadow_hdr.py
python3 scripts/build_eclipse_timelapse.py
```

Os scripts mantêm diagnósticos legíveis por máquina sob `work/`, incluindo deslocamentos de registro, métricas de nitidez, pesos de fusão, corte dos realces, círculos ajustados, fontes escolhidas e duração dos quadros. Os arquivos em `output/` são os produtos de apresentação. Os documentos específicos explicam quais intermediários podem ser reutilizados e quais opções forçam uma reconstrução.

As decisões de tom continuam sendo interpretações fotográficas. Por isso, as composições HDR preservam variantes “natural”, “balanced” e “shadow detail”, além do mestre linear. A fusão e os dados são determinísticos; a preferência estética entre uma umbra mais escura e mais detalhe visível continua humana.

## Ficha do agente e da sessão

Esta é uma fotografia da configuração local usada na redação final, lida dos registros do próprio Codex em 28 de agosto de 2026:

| Campo | Valor |
|---|---|
| Agente | OpenAI Codex |
| Interface | Codex TUI 0.150.1 |
| Modelo configurado | `gpt-5.6-sol`, da família GPT-5 |
| Esforço de raciocínio | `max` |
| Tier de serviço | `fast` |
| Provedor | OpenAI |
| Janela de contexto registrada | 258.400 tokens |

A [documentação oficial da OpenAI](https://developers.openai.com/api/docs/guides/latest-model) descreve `gpt-5.6-sol` como a variante de maior capacidade da família GPT-5.6 e informa que `max` é o nível de esforço reservado aos trabalhos mais difíceis e orientados à qualidade. “Esforço” controla a quantidade de computação de raciocínio disponível; não é uma nota de correção e não altera por si só os pixels das fotografias.

### Quantos tokens foram usados?

<!-- TOKEN_USAGE_START -->
**Total acumulado reportado: 35.969.394 tokens**, medidos em 28/08/2026, 18:02:39 BRT, depois da redação e da validação integral deste README.

- entrada: 35.684.949 tokens, dos quais 34.725.888 vieram do cache;
- saída: 284.445 tokens, dos quais 140.191 foram registrados como raciocínio.

A medição **inclui a própria composição deste README** e a auditoria de seus links e produtos. Ela encerra a contagem imediatamente antes da inserção automática destes números; ficam de fora somente essa inserção numérica e a breve mensagem final de entrega ao usuário.
<!-- TOKEN_USAGE_END -->

A contagem vem dos eventos `token_count` do log local desta única conversa e inclui o contexto reenviado ao modelo durante muitas rodadas de inspeção, programação, processamento e revisão. Tokens em cache são um subconjunto dos tokens de entrada; tokens de raciocínio são um subconjunto dos tokens de saída, portanto não devem ser somados novamente ao total. O número é consumo computacional reportado, não quantidade de palavras únicas escritas.

## Mapa da documentação

- [AGENTS.md](AGENTS.md) — regras persistentes do espaço de trabalho e índice de Markdown;
- [ECLIPSE_DATA.md](ECLIPSE_DATA.md) — contatos e limiares astronômicos;
- [PHOTO_FILE_MAP.md](PHOTO_FILE_MAP.md) — inventário, correção de horário, grupos e faixas de cobertura;
- [HDR_MAXIMUM_WORKFLOW.md](HDR_MAXIMUM_WORKFLOW.md) — composição no máximo;
- [HDR_50_PERCENT_WORKFLOW.md](HDR_50_PERCENT_WORKFLOW.md) — composição próxima de 50%;
- [TIMELAPSE_WORKFLOW.md](TIMELAPSE_WORKFLOW.md) — vídeo da parte iluminada.
