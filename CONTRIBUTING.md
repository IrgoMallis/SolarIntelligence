# Contribuindo com o SolarIntelligence

Obrigado pelo interesse no projeto! 🙌

Como este é um **projeto de portfólio**, sinta-se à vontade para abrir *issues* com dúvidas, relatos de bugs ou sugestões de melhoria. *Pull requests* também são bem-vindos.

## Como contribuir

1. Faça um *fork* do repositório.
2. Crie uma branch para a sua alteração:
   ```bash
   git checkout -b feat/minha-melhoria
   ```
3. Faça suas alterações e teste localmente (veja o [README](README.md)).
4. Faça o commit seguindo o padrão [Conventional Commits](https://www.conventionalcommits.org/):
   ```bash
   git commit -m "feat: descreve a melhoria"
   ```
5. Abra um *Pull Request* descrevendo o que mudou e por quê.

## Boas práticas

- Mantenha a lógica de negócio separada da configuração (use `src/config.py`).
- Não versione dados reais ou segredos — use `.env` (ignorado pelo git) e planilhas `exemplo_*`.
- Prefira mudanças pequenas e focadas, com mensagens de commit claras.

Qualquer dúvida, é só abrir uma *issue*. Toda sugestão é bem-vinda!
