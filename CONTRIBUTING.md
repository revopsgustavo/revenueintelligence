# Contribuindo

Contribuições são bem-vindas por issue ou pull request.

## Ambiente

1. Use Python 3.12.
2. Crie e ative um ambiente virtual.
3. Instale `requirements.txt`.
4. Trabalhe somente com dados sintéticos.

## Validação obrigatória

```bash
python scripts/run_pipeline.py
python -m compileall src app api
python -m pytest
python scripts/text_quality_audit.py
```

Pull requests devem:

- explicar o problema e a decisão adotada;
- preservar granularidade, reconciliação e isolamento de tenant;
- incluir testes com resultado esperado conhecido;
- não apresentar associação ou atribuição como causalidade;
- atualizar a documentação afetada.
