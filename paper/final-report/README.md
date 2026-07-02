# Relatório final SBC — CaRS (workspace `sbc_cars_report_final`)

Artigo final em LaTeX/PDF (template SBC), gerado a partir de
`docs/FINAL_REPORT_SPEC_SBC.md` e dos artefatos locais do repositório.

## Compilação
```bash
cd paper/sbc_cars_report_final
latexmk -pdf main.tex        # gera main.pdf (11 páginas)
```

## Estado
- **Compila limpo**: `main.pdf`, 0 erros fatais, 0 referências/citações indefinidas.
- **Ancorado em artefato**: toda afirmação experimental vem de CSV/relatório local;
  toda referência usa chaves válidas de `references.bib`.
- **Caveats íntegros**: candidato não é dominador estocástico uniforme; euclidiano
  sintético ≠ reprodução histórica; memético ≠ código original; sem ajuste
  pós-holdout; sem claim de conclusão total do objetivo (goal-audit segue gated).

## Fontes principais
- Holdout: `docs/PHASE11_FINAL_HOLDOUT_REPORT.md`, `experiments/runs/phase11_final_holdout_runs.csv`
- Auditoria C1/C2/C3: `docs/MODEL_AUDIT.md`
- Instâncias: `experiments/configs/phase8_instance_split_manifest_v1.json`
- Benchmark não-holdout: `docs/PHASE8_NONHOLDOUT_REPORT.md`, `docs/PHASE9_NONHOLDOUT_FREEZE.md`

## Cobertura vs. especificação (honesto)
Versão expandida (24 páginas). Cobre a estrutura completa e cumpre as contagens
de parágrafo por seção solicitadas: introdução e subseções (objetivos,
metodologia com diagrama de pipeline, organização, contribuições em tópicos);
seção do problema com descrição, variações (com diagrama), estado da arte,
modelagem em formato de programação linear (variáveis, objetivo e cada
restrição descrita), representação e solver; base de dados com subseções por
tipo de instância e pseudocódigos de adaptação com semente; formulação com
pseudocódigo explicado; métodos com vizinhanças, memético, construtivo e buscas
iteradas (com pseudocódigos); experimentos com design, resultados do conjunto
reservado (tabelas + gráfico) e discussão; considerações finais e trabalhos
futuros em tópicos.

Regras de redação aplicadas: terceira pessoa; sem nomes com underscore na prosa
(nomes de configuração/arquivo convertidos para escrita acadêmica humana);
subscritos matemáticos ($u_i$) mantidos como notação, não como identificadores.

Ainda pendente (expansão futura, sem fabricar dados): figuras adicionais F5/F6,
gráficos G2–G4 por classe/frequência de ótimo, e pseudocódigos das vizinhanças
individuais e do memético detalhado.
