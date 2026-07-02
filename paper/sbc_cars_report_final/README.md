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
Esta versão cobre a **estrutura completa** (título, abstract, resumo, seções 4–10)
e o **núcleo científico em profundidade** (auditoria C1/C2/C3, metodologia,
métodos com pseudocódigos P1/P15/P17, resultados do holdout com tabelas A4/A6/A7/A10/A11/A13
e gráfico G1). Ainda **condensada** em relação à espec monográfica: nem toda
subseção tem 4 parágrafos; faltam tabelas A1–A3/A5/A8–A9/A12, figuras F1–F6,
gráficos G2–G4 e pseudocódigos P2–P14/P16/P18. Expandir para a profundidade
integral da espec é o trabalho remanescente — sem fabricar dados.
