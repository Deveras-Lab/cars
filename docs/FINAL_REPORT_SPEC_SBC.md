# Especificacao do relatorio final SBC - Projeto CaRS

## 0. Escopo, evidencias e regras de redacao

Este arquivo especifica o relatorio final em LaTeX/PDF no template SBC para o projeto CaRS. O documento final deve ser um artigo tecnico-cientifico dissertativo-argumentativo, em terceira pessoa, baseado nos artefatos locais do repositorio e no pacote SBC existente em `paper/sbc_cars_report`. O relatorio deve usar a classe e os arquivos do template SBC ja presentes no projeto, especialmente `sbc-template.sty`, `sbc.bst`, `references.bib`, tabelas em `paper/sbc_cars_report/tables/` e figuras em `paper/sbc_cars_report/figures/`.

O modo de escrita deve ser rigoroso: toda afirmacao sobre literatura deve ser atribuida a uma referencia, toda afirmacao sobre resultado deve ser atribuida a CSV, relatorio de fase, protocolo ou script local, e toda incerteza deve ser explicitada. Como o holdout final ja foi executado em 2026-07-01 sob autorizacao humana, a versao final pode discutir `docs/PHASE11_FINAL_HOLDOUT_REPORT.md`, desde que mantenha as ressalvas: o candidato `phase9_ils_regret_i60_nonworsening` venceu por custo medio nos tres orcamentos, mas nao e dominador estocastico uniforme, e as instancias Euclidianas sinteticas sao evidencia de variante local, nao reproducao historica Euclidiana.

Nenhum paragrafo do relatorio final deve estar em primeira pessoa. Cada paragrafo deve conter periodos compostos, com oracoes subordinadas e oracoes coordenadas sindeticas, de modo que a argumentacao nao se reduza a frases curtas ou listas soltas. Paragrafos de desenvolvimento devem ser classificados internamente como paragrafos argumentativos, porque precisam contextualizar a ideia, apresentar dois ou tres argumentos conectados por operadores discursivos e concluir a inferencia local.

Toda secao deve comecar com um paragrafo introdutorio que explique sua funcao no argumento geral do artigo. Toda subsecao deve ter, no minimo, quatro paragrafos planejados: um paragrafo de introducao, dois paragrafos argumentativos e um paragrafo de conclusao. Quando uma subsecao demandar mais discussao, os paragrafos argumentativos podem ser expandidos, desde que o topico frasal apareca no primeiro paragrafo do bloco e a conclusao parcial apareca apenas no ultimo.

Toda tabela, grafico, imagem, diagrama e pseudocodigo deve ser acompanhado por pelo menos tres paragrafos no texto final: um paragrafo que descreva o artefato, um paragrafo que avalie o que ele mostra e um paragrafo de mini-conclusao. A mini-conclusao pode ser omitida apenas em artefatos puramente ilustrativos ou de notacao, mas ela e obrigatoria em qualquer artefato associado a resultados, comparacoes, evidencias experimentais, analise do trabalho base ou ameacas a validade.

As principais fontes locais a serem usadas sao: `paper/sbc_cars_report/references.bib`, `docs/literature/state-of-art-review.md`, `docs/literature/literature-method-matrix.csv`, `docs/literature/claims-table.md`, `docs/MODEL_AUDIT.md`, `docs/PHASE4_REPRODUCTION_REPORT.md`, `docs/PHASE8_NONHOLDOUT_REPORT.md`, `docs/PHASE9_NONHOLDOUT_FREEZE.md`, `docs/PHASE11_FINAL_TECHNICAL_REPORT.md`, `docs/PHASE11_FINAL_HOLDOUT_REPORT.md`, `README.md`, `PROJECT_SPEC_CARS.md`, `src/graph_optimization/*.py`, `models/glpk/*.mod`, `experiments/configs/*.json`, `experiments/runs/*.csv` e os artefatos SBC ja gerados em `paper/sbc_cars_report/`.

## 0.1 Catalogo minimo de artefatos a gerar

Tabela A1 deve resumir as contribuicoes do trabalho, ligando cada contribuicao a uma evidencia local. Ela deve conter colunas para contribuicao, secao do relatorio, artefato de evidencia, tipo de evidencia e limitacao associada. O texto deve explicar que essa tabela protege o artigo contra afirmacoes soltas, porque cada contribuicao fica rastreavel.

Tabela A2 deve apresentar a linha historica do CaRS/TCRP. Ela deve incluir PCV/TSP, CaRS/TCRP inicial, algoritmo memetico de Goldbarg et al., formulacoes e linearizacoes, ILS aplicado ao CaRS, variantes de quota/passageiros/prize-collecting, trabalho SBPO 2025 e este projeto. O texto deve avaliar como a historia do problema mostra uma tensao recorrente entre formulacao, semantica de instancia e desempenho heuristico.

Tabela A3 deve listar referencias relevantes por funcao no relatorio. As categorias devem incluir problema e historia, formulacoes, trabalho base SBPO 2025, memeticos, GRASP, ILS/VNS, busca local, benchmark e reproducibilidade. A avaliacao deve enfatizar que referencias adjacentes explicam metodo, mas nao provam desempenho no benchmark local.

Tabela A4 deve apresentar a auditoria do trabalho base. Ela deve conter os defeitos C1, C2 e C3 de `docs/MODEL_AUDIT.md`, outros problemas formais, consequencia semantica e evidencia automatizada. A mini-conclusao deve declarar que o artigo final nao deve tratar o modelo impresso, a semantica corrigida e os perfis diagnosticos como objetos equivalentes.

Tabela A5 deve apresentar a notacao matematica. Ela deve conter conjuntos, indices, parametros, variaveis/representacoes, funcoes auxiliares e dominios. O texto deve descrever a tabela antes das equacoes, porque a clareza de notacao e requisito para evitar ambiguidades semelhantes as encontradas no trabalho base.

Tabela A6 deve resumir o banco de instancias. Ela deve separar instancias historicas nao Euclidianas, historicas Euclidianas, sinteticas Euclidianas, instancias com ancora exata e holdout final. A avaliacao deve explicar que a separacao impede que evidencia sintetica seja apresentada como reproducao historica.

Tabela A7 deve resumir os algoritmos avaliados. Ela deve listar memetico, GRASP+VND, ILS-blocos, ILS-regret, GVNS/RVND e demais controles usados, com inicializacao, intensificacao, diversificacao, parametros principais e papel no estudo. A mini-conclusao deve deixar claro que o memetico e comparador de reproducao local, enquanto GRASP e ILS sao propostas/adaptacoes avaliadas.

Tabela A8 deve comparar as vizinhancas de busca local. Ela deve conter `swap`, `relocate`, troca de segmento, `2-opt` e `2-opt+DP`, indicando o que altera, custo esperado, risco de inviabilidade, uso de DP e papel em cada algoritmo. O texto deve avaliar por que movimentos de rota no CaRS exigem reavaliacao de carros e segmentos.

Tabela A9 deve descrever os parametros dos algoritmos. Ela deve incluir `memetic_p50_lp1`, `grasp_rcl2_lsp1`, `ils_p2_block_default`, `phase9_ils_regret_i60_nonworsening` e controles de fase. O texto deve explicar a distincao entre parametros de reproducao, parametros de controle e parametros de candidato selecionado.

Tabela A10 deve sintetizar o design experimental. Ela deve conter trilha, conjunto de instancias, orcamentos, numero de execucoes, sementes, metricas, criterios de pareamento, status de holdout e fonte dos resultados. A avaliacao deve defender que o uso de orcamento comum de chamadas ao avaliador e mais adequado do que comparar iteracoes internas heterogeneas.

Tabela A11 deve apresentar resultados nao Euclidianos. Ela deve usar os artefatos ja existentes, especialmente tabelas de hard-budget, pairwise e holdout quando aplicavel. A mini-conclusao deve registrar o resultado primario, as excecoes por instancia e as ressalvas de nao dominancia.

Tabela A12 deve apresentar resultados Euclidianos locais. Ela deve separar Euclidiano historico nao reproduzido de Euclidiano sintetico/local, e deve evitar qualquer frase que diga que os resultados Euclidianos locais melhoram o artigo base. A mini-conclusao deve tratar essa trilha como evidencia de variante local.

Tabela A13 deve apresentar comparacoes pareadas. Ela deve incluir vitorias, derrotas, empates, delta medio e teste de sinais quando disponivel. A avaliacao deve explicar por que custo medio, vitorias por instancia e frequencia de otimo podem apontar leituras diferentes.

Figura F1 deve ser um diagrama do CaRS. Ela deve mostrar um ciclo Hamiltoniano, segmentos consecutivos por carro, pontos de retirada e devolucao, e cidades autorizadas para devolucao. O texto deve avaliar que o problema nao e apenas escolher uma rota, pois a mesma rota pode ter custos e viabilidade diferentes sob segmentacoes distintas.

Figura F2 deve ser uma linha do tempo historica do CaRS/TCRP. Ela deve posicionar a literatura direta, as formulacoes corrigidas, o trabalho SBPO 2025 e o benchmark local. A mini-conclusao deve conectar a historia com a necessidade de auditoria semantica.

Figura F3 deve ser um diagrama de perfis semanticos. Ela deve separar `paper_literal`, reparos diagnosticos, `paper_odd_returns`, `paper_single_car_allowed` e `intended_corrected`. A avaliacao deve explicar que correspondencia com valor publicado so e evidencia para o perfil que gerou aquela correspondencia.

Figura F4 deve apresentar o pipeline de dados e reproducibilidade. Ela deve mostrar instancias, parser, avaliador, DP exata, metaheuristicas, CSVs, scripts de analise, tabelas LaTeX e figuras. A mini-conclusao deve defender que o pipeline e uma contribuicao metodologica, nao apenas suporte de codigo.

Figura F5 deve explicar a DP de reotimizacao para rota fixa. Ela deve mostrar estados, transicoes, segmentos e custo de devolucao. A avaliacao deve discutir que esse componente aproxima as heuristicas de uma matheuristica leve, porque fixa a rota e resolve exatamente uma parte estrutural.

Figura F6 deve comparar visualmente GRASP, ILS e memetico. Ela deve mostrar que GRASP diversifica por construcao, ILS por perturbacao e o memetico por populacao/recombinacao. A mini-conclusao deve preparar o leitor para interpretar os resultados sem reduzir a comparacao a uma unica metrica.

Grafico G1 deve mostrar gap medio por orcamento e configuracao. Ele deve ter versoes para trilha nao Euclidiana e Euclidiana local, quando houver dados. A avaliacao deve discutir tendencias com orcamento e aproximacao entre algoritmos.

Grafico G2 deve mostrar frequencia de otimo exato por configuracao. Ele deve ser usado apenas nas instancias com ancora exata. A mini-conclusao deve contrastar configuracoes que reduzem custo medio com configuracoes que atingem otimos mais vezes.

Grafico G3 deve mostrar deltas pareados contra controles. Ele deve usar barras ou boxplots por orcamento, com direcao de melhora claramente definida. A avaliacao deve mostrar que o candidato vencedor por media pode perder em comparacao pareada em alguns cenarios.

Grafico G4 deve mostrar comportamento por classe de instancia. Ele deve agrupar por tamanho, numero de carros, tipo de matriz, disponibilidade de devolucao e origem da instancia. A mini-conclusao deve destacar que generalizacoes precisam respeitar a heterogeneidade do banco.

Pseudocodigo P1 deve apresentar a funcao de avaliacao. Pseudocodigo P2 deve apresentar a DP exata para instancias pequenas ou a reotimizacao de carros/segmentos para rota fixa. Pseudocodigos P3 a P7 devem apresentar `swap`, `relocate`, troca de segmento, `2-opt` e `2-opt+DP`. Pseudocodigos P8 a P11 devem apresentar componentes do memetico, incluindo inicializacao, selecao, cruzamento, mutacao, busca local e substituicao. Pseudocodigos P12 a P14 devem apresentar construcao GRASP, VND e GRASP+VND. Pseudocodigos P15 a P17 devem apresentar ILS, perturbacao/aceitacao e ILS-regret. Pseudocodigo P18 deve apresentar o protocolo de benchmark.

## 1. Titulo

O titulo deve ser informativo, especifico e adequado ao formato SBC. Ele deve mencionar CaRS ou Problema do Caixeiro Alugador, reproducibilidade, benchmark e metaheuristicas, porque o relatorio nao e apenas uma proposta algoritmica, mas tambem uma reconstrucao semantica com validacao experimental.

Sugestao principal: `Benchmark Reprodutivel para uma Variante do Problema do Caixeiro Alugador: Modelo, Auditoria Semantica e Metaheuristicas`. Uma alternativa mais curta pode ser `Modelo, Reproducibilidade e Metaheuristicas para uma Variante do Problema do Caixeiro Alugador`.

O paragrafo explicativo associado ao titulo, quando usado no prompt posterior, deve justificar que o foco do trabalho e duplo: auditar e formalizar a variante inspirada no artigo SBPO 2025, e avaliar familias heuristicas sob protocolo comum. A conclusao desse bloco deve evitar prometer uma reproducao fonte-a-fonte, porque o codigo, o modelo GLPK e o gerador Euclidiano historico originais nao estao disponiveis.

## 2. Abstract

O abstract deve ter um paragrafo unico, mas o prompt posterior deve construi-lo a partir de quatro movimentos argumentativos. Primeiro, deve contextualizar o CaRS como variante de roteamento que combina rota Hamiltoniana e decisoes de aluguel/devolucao de carros. Segundo, deve explicar que o trabalho reconstruiu semanticamente a variante SBPO 2025 por falta de codigo, modelo GLPK e gerador Euclidiano originais.

Terceiro, o abstract deve apresentar a metodologia de forma condensada, citando avaliador comum, DP exata para instancias pequenas, banco de instancias separado por trilhas, e comparacao entre memetico local, GRASP+VND, ILS, GVNS/RVND e ILS-regret. Esse trecho deve dizer que os algoritmos foram comparados sob orcamento comum de chamadas ao avaliador, porque esse criterio evita favorecer algoritmos com iteracoes internas mais baratas ou mais caras.

Quarto, o abstract deve apresentar o resultado principal de forma honesta. Ele deve dizer que o candidato ILS-regret congelado venceu por custo medio no holdout final nos tres orcamentos, mas tambem deve dizer que nao houve dominancia estocastica uniforme, pois ALNS e GRASP tiveram vantagens em otimos exatos ou comparacoes pareadas em cenarios especificos.

O fechamento do abstract deve afirmar a contribuicao cientifica: o projeto oferece um benchmark CaRS auditavel, semantica explicita, evidencias de reproducibilidade parcial e analise comparativa de metaheuristicas. A conclusao deve declarar a limitacao central: a trilha Euclidiana historica permanece nao reproduzida, e resultados sinteticos Euclidianos nao devem ser lidos como validacao do gerador historico.

## 3. Resumo

O resumo em portugues deve seguir a mesma logica do abstract, mas com vocabulario mais alinhado ao restante do artigo. O primeiro periodo deve apresentar o Problema do Caixeiro Alugador como uma extensao do PCV na qual rota e locacao de carros sao decisoes acopladas.

O segundo bloco deve explicar que o trabalho e inspirado por Lima et al. no SBPO 2025, embora nao use o ambiente original. Esse ponto deve aparecer cedo, porque a interpretacao correta do relatorio depende da distincao entre reproducao historica, reconstrucao local e benchmark novo.

O terceiro bloco deve sintetizar a metodologia, citando modelagem semantica, auditoria do trabalho base, banco de instancias, solver GLPK como referencia historica limitada, DP exata, metaheuristicas e holdout final. O texto deve usar conectivos causais e concessivos, como "portanto", "contudo" e "embora", para manter o carater argumentativo.

O fechamento deve destacar que o trabalho conclui que a eficacia relativa dos algoritmos depende de semantica, instancia e orcamento. A ultima frase deve preservar as ressalvas sobre nao dominancia uniforme e sobre a trilha Euclidiana, porque essas limitacoes sao parte da contribuicao cientifica.

## 4. Introducao

### 4.1 Paragrafo introdutorio da secao

O primeiro paragrafo da introducao deve apresentar o PCV como base historica e computacional do CaRS. Ele deve argumentar que o CaRS aumenta a complexidade pratica do roteamento porque adiciona carros, custos dependentes de veiculo e devolucoes condicionadas.

O segundo paragrafo deve introduzir a variante SBPO 2025. Ele deve explicar que a ausencia de base fixa, a reutilizacao de tipos de carro e a restricao de devolucao em cidades autorizadas tornam a solucao uma composicao entre rota e segmentos de locacao.

O terceiro paragrafo deve apresentar a lacuna. Ele deve dizer que o artigo base trouxe uma formulacao e um algoritmo memetico, mas que a reproducao direta e limitada pela ausencia de codigo, GLPK original, gerador Euclidiano historico e detalhes completos de pre-processamento.

O quarto paragrafo deve declarar a tese do trabalho. Ele deve afirmar que a resposta cientificamente adequada e construir uma plataforma auditavel, separar perfis semanticos, validar instancias pequenas com metodos exatos e comparar heuristicas sob um protocolo comum.

### 4.2 Objetivos da Pesquisa

O paragrafo introdutorio deve declarar o objetivo geral: formalizar, auditar e avaliar uma variante do CaRS inspirada no trabalho base. Ele deve afirmar que a pesquisa nao busca apenas obter bons resultados, mas tambem tornar claro o que esta sendo resolvido.

O primeiro paragrafo argumentativo deve listar objetivos de modelagem: separar `paper_literal`, reparos diagnosticos e `intended_corrected`; definir funcao de avaliacao; e validar microinstancias. Ele deve explicar que esses objetivos sao necessarios porque ambiguidades de formulacao podem alterar a viabilidade e o custo das solucoes.

O segundo paragrafo argumentativo deve listar objetivos computacionais: implementar avaliador, DP, solver GLPK local quando aplicavel, memetico, GRASP+VND, ILS e variantes. Ele deve justificar que esses objetivos permitem comparar familias sob uma mesma base de custo.

O paragrafo de conclusao deve transformar os objetivos em perguntas de pesquisa. As perguntas devem cobrir reproducao semantica, desempenho relativo dos metodos e sensibilidade a instancias/variacoes.

### 4.3 Metodologia da Pesquisa

O paragrafo introdutorio deve classificar a metodologia como estudo computacional reprodutivel em otimizacao combinatoria. Ele deve dizer que o trabalho combina revisao de literatura, auditoria de modelo, implementacao, validacao exata e experimentos controlados.

O primeiro paragrafo argumentativo deve descrever a etapa documental. Ela deve usar referencias bibliograficas, texto extraido do artigo base, tabelas publicadas, ledger de literatura e relatorios locais, enquanto separa evidencia de literatura de evidencia experimental local.

O segundo paragrafo argumentativo deve descrever a etapa computacional. Ela deve apresentar parser, avaliador, DP, GLPK local, scripts de benchmark, configuracoes congeladas, seeds pareadas e geracao de tabelas/figuras SBC.

O paragrafo de conclusao deve defender que a metodologia privilegia rastreabilidade sobre conveniencia. Ele deve dizer que cada resultado deve poder ser ligado a uma instancia, configuracao, semente, CSV e script.

### 4.4 Organizacao do Trabalho

O paragrafo introdutorio deve explicar que a organizacao do artigo acompanha a progressao logica da pesquisa: contexto, problema, dados, metodos, experimentos, resultados e conclusoes. Ele deve evitar apenas enumerar secoes sem explicar sua funcao.

O primeiro paragrafo argumentativo deve cobrir as secoes iniciais, explicando que a introducao, a revisao historica e o estado da arte criam o vocabulario necessario para entender a variante. Ele deve enfatizar que essas secoes precisam usar muitas referencias.

O segundo paragrafo argumentativo deve cobrir as secoes tecnicas, explicando que modelagem, base de dados, funcao de avaliacao e metodos avaliados definem o objeto experimental. Ele deve apontar que a reproducibilidade depende dessas secoes.

O paragrafo de conclusao deve apresentar as secoes finais como consequencia do protocolo. Ele deve dizer que resultados, discussoes, consideracoes finais e trabalhos futuros fecham o argumento sem extrapolar alem da evidencia.

### 4.5 Contribuicoes da Pesquisa

O paragrafo introdutorio deve declarar que as contribuicoes devem ser apresentadas como contribuicoes verificaveis, nao como promessas. Ele deve conectar cada contribuicao a um artefato local.

O primeiro paragrafo argumentativo deve discutir contribuicoes semanticas: auditoria do modelo, separacao de perfis e formulacao corrigida. Ele deve citar a Tabela A4 e a Figura F3 como artefatos centrais.

O segundo paragrafo argumentativo deve discutir contribuicoes algoritimicas e experimentais: avaliador comum, DP, memetico reproduzido localmente, GRASP+VND, ILS, ILS-regret, benchmark, holdout e analises pareadas. Ele deve citar a Tabela A1 e a Tabela A10.

O paragrafo de conclusao deve dizer que a principal contribuicao nao e apenas indicar um vencedor, mas mostrar sob quais condicoes cada afirmacao e valida. Essa conclusao deve preparar as ameacas a validade.

## 5. O Problema do Caixeiro Alugador

### 5.1 Paragrafo introdutorio da secao

O paragrafo introdutorio da secao deve apresentar o CaRS como uma familia de problemas de roteamento enriquecido. Ele deve argumentar que o problema nasce da combinacao entre uma rota do PCV e decisoes de aluguel de recursos moveis.

O segundo paragrafo da secao deve fazer a analise historica. Ele deve partir do PCV, passar pelo TCRP/CaRS inicial, mencionar algoritmos memeticos e formulacoes, e chegar as variantes recentes, inclusive a variante SBPO 2025.

O terceiro paragrafo deve destacar que o historico do CaRS mostra recorrencia de problemas de formulacao. Ele deve usar referencias de formulacoes, linearizacoes e correcoes para justificar por que uma auditoria semantica e necessaria.

O quarto paragrafo deve concluir que esta secao deve preparar o leitor para a modelagem. Ele deve dizer que, sem entender segmentos de locacao e devolucao, a funcao de custo dos algoritmos parece artificial.

### 5.2 Descricao do Problema

O paragrafo introdutorio deve definir a entrada: grafo completo dirigido, cidades, carros, custos de deslocamento por carro e taxas de devolucao. Ele deve declarar que a saida e um ciclo Hamiltoniano com atribuicao de carros a arestas e segmentacao de locacao.

O primeiro paragrafo argumentativo deve explicar a relacao entre rota e carro. Ele deve mostrar que uma mesma rota pode ter varios custos conforme os carros usados, porque segmentos consecutivos de um mesmo carro mudam pontos de retirada e devolucao.

O segundo paragrafo argumentativo deve explicar a viabilidade. Ele deve discutir cidades autorizadas para devolucao, possibilidade de reutilizacao de tipos de carro e restricoes que tornam invalida uma solucao aparentemente valida no PCV.

O paragrafo de conclusao deve afirmar que o CaRS deve ser tratado como problema conjunto de roteamento e alocacao de locacoes. Ele deve introduzir a Figura F1.

### 5.3 Variações do Problema CaRS

O paragrafo introdutorio deve explicar que o CaRS possui variantes historicas e variantes locais. Ele deve diferenciar variantes da literatura, como quota, passageiros e prize-collecting, das variacoes geradas neste projeto.

O primeiro paragrafo argumentativo deve discutir as variantes historicas com referencias. Ele deve mostrar que cada variante altera a semantica do problema e, portanto, nao pode ser comparada diretamente sem cuidados.

O segundo paragrafo argumentativo deve discutir as variacoes locais: conjuntos de devolucao, disponibilidade por cidade, assimetria de viagem, custo topologico de retorno e pressao de reuso. Ele deve explicar que essas variacoes servem para testar robustez conceitual dos algoritmos.

O paragrafo de conclusao deve dizer que as variacoes ampliam o valor cientifico do benchmark, mas nao substituem a reproducao da variante base. Ele deve orientar o leitor para separar resultado historico, resultado local e resultado de variante.

### 5.4 Estado da Arte do Problema CaRS

O paragrafo introdutorio deve posicionar o estado da arte em quatro linhas: formulacoes, algoritmos memeticos/evolutivos, ILS/VNS/hibridos e variantes. Ele deve usar intensamente `references.bib` e `docs/literature/state-of-art-review.md`.

O primeiro paragrafo argumentativo deve discutir a linha historica direta CaRS/TCRP, incluindo Goldbarg et al., formulacoes inteiras, formulacoes corrigidas, ILS e variantes. Ele deve usar a Tabela A2 e a Tabela A3.

O segundo paragrafo argumentativo deve discutir metodos adjacentes, como GRASP, VNS, ILS e computacao memetica. Ele deve deixar claro que essas referencias justificam escolhas metodologicas, mas nao provam desempenho na variante SBPO 2025.

O paragrafo de conclusao deve apontar a lacuna: a literatura sustenta a relevancia do problema e dos metodos, mas ainda exige uma plataforma local que documente semantica, dados e reproducibilidade.

### 5.5 Modelagem Matemática do Problema

O paragrafo introdutorio deve declarar que a modelagem matematica deve ser apresentada como modelagem semantica executavel, nao como simples copia do trabalho base. Ele deve dizer que a notacao sera usada para conectar solucao, avaliador e experimentos.

O primeiro paragrafo argumentativo deve apresentar conjuntos, parametros e variaveis ou estruturas de decisao. Ele deve acompanhar a Tabela A5 e explicar cada grupo de simbolos antes de exibir equacoes.

O segundo paragrafo argumentativo deve discutir o papel dos segmentos. Ele deve explicar que uma atribuicao de carro por aresta induz segmentos maximais, e que custos de devolucao devem ser cobrados por segmento real, nao por produto cartesiano entre retiradas e devolucoes.

O paragrafo de conclusao deve dizer que a modelagem formaliza a semantica usada pelo avaliador e pela DP. Ele deve preparar a subsecao sobre representacao de solucoes.

### 5.6 Representação de Soluções

O paragrafo introdutorio deve definir a representacao como par rota, vetor de carros por aresta e segmentacao induzida. Ele deve explicar que essa representacao e mais direta para heuristicas do que variaveis binarias de um MIP.

O primeiro paragrafo argumentativo deve discutir a rota. Ele deve explicar como uma permutacao de cidades gera arestas ciclicas, como o retorno ao inicio e tratado e por que movimentos de rota podem alterar varios custos.

O segundo paragrafo argumentativo deve discutir carros e segmentos. Ele deve explicar como sequencias consecutivas com o mesmo carro sao agrupadas e como pontos de retirada/devolucao surgem das mudancas de carro.

O paragrafo de conclusao deve afirmar que a representacao foi escolhida porque permite busca local eficiente e avaliacao semanticamente fiel. Ele deve introduzir pseudocodigos de avaliacao e vizinhancas.

### 5.7 Soluções através do solver GLPK

O paragrafo introdutorio deve explicar o papel do GLPK no projeto. Ele deve deixar claro que valores GLPK publicados sao referencias historicas ou incumbentes, e que o modelo GLPK original do artigo base nao esta disponivel.

O primeiro paragrafo argumentativo deve descrever os modelos locais em `models/glpk/`, distinguindo `paper_literal.mod` e `corrected_position_segment.mod`. Ele deve explicar que esses modelos servem para diagnostico e comparacao, nao para reivindicar equivalencia com o ambiente original.

O segundo paragrafo argumentativo deve discutir a reproducao parcial. Ele deve citar `docs/PHASE4_REPRODUCTION_REPORT.md`, destacando que a trilha nao Euclidiana tem apoio em ancoras exatas, enquanto a trilha Euclidiana historica permanece bloqueada pela semantica de conversao.

O paragrafo de conclusao deve afirmar que GLPK deve ser apresentado como parte da auditoria, nao como unica fonte de verdade. Ele deve encaminhar a discussao para a base de dados e para a DP exata.

## 6. Base de Dados

### 6.1 Paragrafo introdutorio da secao

O paragrafo introdutorio deve explicar que a base de dados e componente cientifico central do projeto. Ele deve argumentar que, em CaRS, a interpretacao dos arquivos de instancia afeta diretamente os custos e a validade dos resultados.

O segundo paragrafo deve apresentar as fontes: instancias historicas, arquivos recuperados, instancias sinteticas Euclidianas, manifestos, CSVs de resultados e splits de benchmark. Ele deve mencionar que a reproducibilidade depende da preservacao de checksums, nomes e manifests.

O terceiro paragrafo deve explicar as classes principais: nao Euclidianas, Euclidianas historicas, Euclidianas sinteticas e holdout final. Ele deve dizer que essas classes nao podem ser misturadas em uma mesma inferencia sem ressalvas.

O quarto paragrafo deve concluir que a secao deve funcionar como ponte entre problema formal e experimento computacional. Ela deve introduzir a Tabela A6 e a Figura F4.

### 6.2 Descrição da Base de Dados

O paragrafo introdutorio deve apresentar a estrutura dos arquivos `.car`, manifests e tabelas processadas. Ele deve dizer que a descricao deve permitir que outro pesquisador entenda como cada linha experimental foi produzida.

O primeiro paragrafo argumentativo deve explicar campos de instancia: numero de cidades, numero de carros, matriz de custos, taxas de retorno, coordenadas quando aplicaveis e conjunto de cidades de devolucao. Ele deve relacionar esses campos a funcao de avaliacao.

O segundo paragrafo argumentativo deve discutir dados derivados: tabelas publicadas extraidas, instancias sinteticas, ancoras exatas e splits. Ele deve explicar que dados derivados precisam carregar rotulo de evidencia.

O paragrafo de conclusao deve afirmar que a base e heterogenea por construcao, e que essa heterogeneidade justifica analises separadas por trilha e classe.

### 6.3 O Banco de Instâncias

O paragrafo introdutorio deve definir o banco de instancias como o conjunto organizado usado no benchmark. Ele deve mencionar as 58 instancias historicas quando aplicavel, com separacao entre 29 nao Euclidianas e 29 Euclidianas.

O primeiro paragrafo argumentativo deve descrever os manifests e a rastreabilidade. Ele deve citar `data/manifests/`, `experiments/configs/` e `experiments/runs/` quando esses arquivos forem usados no relatorio final.

O segundo paragrafo argumentativo deve discutir ancoras exatas. Ele deve explicar que ancoras locais sao disponiveis apenas em subconjuntos e que resultados de otimalidade nao devem ser extrapolados para instancias sem prova exata.

O paragrafo de conclusao deve dizer que o banco de instancias sustenta tanto reproducao parcial quanto avaliacao local. Ele deve preparar as subsecoes de instancias nao Euclidianas e Euclidianas.

### 6.4 Instâncias Não-Euclidianas

O paragrafo introdutorio deve definir a trilha nao Euclidiana como primaria para validacao historica local, porque usa matrizes explicitas que reduzem ambiguidade de conversao. Ele deve citar os relatorios de reproducao.

O primeiro paragrafo argumentativo deve explicar por que essa trilha e mais confiavel para comparar com valores historicos. Ele deve mencionar que os custos estao explicitamente nos arquivos e, portanto, ha menos dependencia de gerador externo.

O segundo paragrafo argumentativo deve discutir ancoras exatas e resultados de reproducao. Ele deve separar linhas DP-feasible, linhas com valores publicados e linhas usadas apenas em benchmark heuristico.

O paragrafo de conclusao deve declarar que a trilha nao Euclidiana e a base mais forte para afirmacoes sobre semantica corrigida e desempenho dos algoritmos.

### 6.5 Instâncias Euclidianas

O paragrafo introdutorio deve explicar que a trilha Euclidiana deve ser tratada com cautela. Ele deve dizer que a conversao historica EUC_2D/VECTOR ou multiplicadores por aresta nao foram recuperados de forma suficiente.

O primeiro paragrafo argumentativo deve discutir a nao reproducao historica. Ele deve usar `docs/SD12_EUCLIDEAN_RESOLUTION.md`, `docs/PHASE11_FINAL_TECHNICAL_REPORT.md` e a claims table para evitar frases indevidas.

O segundo paragrafo argumentativo deve discutir as instancias Euclidianas sinteticas. Ele deve explicar que elas sao uteis para avaliar comportamento local e holdout, mas nao provam que o artigo base foi reproduzido na trilha Euclidiana.

O paragrafo de conclusao deve afirmar que qualquer resultado Euclidiano deve ser rotulado como evidencia local/sintetica quando for o caso. A frase proibida e "os resultados Euclidianos do projeto melhoram os do artigo base".

## 7. Formulação matemática

### 7.1 Paragrafo introdutorio da secao

O paragrafo introdutorio deve apresentar a formulacao matematica como consolidacao da semantica usada pelo projeto. Ele deve conectar os elementos do problema, a representacao computacional e a funcao de avaliacao.

O segundo paragrafo deve explicar por que a formulacao do relatorio nao deve reproduzir acriticamente o modelo impresso do trabalho base. Ele deve mencionar os defeitos de pareamento cartesiano, restricao de devolucao ausente e exclusao de ciclo com um unico carro.

O terceiro paragrafo deve apresentar o nivel da formulacao escolhida. Se for uma formulacao por segmentos, ela deve deixar claro como segmentos sao definidos; se for uma formulacao por avaliador, ela deve explicar como a funcao computacional corresponde a equacoes.

O quarto paragrafo deve concluir que a formulacao e instrumento de clareza e auditoria. Ele deve preparar a funcao de avaliacao.

### 7.2 Função de Avaliação

O paragrafo introdutorio deve definir a funcao de avaliacao como o mecanismo que transforma uma solucao representada em custo ou inviabilidade. Ele deve mencionar que todos os algoritmos avaliados precisam usar a mesma funcao.

O primeiro paragrafo argumentativo deve decompor o custo em custo de deslocamento e custo de devolucao/locacao por segmento. Ele deve explicar que o custo de deslocamento depende de aresta e carro, enquanto o custo de devolucao depende de inicio, fim e carro do segmento.

O segundo paragrafo argumentativo deve discutir tratamento de inviabilidade. Ele deve explicar como cidades de devolucao nao autorizadas, self-arcs, rotas incompletas, segmentos invalidos ou dados faltantes devem ser rejeitados ou penalizados.

O paragrafo de conclusao deve afirmar que a funcao de avaliacao e a unidade comum do benchmark. Ele deve introduzir o Pseudocodigo P1 e explicar que o orcamento por chamadas ao avaliador deriva dessa centralidade.

## 8. Métodos Avaliados

### 8.1 Paragrafo introdutorio da secao

O paragrafo introdutorio deve apresentar os metodos avaliados como familias com papeis diferentes: memetico como reproducao local do trabalho base, GRASP+VND como proposta construtiva multi-start, ILS como proposta de perturbacao iterada, e variantes como controles ou extensoes. Ele deve citar a Tabela A7 e a Figura F6.

O segundo paragrafo deve explicar que todos os metodos compartilham avaliador, representacao e, quando aplicavel, reotimizacao de carros/segmentos por DP. Essa uniformidade deve ser defendida como condicao de comparabilidade.

O terceiro paragrafo deve discutir intensificacao e diversificacao. Ele deve mostrar que GRASP diversifica por construcao, ILS por perturbacao e memetico por populacao, enquanto VND/RVND e busca local funcionam como intensificacao.

O quarto paragrafo deve concluir que a secao nao deve ainda apresentar resultados. Ela deve explicar mecanismos e parametros, deixando desempenho para a secao experimental.

### 8.2 Vizinhanças de Busca Local

O paragrafo introdutorio deve explicar que as vizinhancas sao componentes compartilhados, porque aparecem no VND, no ILS e na busca local incorporada ao memetico. Ele deve introduzir a Tabela A8.

O primeiro paragrafo argumentativo deve discutir movimentos de rota. Ele deve explicar que `swap`, `relocate` e `2-opt` alteram a ordem de visita e, por consequencia, a sequencia de arestas e a segmentacao de carros.

O segundo paragrafo argumentativo deve discutir movimentos de segmento. Ele deve explicar que troca de segmento e `2-opt+DP` incorporam conhecimento especifico do CaRS, porque tentam melhorar a combinacao rota-carro em vez de tratar carros como detalhe posterior.

O paragrafo de conclusao deve afirmar que vizinhancas devem ser apresentadas antes dos algoritmos, pois elas formam o vocabulario operacional dos metodos. Esta subsecao deve incluir pseudocodigos P3 a P7 ou, no minimo, referenciar cada um em suas subsubsecoes.

#### 8.2.1 Swap

O paragrafo introdutorio deve definir `swap` como a troca de posicao entre duas cidades na rota. Ele deve explicar que o movimento e simples, mas pode alterar quatro ou mais arestas no ciclo.

O primeiro paragrafo argumentativo deve discutir custo e viabilidade. Ele deve mostrar que, no CaRS, trocar duas cidades pode mudar os segmentos de carro e pode exigir reavaliacao completa ou delta cuidadosamente implementado.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P3. O texto deve descrever entrada, geracao de pares, avaliacao, criterio de aceitacao e atualizacao da melhor solucao.

O paragrafo de conclusao deve dizer que `swap` e uma vizinhanca basica de exploracao local, util como controle e como parte de VND, embora raramente capture sozinho toda a estrutura de locacao.

#### 8.2.2 Relocate

O paragrafo introdutorio deve definir `relocate` como remocao de uma cidade de uma posicao e reinsercao em outra. Ele deve explicar que esse movimento muda a vizinhanca local da cidade deslocada e dos pontos de corte.

O primeiro paragrafo argumentativo deve discutir por que `relocate` pode ser mais expressivo que `swap`. Ele permite deslocar blocos logicos da rota de forma indireta e pode corrigir posicionamentos ruins gerados na construcao.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P4. Ele deve descrever loops de origem/destino, reconstrucao da rota, avaliacao comum e regra de primeira ou melhor melhoria.

O paragrafo de conclusao deve afirmar que `relocate` funciona como mecanismo de ajuste fino de rota, mas sua eficacia depende da reavaliacao correta dos segmentos de locacao.

#### 8.2.3 Troca de Segmento

O paragrafo introdutorio deve definir troca de segmento como movimento que altera blocos associados a uso de carros ou intervalos consecutivos da rota. Ele deve deixar claro que esse movimento e mais especifico do CaRS do que `swap`.

O primeiro paragrafo argumentativo deve discutir o ganho esperado. Ele deve explicar que, quando custos de retorno dominam parte da solucao, modificar segmentos pode reduzir devolucoes caras sem destruir toda a rota.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P5. Ele deve mostrar como selecionar segmentos, trocar ou reinserir blocos, verificar devolucao permitida e reavaliar a solucao.

O paragrafo de conclusao deve afirmar que movimentos de segmento sao importantes porque reconhecem que a decisao de carro nao e consequencia passiva da rota.

#### 8.2.4 2-Opt

O paragrafo introdutorio deve definir `2-opt` como remocao de duas arestas e reversao de uma subrota. Ele deve citar a origem classica do movimento em TSP quando a referencia for usada.

O primeiro paragrafo argumentativo deve discutir a adaptacao ao CaRS. Ele deve explicar que a reversao muda direcao de arcos em uma instancia dirigida e pode alterar custos por carro, entao o movimento precisa respeitar a semantica do grafo.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P6. Ele deve descrever escolha de cortes, reversao, reconstrucao da solucao e avaliacao.

O paragrafo de conclusao deve dizer que `2-opt` e forte para reorganizar rotas, mas exige cuidado adicional no CaRS porque segmentos e custos dirigidos podem mudar substancialmente.

#### 8.2.5 2-Opt+DP

O paragrafo introdutorio deve definir `2-opt+DP` como movimento composto em que a rota alterada por `2-opt` e seguida de reotimizacao exata de carros/segmentos para a rota fixa. Ele deve destacar que esse e um movimento matheuristico local.

O primeiro paragrafo argumentativo deve explicar a vantagem. Ele permite avaliar a melhor segmentacao para uma rota candidata, de modo que o movimento nao seja penalizado por uma atribuicao de carros herdada inadequadamente.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P7. Ele deve mostrar a sequencia: gerar rota por `2-opt`, chamar DP de rota fixa, comparar custo, aceitar ou rejeitar.

O paragrafo de conclusao deve afirmar que `2-opt+DP` representa a integracao mais clara entre busca local e otimizacao exata parcial, embora tenha custo computacional maior e precise ser contabilizado no budget.

### 8.3 Algoritmo Memético

O paragrafo introdutorio deve declarar que o algoritmo memetico neste projeto e uma tentativa de reproducao local do algoritmo proposto no artigo base. Ele nao deve ser apresentado como contribuicao original equivalente ao codigo dos autores.

O primeiro paragrafo argumentativo deve explicar a natureza memetica. Ele deve dizer que o metodo combina populacao, selecao, recombinacao, mutacao e busca local, e que essa combinacao e coerente com a literatura de computacao memetica.

O segundo paragrafo argumentativo deve discutir o papel experimental. Ele deve funcionar como baseline historicamente motivado, porque o artigo base usa um memetico; porem, sua equivalencia e limitada pela ausencia de codigo original, parametros completos e possiveis ambiguidades semanticas.

O paragrafo de conclusao deve afirmar que a secao deve separar fielmente tres objetos: o algoritmo descrito no artigo, a reproducao implementada localmente e os controles usados nos benchmarks.

#### 8.3.1 Motivação

O paragrafo introdutorio deve explicar por que o memetico e relevante para CaRS. Ele deve argumentar que populacoes exploram diversidade de rotas e que busca local intensifica individuos promissores.

O primeiro paragrafo argumentativo deve conectar o memetico ao trabalho base. Ele deve dizer que, como o artigo SBPO 2025 propoe um algoritmo memetico, qualquer avaliacao honesta de novas heuristicas deve incluir uma reproducao local dessa familia.

O segundo paragrafo argumentativo deve conectar o memetico a literatura geral. Ele deve usar referencias sobre computacao memetica para explicar o equilibrio entre exploracao populacional e refinamento local.

O paragrafo de conclusao deve afirmar que a motivacao do memetico e comparativa e reprodutiva, nao propositiva no mesmo sentido que GRASP+VND e ILS.

#### 8.3.2 Reprodução do Trabalho Base

O paragrafo introdutorio deve declarar explicitamente que se trata de uma tentativa de reproducao. Ele deve usar termos como "reproducao local", "aproximacao implementada" ou "comparador memetico local".

O primeiro paragrafo argumentativo deve listar os elementos que puderam ser reproduzidos a partir do artigo: estrutura geral, populacao, operadores, busca local e parametros quando disponiveis. Ele deve citar o artigo base e os arquivos locais.

O segundo paragrafo argumentativo deve listar os elementos que nao puderam ser reproduzidos exatamente: codigo original, gerador Euclidiano, modelo GLPK original, detalhes de desempate, possiveis parametros omitidos e linguagem legada no pseudocodigo.

O paragrafo de conclusao deve afirmar que os resultados do memetico representam a implementacao local sob semantica corrigida, nao a execucao original dos autores.

#### 8.3.3 Componentes

O paragrafo introdutorio deve apresentar os componentes do memetico: representacao, populacao inicial, avaliacao, selecao, cruzamento, mutacao, busca local e substituicao.

O primeiro paragrafo argumentativo deve explicar o fluxo populacional. Ele deve dizer que individuos sao avaliados por uma funcao comum e que operadores geneticos precisam manter ou reconstruir viabilidade.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P8. Ele deve descrever o ciclo de geracoes, incluindo avaliacao, selecao de pais, geracao de descendentes, melhoria local e atualizacao da populacao.

O paragrafo de conclusao deve afirmar que a qualidade do memetico depende tanto da diversidade populacional quanto da intensidade da busca local incorporada.

#### 8.3.4 Geração da População Inicial

O paragrafo introdutorio deve explicar como individuos iniciais sao criados. Ele deve distinguir inicializacao aleatoria, gulosa ou hibrida, conforme a implementacao local.

O primeiro paragrafo argumentativo deve discutir diversidade. Ele deve dizer que populacoes muito homogeneas reduzem o valor do cruzamento, enquanto populacoes muito aleatorias podem exigir busca local excessiva.

O segundo paragrafo argumentativo deve apresentar pseudocodigo especifico ou trecho do P8 para inicializacao. Ele deve indicar como cada individuo e avaliado e como inviabilidades sao tratadas.

O paragrafo de conclusao deve afirmar que a geracao inicial condiciona o desempenho, mas nao deve ser usada para criar vantagem indevida sobre GRASP e ILS.

#### 8.3.5 Operador de seleção

O paragrafo introdutorio deve definir como pais sao escolhidos. Ele deve informar se ha torneio, roleta, elitismo ou outra regra local.

O primeiro paragrafo argumentativo deve discutir pressao seletiva. Ele deve explicar que pressao alta acelera intensificacao, mas pode reduzir diversidade; pressao baixa preserva diversidade, mas pode atrasar convergencia.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P9. Ele deve mostrar entradas, criterio de ranking/custo, sorteio ou comparacao e saida dos pais.

O paragrafo de conclusao deve afirmar que selecao e componente critico para comparar o memetico, porque controla o equilibrio entre diversidade e qualidade.

#### 8.3.6 Operador de Cruzamento

O paragrafo introdutorio deve definir o cruzamento como recombinacao de duas solucoes. Ele deve explicar que rotas Hamiltonianas exigem operadores que evitem cidades duplicadas ou ausentes.

O primeiro paragrafo argumentativo deve discutir reconstrucao de viabilidade. Ele deve explicar que, alem da rota, o descendente precisa receber ou reconstruir atribuicao de carros e segmentos.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P10. Ele deve mostrar como partes dos pais sao preservadas, como faltantes sao preenchidos e como a avaliacao comum e aplicada.

O paragrafo de conclusao deve afirmar que o cruzamento deve ser descrito como operador de reproducao local, especialmente se houver diferencas em relacao ao artigo base.

#### 8.3.7 Operador de Mutação

O paragrafo introdutorio deve definir mutacao como alteracao aleatoria ou controlada de um descendente. Ele deve listar movimentos possiveis, como troca, insercao, inversao ou mudanca de segmento.

O primeiro paragrafo argumentativo deve discutir diversificacao. Ele deve explicar que a mutacao evita convergencia prematura, mas tambem pode desfazer bons blocos se for muito intensa.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P11. Ele deve mostrar probabilidade de mutacao, escolha de movimento, reparo de viabilidade e avaliacao.

O paragrafo de conclusao deve afirmar que mutacao e operador de escape, e que seu efeito deve ser distinguido do efeito da busca local.

#### 8.3.8 Busca Local Incorporada

O paragrafo introdutorio deve explicar que a busca local incorporada e o elemento que torna o algoritmo memetico, e nao apenas genetico. Ele deve indicar quando ela e aplicada.

O primeiro paragrafo argumentativo deve discutir custo computacional. Ele deve explicar que aplicar busca local em todos os individuos melhora intensificacao, mas consome budget e pode tornar comparacoes injustas se nao houver contabilizacao.

O segundo paragrafo argumentativo deve relacionar a busca local incorporada as vizinhancas da secao 8.2. Ele deve indicar se ha passes limitados, VND, primeira melhoria ou melhor melhoria.

O paragrafo de conclusao deve afirmar que a busca local deve ser descrita com precisao porque ela pode explicar grande parte do desempenho do memetico.

#### 8.3.9 Substituição, elitismo e controle populacional

O paragrafo introdutorio deve explicar como a populacao da geracao seguinte e formada. Ele deve definir elitismo, substituicao de piores individuos e controle de tamanho populacional.

O primeiro paragrafo argumentativo deve discutir preservacao de boas solucoes. Ele deve explicar que elitismo reduz risco de perder a melhor solucao, mas pode acelerar convergencia prematura.

O segundo paragrafo argumentativo deve discutir diversidade populacional. Ele deve explicar se ha remocao de duplicatas, renovacao aleatoria ou algum controle de similaridade.

O paragrafo de conclusao deve afirmar que substituicao e elitismo devem ser relatados porque afetam diretamente robustez e variancia dos resultados.

#### 8.3.10 Parâmetros adotados

O paragrafo introdutorio deve listar parametros principais: tamanho da populacao, numero de geracoes ou iteracoes, taxa de cruzamento, taxa de mutacao, passes de busca local e seeds.

O primeiro paragrafo argumentativo deve distinguir parametros vindos do artigo, parametros inferidos e parametros definidos localmente. Ele deve usar a Tabela A9.

O segundo paragrafo argumentativo deve explicar o controle `memetic_p50_lp1` e quaisquer outros perfis usados em fases anteriores. Ele deve dizer em quais experimentos cada configuracao aparece.

O paragrafo de conclusao deve afirmar que parametros devem ser apresentados como parte da reproducibilidade, nao como ajuste pos-hoc.

#### 8.3.11 Adaptações e Diferenças de Reprodução

O paragrafo introdutorio deve declarar que esta e uma subsecao obrigatoria. Ela deve existir para impedir que o leitor confunda a reproducao local com a implementacao original.

O primeiro paragrafo argumentativo deve discutir diferencas semanticas. Ele deve mencionar modelo impresso, restricoes omitidas, reutilizacao de carros, devolucoes e perfis `paper_literal`/`intended_corrected`.

O segundo paragrafo argumentativo deve discutir diferencas computacionais. Ele deve mencionar ausencia de codigo original, GLPK original, gerador Euclidiano, detalhes de desempate e eventuais reducoes de budget.

O paragrafo de conclusao deve afirmar que essas diferencas nao invalidam o memetico como comparador local, mas limitam qualquer afirmacao de reproducao exata.

### 8.4 GRASP + VND Proposto

O paragrafo introdutorio deve definir GRASP+VND como proposta construtiva multi-start do projeto. Ele deve explicar que o metodo constrói solucoes por lista restrita de candidatos e aplica VND para intensificacao.

O primeiro paragrafo argumentativo deve discutir a relacao com CaRS. Ele deve dizer que a construcao gulosa-randomizada pode incorporar custos de rota e efeitos de locacao, enquanto a VND explora vizinhancas de rota e segmento.

O segundo paragrafo argumentativo deve discutir o papel experimental. Ele deve mencionar `grasp_rcl2_lsp1` como controle historico/deterministico local e variantes com RCL, iteracoes e VND adaptativo.

O paragrafo de conclusao deve afirmar que GRASP+VND e especialmente relevante como comparador de construcao forte e como contraste ao ILS, que diversifica por perturbacao.

#### 8.4.1 Motivação

O paragrafo introdutorio deve explicar por que GRASP faz sentido para CaRS. Ele deve dizer que o espaco de solucoes e grande e que construcoes deterministicas podem prender o algoritmo em padroes ruins.

O primeiro paragrafo argumentativo deve discutir diversificacao por multi-start. Ele deve explicar que varias construcoes independentes permitem explorar regioes diferentes do espaco.

O segundo paragrafo argumentativo deve discutir intensificacao por VND. Ele deve explicar que a melhoria local aproveita estrutura de vizinhancas e corrige escolhas miopes da construcao.

O paragrafo de conclusao deve afirmar que a motivacao do GRASP+VND e combinar aleatoriedade controlada e busca local sistematica.

#### 8.4.2 Construção gulosa-randomizada

O paragrafo introdutorio deve definir a construcao como processo incremental que escolhe cidades ou transicoes entre candidatos promissores. Ele deve mencionar que a escolha nao e puramente aleatoria.

O primeiro paragrafo argumentativo deve discutir criterios gulosos. Ele deve explicar que custo de deslocamento, disponibilidade de carros, devolucao e potencial de segmento podem entrar no score.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P12. Ele deve mostrar inicializacao, montagem da lista de candidatos, amostragem, extensao da rota e avaliacao/reotimizacao.

O paragrafo de conclusao deve afirmar que a construcao e o principal ponto de diversificacao do GRASP.

#### 8.4.3 Lista Restrita de Candidatos

O paragrafo introdutorio deve definir LRC/RCL e `rcl_size`. Ele deve explicar que a RCL limita a aleatoriedade a escolhas boas.

O primeiro paragrafo argumentativo deve discutir o equilibrio entre qualidade e diversidade. Ele deve dizer que RCL pequena aproxima comportamento guloso, enquanto RCL grande aumenta exploracao e variancia.

O segundo paragrafo argumentativo deve discutir configuracoes locais, como `grasp_rcl2_lsp1` e variantes com RCL maior. Ele deve ligar esses parametros a Tabela A9.

O paragrafo de conclusao deve afirmar que a RCL e parametro central para interpretar o comportamento do GRASP nos resultados.

#### 8.4.4 Reotimização de Carros/Segmentos

O paragrafo introdutorio deve explicar que, apos construir ou modificar uma rota, o projeto pode reotimizar carros/segmentos por DP de rota fixa. Ele deve ligar essa ideia a Figura F5.

O primeiro paragrafo argumentativo deve discutir por que isso e necessario. Ele deve explicar que uma boa rota pode parecer ruim se carregada com uma segmentacao inadequada.

O segundo paragrafo argumentativo deve discutir custo e budget. Ele deve explicar que chamadas de DP e estados de DP precisam ser contabilizados separadamente, conforme os relatorios de fase.

O paragrafo de conclusao deve afirmar que a reotimizacao faz do GRASP+VND uma heuristica hibrida com componente exato local.

#### 8.4.5 Busca Local por VND

O paragrafo introdutorio deve definir VND como exploracao sequencial de vizinhancas. Ele deve explicar que o algoritmo troca de vizinhanca conforme melhora ou estagna.

O primeiro paragrafo argumentativo deve discutir ordem de vizinhancas. Ele deve apresentar ordem fixa, randomizada, adaptativa e scored quando usadas como variantes.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P13 e o Pseudocodigo P14. O texto deve mostrar como VND e GRASP+VND se encaixam.

O paragrafo de conclusao deve afirmar que VND e o principal mecanismo de intensificacao do GRASP proposto.

#### 8.4.6 Variantes Consideradas

O paragrafo introdutorio deve listar variantes GRASP consideradas: construcao default, car-aware, pickup-lookahead, segment-boundary, VND randomizado, VND adaptativo e VND scored, conforme aplicavel.

O primeiro paragrafo argumentativo deve discutir variantes de construcao. Ele deve explicar que perfis car-aware tentam antecipar efeitos de locacao, enquanto perfis simples servem como controle.

O segundo paragrafo argumentativo deve discutir variantes de ordem de vizinhanca. Ele deve explicar por que adaptacao de ordem pode ajudar ou nao, e deve preservar evidencias negativas ou mistas.

O paragrafo de conclusao deve afirmar que nem toda variante testada vira baseline, e que o relatorio deve distinguir exploracao, controle e candidato final.

### 8.5 ILS Proposto

O paragrafo introdutorio deve definir ILS como busca baseada em otimos locais, perturbacao e criterio de aceitacao. Ele deve dizer que a proposta explora o fato de que boas solucoes CaRS podem ser melhoradas por alteracoes estruturadas.

O primeiro paragrafo argumentativo deve discutir o ciclo central: inicializar, aplicar busca local, perturbar, reotimizar, aceitar ou rejeitar. Ele deve conectar essa logica ao Pseudocodigo P15.

O segundo paragrafo argumentativo deve discutir as familias locais: ILS-blocos, ILS-regret, ALNS route-block regret, perfis GVNS/RVND e aceitações diferentes. Ele deve mencionar que `phase9_ils_regret_i60_nonworsening` foi o candidato congelado.

O paragrafo de conclusao deve afirmar que ILS e o principal candidato final do projeto, mas que seus resultados devem ser apresentados com ressalvas de nao dominancia uniforme.

#### 8.5.1 Motivação

O paragrafo introdutorio deve explicar por que ILS e adequado para CaRS. Ele deve dizer que uma solucao localmente boa pode precisar de perturbacao para escapar de escolhas ruins de rota e segmento.

O primeiro paragrafo argumentativo deve discutir diversificacao por perturbacao. Ele deve comparar com GRASP, que diversifica por reconstrucao, e mostrar que ILS tenta preservar partes boas da solucao.

O segundo paragrafo argumentativo deve conectar ILS a literatura de CaRS e ILS geral. Ele deve citar Dias et al. e Lourenco et al. quando o texto final usar referencias.

O paragrafo de conclusao deve afirmar que a motivacao do ILS esta em combinar memoria de solucao boa com exploracao controlada.

#### 8.5.2 Geração da solução inicial

O paragrafo introdutorio deve explicar as alternativas de inicializacao: aleatoria, gulosa-randomizada e car-aware. Ele deve citar `:greedy:2` quando discutir configuracoes locais.

O primeiro paragrafo argumentativo deve avaliar a inicializacao aleatoria. Ele deve mencionar que evidencias locais indicaram fraqueza de ILS random-start improvement-only, quando isso for discutido.

O segundo paragrafo argumentativo deve avaliar a inicializacao gulosa-randomizada. Ele deve explicar que ela oferece ponto de partida mais estruturado e ajuda o ILS a competir com GRASP.

O paragrafo de conclusao deve afirmar que a inicializacao e determinante para que ILS nao desperdice budget em regioes pobres do espaco.

#### 8.5.3 Busca Local Inicial

O paragrafo introdutorio deve definir busca local inicial como a primeira intensificacao antes de qualquer perturbacao. Ele deve dizer que ela transforma a solucao inicial em otimo local.

O primeiro paragrafo argumentativo deve discutir vizinhancas usadas. Ele deve conectar a subsecao 8.2 com perfis `default`, `route_dp`, `phase6_route_segment_dp` e RVND/GVNS.

O segundo paragrafo argumentativo deve discutir custo. Ele deve explicar que uma busca local inicial mais forte pode melhorar qualidade, mas consome chamadas ao avaliador e DP.

O paragrafo de conclusao deve afirmar que busca local inicial define a base de comparacao para as perturbacoes seguintes.

#### 8.5.4 Perturbação da Solução

O paragrafo introdutorio deve definir perturbacao como modificacao controlada aplicada a uma solucao localmente otima. Ele deve listar default, `block_reinsert`, `alns_route_block_regret` e variantes relacionadas.

O primeiro paragrafo argumentativo deve discutir perturbacoes por blocos. Ele deve explicar que reinserir blocos preserva partes da rota e altera estrutura suficiente para escapar de otimos locais.

O segundo paragrafo argumentativo deve apresentar o Pseudocodigo P16 ou P17 para perturbacao regret. Ele deve mostrar remocao, reconstrucao, criterio de arrependimento e chamada de busca local.

O paragrafo de conclusao deve afirmar que a perturbacao e o componente que mais diferencia ILS-blocos e ILS-regret.

#### 8.5.5 Reotimização Após Perturbação

O paragrafo introdutorio deve explicar que a solucao perturbada precisa ser reotimizada antes de ser comparada. Ele deve dizer que isso evita aceitar ou rejeitar solucoes ainda nao refinadas.

O primeiro paragrafo argumentativo deve discutir reotimizacao por busca local. Ele deve explicar como VND/RVND restaura qualidade apos a perturbacao.

O segundo paragrafo argumentativo deve discutir reotimizacao de carros/segmentos por DP quando ativada. Ele deve explicar que isso permite avaliar a rota perturbada em sua melhor atribuicao de locacao.

O paragrafo de conclusao deve afirmar que perturbacao sem reotimizacao seria apenas ruido, enquanto perturbacao seguida de busca local cria um novo otimo local comparavel.

#### 8.5.6 Critério de aceitação

O paragrafo introdutorio deve definir criterio de aceitacao como regra que decide se o novo otimo local substitui o atual. Ele deve listar melhoria, nao piora, sempre aceitar, threshold e annealed.

O primeiro paragrafo argumentativo deve discutir trade-offs. Ele deve explicar que aceitar apenas melhorias e conservador, aceitar nao piora pode ampliar exploracao sem degradar custo, e aceitar sempre pode ser destrutivo.

O segundo paragrafo argumentativo deve relacionar evidencias locais. Ele deve mencionar que `always` teve evidencia negativa, `non_worsening` teve papel importante, e o candidato final usa aceitacao `non_worsening`.

O paragrafo de conclusao deve afirmar que criterio de aceitacao deve ser relatado como parte central do algoritmo, nao como detalhe de implementacao.

#### 8.5.7 Perfis de Vizinhança

O paragrafo introdutorio deve definir perfis de vizinhanca como combinacoes predefinidas de movimentos e ordem de exploracao. Ele deve listar `default`, `route_dp`, `phase6_route_segment_dp`, `gvns_route_segment_order` e RVND/VNS source-mapped quando usados.

O primeiro paragrafo argumentativo deve discutir perfis deterministas e RVND. Ele deve explicar que ordem fixa facilita reproducibilidade, enquanto RVND aumenta diversificacao por ordem de vizinhanca.

O segundo paragrafo argumentativo deve discutir perfis com DP. Ele deve explicar que eles tentam fortalecer intensificacao ao resolver subproblemas de carros/segmentos para rotas candidatas.

O paragrafo de conclusao deve afirmar que perfis de vizinhanca sao uma forma de controlar intensidade e custo da busca local.

#### 8.5.8 Variantes Consideradas

O paragrafo introdutorio deve listar variantes ILS consideradas: random-start, greedy-start, route-DP, ILS-blocos, threshold, annealed, ALNS light, ALNS fixed-pair, adaptive ALNS, ILS-regret e GVNS/RVND.

O primeiro paragrafo argumentativo deve classificar variantes por objetivo. Ele deve separar variantes de inicializacao, intensificacao, perturbacao, aceitacao e adaptacao.

O segundo paragrafo argumentativo deve explicar a selecao final. Ele deve dizer que `phase9_ils_regret_i60_nonworsening` foi congelado por regra nao-holdout e depois validado no holdout final por custo medio, mas com ressalvas.

O paragrafo de conclusao deve afirmar que o relatorio deve mostrar tambem variantes que nao venceram, porque evidencias negativas e mistas sustentam a maturidade experimental.

### 8.6 Comparação Conceitual entre Métodos

O paragrafo introdutorio deve dizer que esta subsecao compara mecanismos, nao resultados. Ela deve preparar a leitura da secao experimental.

O primeiro paragrafo argumentativo deve comparar fontes de diversificacao: populacao no memetico, multi-start no GRASP e perturbacao no ILS. Ele deve usar a Figura F6.

O segundo paragrafo argumentativo deve comparar intensificacao: busca local incorporada no memetico, VND no GRASP e VND/RVND apos perturbacao no ILS. Ele deve explicar que a DP de rota fixa aparece como componente transversal.

O paragrafo de conclusao deve afirmar que nao se deve esperar dominancia universal, porque cada metodo explora o espaco de solucoes de forma diferente e responde de modo distinto a orcamento e tipo de instancia.

## 9. Experimentos Computacionais

### 9.1 Paragrafo introdutorio da secao

O paragrafo introdutorio deve explicar que os experimentos verificam empiricamente as hipoteses do trabalho. Ele deve conectar objetivos, metodos avaliados e metricas.

O segundo paragrafo deve apresentar a filosofia do benchmark. Ele deve defender o uso de orcamento comum por chamadas ao avaliador, seeds pareadas, separacao de trilhas e holdout final.

O terceiro paragrafo deve listar metricas: custo medio, gap ao exato quando disponivel, frequencia de otimo, comparacoes pareadas, teste de sinais, tempo, chamadas de DP e falhas/erros.

O quarto paragrafo deve concluir que a secao experimental deve ser lida como evidencia controlada, nao como prova de superioridade universal.

### 9.2 Design de Benchmark

O paragrafo introdutorio deve apresentar o design como protocolo predefinido. Ele deve mencionar `experiments/configs/`, `experiments/protocols/` e `experiments/runs/`.

O primeiro paragrafo argumentativo deve discutir instancias e splits. Ele deve separar treino/validacao, nao-holdout, holdout final e trilhas Euclidiana/nao Euclidiana.

O segundo paragrafo argumentativo deve discutir execucoes. Ele deve incluir budgets 600/1200/2400 quando aplicavel, 30 seeds pareadas no holdout final, configuracoes congeladas e status de erro zero quando essa informacao for usada.

O paragrafo de conclusao deve afirmar que o design minimiza risco de ajuste pos-hoc, porque o holdout foi executado uma unica vez apos autorizacao e congelamento.

### 9.3 Resultados

O paragrafo introdutorio deve explicar como os resultados serao apresentados. Ele deve dizer que primeiro serao discutidas as trilhas principais, depois comparacoes pareadas e, por fim, sintese interpretativa.

O primeiro paragrafo argumentativo deve apresentar o resultado primario do holdout. Ele deve dizer que o candidato `phase9_ils_regret_i60_nonworsening` ficou em primeiro por custo medio nos tres budgets.

O segundo paragrafo argumentativo deve apresentar as ressalvas. Ele deve explicar que ALNS e GRASP tiveram vantagens em otimos exatos ou comparacoes pareadas em certos orcamentos, entao o candidato e melhor descrito como redutor de risco medio, nao como dominador uniforme.

O paragrafo de conclusao deve afirmar que a leitura correta dos resultados exige combinar custo medio, pareamento, otimos exatos e classe de instancia.

#### 9.3.1 Instâncias Não-Euclidianas

O paragrafo introdutorio deve definir o papel desta trilha. Ela deve ser tratada como a mais forte para reproducao historica parcial e comparacao exata local.

O primeiro paragrafo argumentativo deve apresentar tabelas e graficos de gap medio, ranking e otimos exatos. Ele deve usar Tabela A11, Grafico G1 e Grafico G2.

O segundo paragrafo argumentativo deve avaliar comparacoes pareadas. Ele deve usar Tabela A13 e Grafico G3, discutindo quando custo medio e vitorias por instancia concordam ou divergem.

O paragrafo de conclusao deve apresentar a inferencia honesta: quais metodos foram mais fortes, em quais metricas e com quais excecoes.

#### 9.3.2 Instâncias Euclidianas

O paragrafo introdutorio deve estabelecer a cautela semantica. Ele deve dizer que resultados Euclidianos locais nao resolvem a reproducao historica do gerador original.

O primeiro paragrafo argumentativo deve discutir a trilha Euclidiana local ou sintetica. Ele deve apresentar Tabela A12, Grafico G1 e Grafico G2 quando houver ancora exata.

O segundo paragrafo argumentativo deve discutir holdout com instancias sinteticas Euclidianas. Ele deve explicar que elas ajudam a validar generalizacao local do candidato, mas nao transformam a trilha em reproducao historica.

O paragrafo de conclusao deve afirmar que a conclusao Euclidiana e limitada e deve ser descrita como evidencia de variante local.

### 9.4 Discussões

O paragrafo introdutorio deve dizer que a discussao interpreta os resultados a luz dos mecanismos algoritimicos e das ameacas a validade. Ela nao deve apenas repetir rankings.

O primeiro paragrafo argumentativo deve discutir por que ILS-regret venceu por custo medio. Ele deve usar a leitura de redutor de risco, explicando que evitar outliers pode ser mais importante para a media do que atingir otimos pontuais.

O segundo paragrafo argumentativo deve discutir por que GRASP e ALNS ainda sao relevantes. Ele deve mencionar que a frequencia de otimos e comparacoes pareadas podem favorecer esses metodos em determinados orcamentos ou instancias.

O terceiro paragrafo argumentativo deve discutir o memetico. Ele deve explicar se ele ficou atras dos metodos propostos sob a semantica local e deve separar esse resultado da qualidade do algoritmo original do artigo base.

O paragrafo de conclusao deve afirmar que a principal mensagem experimental e condicional: o melhor metodo depende de metrica, orcamento, classe de instancia e objetivo de uso.

## 10. Considerações Finais

### 10.1 Paragrafo introdutorio da secao

O paragrafo introdutorio deve retomar a tese do trabalho. Ele deve dizer que o projeto construiu uma base auditavel para uma variante do CaRS e avaliou metaheuristicas sob protocolo comum.

O segundo paragrafo deve responder aos objetivos. Ele deve resumir reproducao semantica, auditoria do trabalho base, banco de instancias, DP, GLPK local, algoritmos e resultados.

O terceiro paragrafo deve apresentar a conclusao experimental. Ele deve registrar que o candidato ILS-regret venceu no holdout por media nos tres budgets, mas que nao dominou uniformemente e que GRASP/ALNS ainda tiveram evidencias fortes em metricas secundarias.

O quarto paragrafo deve encerrar com as limitacoes. Ele deve reforcar a nao reproducao historica Euclidiana, a ausencia de codigo original e a dependencia de ancoras exatas limitadas.

### 10.2 Trabalhos Futuros

O paragrafo introdutorio deve apresentar trabalhos futuros como extensoes coerentes das limitacoes, nao como lista generica. Ele deve conectar cada item a uma evidencia ou lacuna do relatorio.

O primeiro paragrafo argumentativo deve tratar reproducibilidade historica. Ele deve propor recuperar ou reconstruir o gerador Euclidiano original, obter codigo/modelo dos autores ou validar parametros por comunicacao direta.

O segundo paragrafo argumentativo deve tratar algoritmos. Ele deve propor investigar novas perturbacoes ILS, path relinking, ALNS mais robusto, ACO, configuracao automatica com split de confirmacao e matheuristicas com subproblemas exatos.

O terceiro paragrafo argumentativo deve tratar dados e validacao. Ele deve propor ampliar ancoras exatas, executar estudos por classe de instancia, reportar intervalos de confianca quando apropriado e fortalecer analises estatisticas com bibliotecas adequadas.

O paragrafo de conclusao deve afirmar que o valor futuro do projeto depende de preservar a disciplina metodologica: separar semanticas, congelar protocolos antes de holdouts e nao transformar evidencias locais em claims historicos.

## 11. Regras finais para o prompt gerador do LaTeX

O prompt posterior que gerar o LaTeX deve receber este arquivo como especificacao obrigatoria. Ele deve ser instruido a produzir `main.tex`, tabelas `.tex`, figuras em PDF/PNG quando possivel, pseudocodigos com `algorithm`/`algpseudocode`, bibliografia BibTeX e PDF final no template SBC.

O gerador deve priorizar as secoes 1, 2, 3 e 4 do artigo em termos de referencias, especialmente introducao, problema, variacoes, estado da arte e analise do trabalho base. Essas secoes devem usar intensamente `references.bib`, `docs/literature/state-of-art-review.md`, `docs/literature/literature-method-matrix.csv`, `docs/literature/claims-table.md` e `docs/MODEL_AUDIT.md`.

O gerador deve verificar que cada subsecao tenha ao menos quatro paragrafos planejados ou redigidos, e que cada artefato de resultado tenha os tres paragrafos obrigatorios: descricao, avaliacao e mini-conclusao. Caso o limite de paginas do template SBC obrigue compressao, a compressao deve reduzir exemplos e detalhes secundarios, mas nao deve remover ressalvas de validade, atribuicao de fontes ou a distincao entre reproducao historica e benchmark local.

O gerador deve manter uma lista de frases proibidas. Nao deve escrever que a trilha Euclidiana historica foi reproduzida, que o memetico local e equivalente ao codigo original, que o candidato ILS-regret e dominador estocastico uniforme, que valores GLPK publicados sao otimos certificados sem status ou prova independente, ou que instancias sinteticas comprovam comportamento historico do artigo base.
