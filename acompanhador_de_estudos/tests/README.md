# Testes do acompanhador

Execute os comandos na pasta de `manage.py`, com o ambiente virtual do Django ativo.
A suíte usa um banco temporário e aplica as migrações, inclusive a do plano ICPC.

```sh
python manage.py test
```

## Conferência do PDF e testes no Chromium

Para incluir os testes opcionais, salve o PDF original, ajuste o caminho em
`PLANO_PDF` e execute em um terminal Bash. Se já houver um executável
`chromium` no PATH, a instalação do navegador pode ser omitida.

```sh
python -m pip install PyMuPDF playwright
python -m playwright install chromium
PLANO_PDF="/caminho/Plano_ICPC_2027_Posniak.pdf" TESTAR_NAVEGADOR=1 python manage.py test
```

A comparação verifica os endereços e suas repetições em cada bloco do documento.
Ela funciona sem acessar os sites externos. O Playwright usa o servidor de testes
do Django para validar navegação, layout, cronômetro, checklist e falhas de rede.
