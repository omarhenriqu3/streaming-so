# latex (artigo no template SBC)

Arquivos: `artigo.tex`, `referencias.bib` (BibTeX, estilo `sbc`), `sbc-template.sty`, `sbc.bst`, `caption2.sty` e `figuras/`.
Compilar (ou subir a pasta inteira no Overleaf): `pdflatex artigo && bibtex artigo && pdflatex artigo && pdflatex artigo`.
Requer o pacote `babel` com `brazil` (TeX Live completo ou Overleaf).

Campos em vermelho `[...]` no PDF (`\apreencher{...}`) são dados a completar na máquina do Davi: modelo da CPU e RAM
(`lscpu`, `free -h`), versões (`nginx -v`, `stress-ng --version`, `python3 --version`, `bpftrace --version`) e o mapeamento
SMT das CPUs 0–3 (`lscpu -e`). Depois de preencher, procurar `apreencher` no `.tex` e remover os marcadores.

Os resultados do texto são da **coleta definitiva** (rodada 10, 22/11/2026: 600 execuções, 30 repetições por configuração, 0 descartadas).
Rodada 9 = teste rápido (10 execuções); rodada 70 = calibração do controlador (modo observação), que definiu ALTO=0,004 e BAIXO=0,001.

Para regenerar figuras e tabelas: `python3 analise/figuras_artigo.py --rodadas 10 --saida latex/figuras`
(estatística completa: `python3 analise/estatistica.py --rodadas 10 --nome definitiva`).
