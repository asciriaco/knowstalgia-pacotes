# knowstalgia-pacotes

Os pacotes de dados abertos que a app **Almanact** descarrega: o que anda por aí, mês a mês, em
cada uma das 20 regiões de Portugal (18 distritos, Açores e Madeira) e em 9 províncias de Espanha (a Galiza e a raia: Corunha,
Lugo, Ourense, Pontevedra, Zamora, Salamanca, Cáceres, Badajoz e Huelva) — aves, plantas, cogumelos,
borboletas, peixes e o resto.

Servidos pelo GitHub Pages: `https://asciriaco.github.io/knowstalgia-pacotes/regioes/<regiao>.json`
(lista em [`docs/indice.json`](docs/indice.json)). Refeitos no dia 3 de cada mês
([`mensal.yml`](.github/workflows/mensal.yml)).

**Nunca vem para aqui o texto dos almanaques populares**: esse vive num repositório privado. O que os
pacotes levam deles são factos (o trabalho, o mês, a fase da Lua), provérbios populares e sinais do céu escritos por
palavras nossas.

## Formato (versão 1)

```json
{"versao": 1, "regiao": "lisboa", "nome": "Lisboa", "gerado": "2026-10-20", "fontes": "…",
 "totais": [12 inteiros],
 "especies": [[gbif, nome_pt, cientifico, grupo, iucn, imagem, [12 contagens]], …]}
```

- `totais[m]` — observações **de todas as espécies** na região no mês `m` (Janeiro = 0): o esforço
  de observação. Há muito mais gente a observar em Abril do que em Janeiro, por isso a app compara
  **frequências** (`contagem ÷ total`), nunca contagens.
- `gbif` — chave da espécie no GBIF (`https://www.gbif.org/species/<gbif>`).
- `nome_pt` — nome português da Wikidata ou, sem ele, o nome vernáculo do GBIF mais apoiado pelas fontes (a EUNIS, europeia, pesa mais); `null` quando não há (nunca o nome científico repetido). Os do GBIF ficam em `nomes/` para não se repetirem os pedidos. Cobertura em 2026-10-25: 3 192 de 8 254 espécies (39%), depois de retirados 23 rótulos da Wikidata que eram só o nome científico ou o género («Calluna», «datura stramonium»); o resto são sobretudo insectos, líquenes e plantas pequenas sem nome comum em fonte aberta.
- `grupo` — aves, plantas, cogumelos e fungos, borboletas, libélulas, abelhas e vespas,
  escaravelhos, insectos, aranhas, mamíferos, anfíbios, répteis, tubarões e raias, crustáceos,
  moluscos, estrelas e ouriços-do-mar, anémonas e medusas, ascídias, peixes, algas, outros.
- `iucn` — `CR`, `EN`, `VU`, `NT` ou `null` (Lista Vermelha da IUCN, pelo GBIF).
- `imagem` — nome de um ficheiro do Wikimedia Commons, ou `null`.

Uma espécie entra no pacote de uma região com **5 ou mais observações** lá, e no catálogo com
**10 ou mais** no conjunto das 29 regiões.

## Sabedoria (`docs/sabedoria.json`)

170 provérbios da terra, do mar e do tempo (por mês, por festa ou para todo o ano) e 18 sinais do céu, com a fonte de cada
um: Rolland 1841 (domínio público), Reis e Baptista 2020 (CC BY 4.0) e os almanaques. Leva também «O que diziam os antigos»: Lunário Perpétuo (1857) e Reportório dos Tempos (1594),
em domínio público, passados para português de hoje.

## Navegação (`docs/navegacao.json`)

As 47 barras (nome e posição aproximada), as rias e canais que mudam, com o fundo que o plano de dragagens da DGRM quer
manter, e as páginas oficiais. **Não serve para navegar.** O estado das barras não está aqui: a app lê-o na Autoridade Marítima.

## Licenças (`docs/licencas.json`)

Que licença, registo ou comunicação pede cada prática no continente, com preços, onde se trata e a lei. `verificado` é o dia em que
se leu a lei. Confirmar sempre no serviço oficial.

## Regras de pesca em Espanha (`docs/leis_fora.json`)

Para quem abre a app do outro lado da fronteira: licenças, limites, tamanhos, épocas e horas na Galiza, no Minho internacional e, em
traços gerais, no resto de Espanha. `ate` é o último dia em que as normas dos rios valem (saem outras todos os anos, em dezembro).
Monta-se no repositório privado (`knowstalgia-dados/leis_fora`).

## Zonas de aviso do tempo (`docs/avisos/<país>.json`)

Contornos simplificados das zonas de aviso de 15 países, para a app saber que avisos valem num sítio fora de Portugal.
Feitos por `pipelines/zonas_avisos.py` a partir do `geocodes.json` do MeteoAlarm (fonte: EUMETNET – MeteoAlarm,
https://meteoalarm.org). Refazer quando a app disser «zonas desconhecidas».

## Espanhol e inglês (`docs/linguas/{es,en}.json`)

`{"versao": 1, "textos": {português: tradução}, "nomes": {nome científico: nome comum}}`. Os pacotes são só em português; a app
põe isto por cima. Um texto sem tradução aparece em português e uma espécie sem nome aparece com o científico.
Os textos editam-se em `linguas/`; os nomes vêm da Wikidata e do GBIF (`pipelines/linguas.py`), com emendas em
`nomes/linguas_corrigidos.json`. ⚠ Ao mudar um texto num pacote, muda-se também a chave em `linguas/`, senão volta ao português.

## Saberes da planta (`docs/saberes.json`)

Um só ficheiro para o país: o que a tradição dizia de cada planta, o que a ciência sabe e o que é
perigoso, em blocos separados, com as fontes. Leva só **textos nossos** e referências: nunca trechos
das obras, nem doses ou instruções de tratamento. Chave = `gbif`.

Não é refeito pela actualização mensal: monta-se no repositório privado das fichas
(`knowstalgia-dados/saberes/montar_saberes.py`) quando elas mudam. Enquanto o molde das fichas não for
aprovado, sai vazio (só entram fichas revistas).

Fontes: monografias da Agência Europeia de Medicamentos (reprodução autorizada citando a EMA),
estudos etnobotânicos portugueses em acesso aberto (CC BY), livros antigos em domínio público e
literatura científica citada pelo DOI.

## Como se faz

```bash
cd pipelines
python fenologia.py ../brutos        # 260 pedidos ao GBIF: região × mês (retoma onde parou)
python especies.py ../brutos         # grupos, IUCN, nomes e fotografias (Wikidata)
python especies.py ../brutos --grupos  # só refaz grupos e IUCN, sem repetir a Wikidata
python nomes.py ../brutos ../nomes/vernaculos_gbif.json  # nomes PT do GBIF para as que a Wikidata não tem
python montar.py ../brutos ../docs ../nomes/vernaculos_gbif.json   # os pacotes
python -m pytest -q
```

O GBIF corta quem pede depressa (`Too many API requests`): o cliente (`gbif.py`) espera 1,2 s entre
pedidos e recua de 30 s a 15 min quando é travado.

**Filtros** das observações: Portugal, desde 2000, `HUMAN_OBSERVATION` e `MACHINE_OBSERVATION`
(seres vivos vistos, não colecções de museu nem fósseis), presentes, sem problemas de coordenadas.
As regiões são o nível 1 do GADM (`PRT.1_1` Aveiro … `PRT.20_1` Viseu); `regioes.py` confirma os
nomes no arranque e pára se o GADM mudar a numeração.

## Fontes e licenças

| | Licença |
|---|---|
| Observações — [GBIF.org](https://www.gbif.org), API de ocorrências (consulta por facetas) | CC0, CC BY 4.0 e **CC BY-NC 4.0**, registo a registo |
| Nomes portugueses e científicos — [Wikidata](https://www.wikidata.org) | CC0 |
| Nomes vernáculos — GBIF (Catalogue of Life, EUNIS, ITIS…) | CC BY 4.0 / CC0, por lista |
| Fotografias — [Wikimedia Commons](https://commons.wikimedia.org) | a de cada ficheiro (a página do ficheiro diz qual) |
| Estatuto de ameaça — Lista Vermelha da IUCN, tal como o GBIF a publica | uso não-comercial |
| Regiões — [GADM](https://gadm.org) nível 1, tal como o GBIF o aplica | uso não-comercial |

⚠ **Os pacotes misturam registos CC BY-NC e o estatuto da IUCN, que são não-comerciais.** A app é,
por agora, não-comercial. Se deixar de o ser: pedir as facetas com
`license=CC0_1_0&license=CC_BY_4_0` e tirar o campo `iucn`.

Citação: *GBIF.org (2026), consulta da API de ocorrências por facetas, filtros acima,
https://www.gbif.org*. As consultas por facetas não geram DOI; se for preciso um DOI citável,
faz-se um descarregamento pelo portal com os mesmos filtros.

## Brasil
`docs/regioes/br-*.json` (27 estados) fazem-se à parte, de três em três meses (`.github/workflows/brasil.yml`), com os brutos em `brutos_br/`.
`docs/avisos/BR.json` são os contornos dos estados (IBGE, `pipelines/estados_br.py`), só para saber de qual é um sítio.
