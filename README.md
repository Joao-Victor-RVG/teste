# Documentação do script de normalização

**Resumo:**

- Este repositório contém um script `main.py` que extrai, valida e normaliza nomes, emails e telefones a partir do arquivo `dados-Jassy.txt` e gera saídas tratadas.

**Arquivos gerados**

- `saida_tratada.csv` — CSV com colunas `Nome,Email,Telefone` (exportação inicial).
- `tabela_tratada.csv` — mesma tabela (arquivo com nome mais explícito).
- `nomes.txt` — lista (uma linha por registro) apenas com nomes extraídos.
- `emails.txt` — lista (uma linha por registro) apenas com emails corrigidos/normalizados.
- `telefones.txt` — lista (uma linha por registro) apenas com telefones normalizados.

**Como rodar**

No macOS (zsh), posicione-se na pasta do projeto e execute:

```bash
python3 main.py
```

O script lê `dados-Jassy.txt` no mesmo diretório e gera os arquivos citados.

**Fluxo geral do `main.py`**

1. Carrega o texto bruto de `dados-Jassy.txt` (função `load_text`).
2. Extrai candidatos a emails via regex (função `find_emails`).
3. Extrai candidatos a telefones via regex (função `find_phones`).
4. Corrige erros tipográficos comuns de email (função `fix_email_common_typos`).
5. Valida emails com regex adicional (função `validate_email`).
6. Emparelha cada email com o telefone mais próximo no texto (função `pair_records`).
7. Normaliza telefones para um formato legível (função `normalize_phone`).
8. Gera arquivos CSV e arquivos separados de nomes, emails e telefones (funções `write_csv` e `write_separate_files`).

**Regex principais (explicação)**

- Emails (extração):
  - Padrão: `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`
  - Observações: captura a forma usual de emails. A validação subsequente rejeita emails com `..` ou TLD inválido.

- Emails (validação):
  - Padrão: `^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$`
  - Observações: exige ao menos 2 caracteres na parte final (TLD), sem espaços.

- Telefones (extração):
  - Padrão usado: `(\+\d{1,3}[ \-]?)?(?:\(?\d{2}\)?[ \-]?)?\d{4,5}[ \-]?\d{4}`
  - Explicação: captura opcionalmente o `+CC`, opcionalmente um DDD com ou sem parênteses, e o número com 8 ou 9 dígitos (com ou sem hífen/espaço).

**Regras de normalização de telefone**

- Se o número não contém um código de país explícito (`+`), o script assume e adiciona `+55` (Brasil).
- Para `+55` com DDD (2 dígitos) e subscriber de 9 dígitos: formato final é `+55 (AA) 9 NNNN-NNNN` (ex.: `+55 (11) 9 9123-4567`).
- Para subscriber de 8 dígitos: `+55 (AA) NNNN-NNNN`.
- Para códigos de país diferentes de `55`, o script preserva o `+CC` detectado e aplica um formato genérico `+CC (AA) XXXX-XXXX` quando possível.

**Correções automáticas de email aplicadas**

- Remoção de pontos consecutivos na parte local e no domínio (`gmail..com` → `gmail.com`).
- Mapeamentos de erros comuns de domínio:
  - `gmil.com` → `gmail.com`
  - `gamil.com` → `gmail.com`
  - `hotmal.com` → `hotmail.com`
- Remoção de pontuação sobrando no final do domínio.

Essas correções são conservadoras: o script tenta corrigir apenas erros simples e conhecidos, não faz substituições inseguras.

**Emparelhamento nome/email/telefone**

- O script tenta extrair um nome próximo ao local do email no texto (busca por um label `NOME:` ou por sequência de 2–4 palavras capitalizadas antes do email).
- Em seguida emparelha o email com o telefone mais próximo (preferindo telefones que aparecem logo após o email, dentro de uma janela de ~180 caracteres). Essa heurística funciona bem com o layout do seu `dados-Jassy.txt` mas pode falhar em casos muito ambíguos.

**Limitações conhecidas**

- Não corrige automaticamente domínios muito exóticos ou erros tipográficos complexos.
- Emparelhamento por proximidade pode errar quando há muitos registros encadeados sem separadores claros.
- Alguns nomes presentes em caixa alta ou formatos inesperados podem ser extraídos incorretamente.

**Sugestões / próximos passos**

- Gerar versão única dos arquivos (`emails_unicos.txt`, `nomes_unicos.txt`, `telefones_unicos.txt`) removendo duplicatas.
- Adicionar um log de correções aplicadas (por exemplo, listar quais emails foram corrigidos e para qual forma).
- Tornar as regras de correção de email configuráveis (mapa externo de domínios comuns).
- Melhorar emparelhamento usando splitter por registros (ex.: detectar `NOME:` / `-` / `;` como separadores e parsear bloco a bloco).

**Contato / uso rápido**

- Rodar: `python3 main.py`
- Arquivos de saída (no mesmo diretório): `saida_tratada.csv`, `tabela_tratada.csv`, `nomes.txt`, `emails.txt`, `telefones.txt`.

---

Arquivo gerado automaticamente pelo assistente. Se quiser, eu:

- adiciono exemplos de entrada→saída para alguns registros reais;
- gero os arquivos `_unicos` sem duplicatas;
- exporto tudo para Excel (XLSX).

Diga qual opção prefere e eu aplico.
