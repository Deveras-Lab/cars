# Arquitetura do Código

Este documento descreve a arquitetura de alto nível do repositório CaRS.

## Níveis de evidência (princípio central)

O projeto separa rigorosamente três níveis de evidência, que **não devem ser
confundidos**:

1. **Reprodução histórica** — reproduzir o que o artigo-base publicou, inclusive
   suas limitações; valores publicados são incumbentes, não ótimos certificados.
2. **Validação semântica** — resolver corretamente a variante conforme definida
   em `PROJECT_SPEC_CARS.md`.
3. **Contribuição algorítmica** — comparar métodos sob protocolo comum,
   bloqueado antes da avaliação final.

## Perfis semânticos

`CarsInstance.semantic_profile` seleciona a interpretação do modelo. O perfil
canônico corrigido é `intended_corrected`; os perfis `paper_literal`,
`paper_odd_returns`, `paper_single_car_allowed` e `paper_gamma_reversed` são
diagnósticos que isolam os defeitos auditados (ver `docs/MODEL_AUDIT.md` e
`docs/SEMANTIC_DECISIONS.md`). Concordância com um valor publicado é evidência
apenas para o perfil que a produziu.

## Núcleo (`src/graph_optimization/`)

- `cars.py` — estruturas de dados (`CarsInstance`, `Solution`, `RentalSegment`),
  função de avaliação por segmentos e validação. Identificadores de cidade e
  carro são baseados em 1.
- `parser.py` — leitura de instâncias em formato de biblioteca de roteamento
  (conversão de ids, materialização do conjunto de devolução).
- `exact.py` / `fixed_route.py` — oráculo exato por programação dinâmica e
  reotimização exata de carros para rota fixa (usada como vizinhança).
- `memetic.py`, `local_search.py`, `ils.py`, `grasp_vnd.py` — famílias
  metaheurísticas.
- `results.py`, `baselines.py`, `variants.py` — comparação com tabelas
  publicadas e cenários de variação.

Uma implementação Rust espelhada vive em `rust/src/` para desempenho; ao alterar
semântica compartilhada, mantenha as duas em paridade.

## Scripts (`scripts/`)

Convenção de nomes: `run_*` executam experimentos, `build_*` produzem
artefatos/manifests, `analyze_*`/`compare_*` pós-processam, e utilitários de
verificação validam a higiene de reprodutibilidade.

## Experimentos (`experiments/`)

- `configs/` — manifests de split (treino/validação/holdout) e de configuração.
- `protocols/` — protocolos machine-readable de cada ciclo experimental.
- `runs/` — resultados brutos do holdout final (evidência append-only).

Comparações usam **orçamento comum de chamadas à função de avaliação**, para não
favorecer algoritmos com iterações internas mais baratas.

## Relatório (`paper/final-report/`)

Relatório técnico em LaTeX (template SBC) e apresentação de slides, ambos
ancorados nos artefatos locais; toda afirmação experimental remete a um CSV,
protocolo ou relatório do repositório.
