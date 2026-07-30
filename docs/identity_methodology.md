# Metodologia de resolução de identidade

## Hierarquia

1. e-mail normalizado e não ambíguo;
2. telefone normalizado e não ambíguo;
3. registro não resolvido, sem união automática.

E-mails são convertidos para minúsculas e têm espaços removidos. Telefones retêm apenas dígitos e removem o código de país brasileiro quando aplicável.

O sistema falha de forma conservadora: identificadores compartilhados não geram união. Cada atribuição registra método, confiança e necessidade de revisão manual. O ID resolvido usa SHA-256, garantindo estabilidade entre processos.

## Validação

Os dados sintéticos incluem `truth_person_id`, permitindo medir:

- cobertura;
- taxa não resolvida;
- clusters com falso match;
- proxy de precisão;
- quantidade de pessoas resolvidas.

A verdade sintética serve apenas para testar o mecanismo; não estima performance em dados reais.
