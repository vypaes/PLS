# Relatórios PLS Empilhadeiras

- `gerar_email.py dados.json saida.html` gera o e-mail (semanal ou mensal) no padrão PLS.
- `exemplo-semanal.json` / `exemplo-mensal.json` mostram o formato dos dados.
- `historico/AAAA-MM-DD-semanal.json` e `historico/AAAA-MM-mensal.json` guardam os números de cada envio (servem de base de comparação).
- GA4: conta "PLS Empilhadeiras", propriedade plsempilhadeiras.com.br, ID G-FEDC1M1DGD (tag GTM-WDNJN3GR), conta Google vypaes@gmail.com.
- Search Console: propriedade https://plsempilhadeiras.com.br/
- Perfil da empresa: pesquisar "PLS EMPILHADEIRAS" no Google logado como vypaes@gmail.com → Desempenho.

## Envio pelo Gmail
Gere sempre com `--pdf Relatorio-PLS-<periodo>.pdf` e anexe o PDF (segundo anexo, application/pdf). O HTML já leva `bgcolor` para o Outlook não perder o fundo escuro.
O conector do Gmail remove imagens externas. O HTML usa `cid:att0` para o logo: no send_message, passe `logo-branca.png` como PRIMEIRO anexo, com `inline: true` e mimeType `image/png`.
