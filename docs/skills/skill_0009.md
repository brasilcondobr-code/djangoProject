# Prompt técnico de implementação — Aba “Composição” em Contas a Receber

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente a inclusão da aba **Composição** no módulo **“13. Contas a Receber” (`accountsReceivable`)**, no app **`financial`** do projeto **BrasilCondo**.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, campos, relações, cardinalidade, permissões ou comportamentos que não tenham sido confirmados.

Divida o trabalho nas etapas **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Quando houver uma decisão essencial de domínio sem resposta, registre a pendência e aguarde esclarecimento antes de implementar o comportamento conflitante.

## 1. Objetivo e escopo

Adicionar ao cadastro de Contas a Receber uma aba denominada **Composição**, posicionada após a aba **Principal**, para apresentar as cobranças associadas à conta a receber.

A interface deverá exibir uma tabela responsiva denominada funcionalmente `receivableCollection`, contendo, conforme os campos reais confirmados no módulo `financial.collection`:

- ID da cobrança;
- Condomínio/Unidade;
- Data da cobrança;
- Competência;
- Título;
- Valor.

O requisito também solicita associar **múltiplas cobranças** a uma conta a receber, com seleção de cobranças cadastradas por meio de um campo com busca. A cardinalidade e a direção da relação estão ambíguas; não altere o modelo antes de resolver essa decisão, conforme a seção **Decisões bloqueantes**.

A tabela deve permanecer legível em telas menores. As colunas **Condomínio/Unidade** e **Título** podem ser truncadas visualmente em uma linha, sem modificar nem perder o conteúdo integral armazenado. Garanta uma forma acessível de consultar o texto completo, por exemplo, com atributo de acessibilidade ou tooltip compatível com os padrões existentes.

Mantenha as alterações pequenas e restritas ao escopo aprovado. Não faça refatorações amplas nem altere módulos fora do necessário.

## 2. Contexto técnico a confirmar

As informações recebidas indicam:

- Projeto: **BrasilCondo**.
- App: **`financial`**.
- Módulo em alteração: **`accountsReceivable`**.
- Módulo de origem das cobranças: **`collection`**.
- Tecnologias possíveis: Django, Python, PostgreSQL, Django Admin/Jazzmin e Docker.
- Arquitetura possível: DDD, Service Layer e Clean Architecture.
- Celery, RabbitMQ, RQ e Flower podem existir no projeto, mas sua presença não justifica usá-los para uma operação síncrona de cadastro ou associação.

Confirme versões, dependências, estrutura e convenções diretamente no repositório. Reutilize os componentes existentes quando adequados. Não introduza filas, serviços externos, dependências ou infraestrutura sem necessidade funcional comprovada e aprovação.

## 3. Requisito funcional

### 3.1 Aba “Composição”

A aba deverá ser acrescentada ao fluxo existente de `accountsReceivable`, imediatamente depois da aba **Principal**, usando o mecanismo real de formulários e abas do Admin/Jazzmin ou outra interface já adotada pelo projeto.

A tabela deverá listar as cobranças efetivamente associadas à conta a receber selecionada. Para cada cobrança, apresentar:

- ID;
- Condomínio/Unidade;
- Data da cobrança;
- Competência;
- Título;
- Valor.

Confirme no modelo `collection` quais campos correspondem a esses dados. Não presuma que os nomes funcionais correspondam a atributos com os nomes sugeridos neste prompt.

Use formatos de data, competência e valor compatíveis com a localidade e os padrões existentes. O valor exibido deverá vir do campo financeiro definido pelo domínio; confirme se é `totalAmount`, saldo ou outro valor. Não escolha por inferência.

Se a cobrança não possuir algum dado esperado, determine, conforme os modelos e as regras atuais, como apresentá-lo sem ocultar inconsistências relevantes. Não crie campos duplicados apenas para compor a tabela.

### 3.2 Seleção e busca

O requisito solicita um campo funcional `receivableCollection`, com seleção pesquisável de cobranças cadastradas.

Confirme se o campo deve permitir:

- selecionar **uma cobrança**; ou
- selecionar **múltiplas cobranças**.

A palavra “múltiplas” no requisito de negócio indica que uma conta a receber pode reunir várias cobranças, mas não esclarece se o usuário selecionará várias cobranças de uma vez nem se a relação deve permitir que a mesma cobrança pertença a mais de uma conta a receber.

Implemente a busca e a seleção usando recursos já instalados e compatíveis com o projeto. Não adicione dependências de interface sem justificativa e aprovação. A validação da seleção deve ocorrer no servidor; não confie somente nos resultados visíveis no navegador.

### 3.3 Cardinalidade e modelagem

O requisito descreve `receivableCollection` como uma `ForeignKey` para um modelo chamado `Financial`, com `on_delete=models.CASCADE` e `related_name="receivableCollection"`, mas também exige **múltiplas cobranças vinculadas a uma conta a receber**.

Essas instruções não definem uma relação coerente sem confirmar a direção e a cardinalidade:

- Uma `ForeignKey` no modelo de Contas a Receber aponta para uma única cobrança.
- Uma `ForeignKey` no modelo de Cobranças pode permitir várias cobranças associadas a uma conta a receber, mas cada cobrança ficaria associada a, no máximo, uma conta a receber.
- Uma relação muitos-para-muitos pode permitir múltiplas cobranças por conta a receber e, potencialmente, uma cobrança em mais de uma conta a receber.
- Um modelo associativo pode ser necessário caso a relação tenha atributos próprios ou siga um padrão já adotado.

Não escolha entre essas alternativas por inferência. Inspecione a estrutura real, os relacionamentos existentes e o significado de “múltiplas cobranças”; apresente as opções, consequências e decisão necessária no diagnóstico e no plano.

Não crie, inverta ou altere uma relação persistida em `collection` sem aprovação explícita quando essa mudança ampliar o escopo do módulo. Se uma alteração no modelo `collection` for indispensável, identifique-a como dependência e solicite aprovação antes da implementação.

### 3.4 Validação de relações

No servidor, conforme as regras e relações confirmadas:

- valide que cada cobrança selecionada existe e pode ser associada;
- impeça que IDs arbitrários ou cobranças incompatíveis sejam persistidos por requisição manipulada;
- confirme se a cobrança precisa pertencer ao mesmo condomínio/unidade ou escopo da conta a receber;
- confirme se a mesma cobrança pode ser associada a mais de uma conta a receber;
- valide permissões usando o mecanismo atual, sem alterar permissões globais;
- evite associações duplicadas quando forem inválidas no domínio ou não permitidas pela estrutura existente.

As restrições de escopo devem ser implementadas somente quando forem comprovadas no código ou aprovadas como regra de domínio. Não imponha nem omita uma validação por suposição.

### 3.5 Atualização e remoção das associações

Confirme no fluxo atual de `accountsReceivable` como relações selecionadas são incluídas, alteradas e removidas.

- Defina se a aba permite apenas associar cobranças ou também remover/desassociar cobranças.
- Não confunda **desassociar** uma cobrança com **excluir** o registro de cobrança.
- Não exclua cobranças ao editar ou excluir uma conta a receber sem uma regra de domínio confirmada.
- Preserve as permissões e o comportamento de CRUD existentes.
- Se o usuário puder editar a composição, valide a associação completa no servidor e apresente erros sem persistência parcial indevida.
- Se a conta a receber não puder ser editada em determinados estados, respeite a regra existente e revalide-a no servidor.

## 4. Decisões bloqueantes

Não resolva silenciosamente as divergências abaixo. Se a inspeção não as resolver por evidência do código ou documentação de domínio aprovada, conclua a inspeção e o plano, formule perguntas objetivas e aguarde esclarecimento.

1. **`ForeignKey` versus múltiplas cobranças:** onde deve ficar a relação e qual é a cardinalidade real entre Contas a Receber e Cobranças?
2. **Seleção:** o formulário deverá selecionar uma cobrança por operação ou permitir selecionar várias de uma vez?
3. **Cobrança compartilhada:** a mesma cobrança pode estar associada a mais de uma conta a receber?
4. **Modelo `Financial`:** confirme qual classe e app correspondem ao destino informado como `Financial`; não crie ou use uma classe com esse nome por suposição.
5. **Escopo de condomínio/unidade:** a cobrança precisa pertencer ao mesmo condomínio/unidade da conta a receber? Confirme os campos e as relações reais.
6. **Campos da tabela:** confirme os atributos reais para ID, condomínio/unidade, data da cobrança, competência, título e valor. Determine também qual campo financeiro deve ser exibido como “Valor”.
7. **Edição da composição:** confirme se as associações podem ser incluídas e removidas durante a edição da conta a receber e se há restrições por status.
8. **Exclusão em cascata:** avalie o impacto de `on_delete=models.CASCADE`. Não adote cascata que apague cobranças ou dados financeiros relacionados sem decisão explícita.
9. **Limites de escopo:** esclareça se a mudança necessária no modelo `collection` está aprovada, considerando a restrição de não alterar outros módulos além do que for indispensável e aprovado.
10. **Interface:** confirme se o fluxo existente suporta abas, busca e tabela responsiva no local apropriado, ou se uma alternativa de interface é necessária.

## 5. Etapa 1 — Inspeção

Antes de editar qualquer arquivo:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e os caminhos reais dos módulos `financial.accountsReceivable` e `financial.collection`.
2. Confirme se `accountsReceivable` e `collection` já existem e examine:
   - modelos e migrations;
   - relações entre os dois módulos;
   - `ForeignKey`, `ManyToManyField`, tabelas associativas e `related_name`;
   - constraints, índices e regras de exclusão;
   - campos de condomínio/unidade, competência, datas, título, valor, status e auditoria.
3. Localize e examine:
   - `ModelForm`, `ModelAdmin`, serviços, validadores, seletores e repositórios;
   - configurações do Admin/Jazzmin e mecanismos de abas;
   - views, URLs, templates, JavaScript e componentes responsivos existentes;
   - padrões de busca em campos relacionais;
   - regras existentes de edição, exclusão e permissões para Contas a Receber e Cobranças;
   - testes relacionados e configuração de testes.
4. Verifique como a aplicação atualmente cria, atualiza e remove relações entre os módulos financeiros. Não presuma que o nome `receivableCollection` já exista.
5. Confirme a semântica da cardinalidade com base nos modelos, migrations e regras já documentadas. Se a evidência for insuficiente, marque a decisão como pendente.
6. Avalie dados e constraints que poderiam ser afetados por uma mudança de relação, sem alterar registros nem aplicar migrations.
7. Confirme como o projeto apresenta moeda, datas, competência e textos longos em tabelas.
8. Registre os comandos de diagnóstico executados e seus resultados reais, se houver.
9. **Não modifique arquivos, não altere dados e não aplique migrations nesta etapa.**

Apresente um diagnóstico conciso contendo:

- raiz, apps e arquivos relevantes;
- estado atual de `accountsReceivable` e `collection`;
- relações e cardinalidades confirmadas;
- campos reais disponíveis para as colunas da tabela;
- fluxo de formulário/Admin/Jazzmin e recursos de busca;
- regras atuais de edição e exclusão;
- riscos de dados, migrations e efeitos de exclusão;
- decisões de domínio pendentes.

## 6. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar, incluindo:

1. Arquivos a criar ou modificar e a justificativa.
2. Modelos e campos reais envolvidos, com a relação e a cardinalidade propostas.
3. Confirmação de se `collection` precisará ser alterado e por que.
4. Estratégia para seleção simples ou múltipla e busca de cobranças.
5. Estratégia de validação no servidor e mensagens de erro.
6. Regra de compatibilidade entre condomínio/unidade da conta e da cobrança, se aprovada.
7. Configuração da aba **Composição**, posicionada após **Principal**.
8. Layout da tabela responsiva e tratamento visual de textos longos.
9. Regra para adicionar, remover ou desassociar cobranças.
10. Necessidade ou não de Service Layer, views, endpoints, templates e JavaScript, justificada pela arquitetura encontrada.
11. Migrations necessárias e estratégia de preservação dos dados.
12. Testes a adicionar ou atualizar.
13. Riscos, decisões ainda pendentes e áreas explicitamente fora do escopo.
14. Confirmação de que autenticação, permissões globais, SMTP e módulos não relacionados permanecerão inalterados.

**Não avance para a implementação enquanto houver decisão essencial de cardinalidade, escopo ou persistência sem resposta.** Aguarde aprovação do plano e das decisões necessárias.

## 7. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 7.1 Modelos e persistência

- Preserve nomes, estruturas, relacionamentos e convenções existentes sempre que possível.
- Use os modelos reais identificados na inspeção.
- Implemente a cardinalidade aprovada sem criar relações duplicadas.
- Não altere o modelo `collection` ou qualquer módulo adjacente sem aprovação explícita quando a mudança exceder o escopo autorizado.
- Não use `on_delete=models.CASCADE` automaticamente; escolha a política compatível com a preservação do histórico financeiro e com o domínio confirmado.
- Não adicione constraints ou índices sem justificativa baseada nas regras aprovadas e nas consultas reais.
- Crie migrations somente se o estado do modelo exigir.
- Mantenha migrations revisáveis e reversíveis quando tecnicamente possível, preservando os dados existentes.
- Não exclua cobranças ao remover uma associação, salvo se uma regra aprovada determinar explicitamente esse comportamento.

### 7.2 Formulário e Admin/Jazzmin

- Reutilize o fluxo de CRUD atual de `accountsReceivable`.
- Adicione a aba **Composição** imediatamente após **Principal**, usando o mecanismo de abas já instalado e adotado pelo projeto.
- Configure `receivableCollection` como campo pesquisável, se o suporte existente for compatível com a cardinalidade aprovada.
- Se a relação for múltipla, use um componente apropriado para múltipla seleção, com busca; não apresente um seletor singular que contradiga o modelo.
- Configure rótulos, widgets, placeholders, `help_text` e mensagens em português conforme os padrões encontrados.
- Não permita que o cliente associe cobranças por envio manual de IDs não autorizados.
- Não crie views, URLs, templates ou JavaScript próprios se o Admin e os componentes existentes atenderem ao requisito.

### 7.3 Tabela responsiva

- Exiba somente cobranças efetivamente associadas à conta a receber.
- Apresente as colunas aprovadas: ID, Condomínio/Unidade, Data da cobrança, Competência, Título e Valor.
- Use os campos reais confirmados durante a inspeção.
- Trunque **somente na apresentação** as colunas Condomínio/Unidade e Título, em uma linha, mantendo o texto completo consultável e acessível.
- Adote layout responsivo compatível com a interface existente.
- Garanta que a tabela não esconda informações financeiras nem altere os valores persistidos.
- Evite consultas repetidas; use os recursos de otimização do ORM apenas quando necessários e justificados.

### 7.4 Regras de domínio e Service Layer

- Centralize validações de associação em uma camada de domínio ou serviço apenas se isso seguir a arquitetura existente ou se a regra for compartilhada.
- Valide novamente no servidor a cardinalidade, o estado da conta, a existência das cobranças, os escopos e as permissões aplicáveis.
- Preserve a consistência da conta a receber e das relações em erros de validação.
- Use transações somente quando a operação realizar múltiplas gravações que precisem ser atômicas.
- Não introduza estruturas de dados, algoritmos, Design Patterns, serviços ou abstrações sem necessidade demonstrável.
- Use logging estruturado conforme os padrões existentes, sem registrar dados sensíveis desnecessários.
- Não adicione processamento assíncrono para a associação síncrona de cobranças.

### 7.5 Segurança e auditoria

- Preserve as permissões e a autenticação atuais.
- Revalide autorização no servidor, sem confiar no estado visual do Admin ou no campo de seleção.
- Não permita alterações de auditoria por dados enviados pelo navegador.
- Não exponha mensagens internas do banco ou detalhes sensíveis em erros apresentados ao usuário.
- Não adicione SMTP, notificações, Celery, RabbitMQ, RQ, Flower ou integrações externas para este escopo.

## 8. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, conforme aplicável:

- apresentação e posicionamento da aba **Composição**;
- exibição das colunas com os campos corretos;
- inclusão e remoção de associações conforme a decisão aprovada;
- seleção singular ou múltipla conforme a cardinalidade implementada;
- busca de cobranças no fluxo administrativo;
- validação de cobranças inexistentes ou incompatíveis;
- validação de condomínio/unidade correspondente, se essa regra for aprovada;
- rejeição de IDs manipulados ou associações não autorizadas;
- comportamento de edição conforme status e permissões existentes;
- preservação do texto integral em colunas truncadas visualmente;
- apresentação responsiva da tabela, de acordo com os recursos de teste existentes;
- persistência da relação sem excluir cobranças indevidamente;
- migrations e preservação de dados, se houver alteração de modelo;
- desempenho das consultas, se a implementação alterar consultas ou relacionamentos.

Execute e informe **somente resultados reais**:

1. Testes específicos de `accountsReceivable` e, quando viável, testes pertinentes de `financial.collection`.
2. Verificação do Django: `python manage.py check`.
3. Verificação de migrations: `python manage.py makemigrations --check`.
4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.
6. Verificação de que autenticação, permissões globais, SMTP e módulos não relacionados não foram alterados.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se um comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 9. Restrições

Não alterar:

- autenticação;
- permissões globais;
- outros apps ou módulos fora do escopo aprovado;
- regras existentes não relacionadas a `accountsReceivable`;
- a estrutura geral do projeto ou suas convenções;
- configurações SMTP, provedores ou integrações de e-mail;
- infraestrutura global de Docker, Celery, RabbitMQ ou Flower sem necessidade aprovada;
- dados existentes por remoção ou sobrescrita.

Não faça refatorações amplas, mudanças de dependências ou alterações de infraestrutura sem necessidade comprovada e aprovação.

Interprete **“somente um SMTP padrão”** como restrição para não adicionar, duplicar ou alterar configurações SMTP ou integrações de e-mail. Não implemente notificações para esta alteração.

## 10. Critérios de aceite

- A aba **Composição** aparece depois de **Principal** no módulo `financial.accountsReceivable`.
- A relação com `financial.collection` implementa a cardinalidade explicitamente aprovada e é compatível com o modelo real.
- O campo de seleção tem busca e permite selecionar uma ou várias cobranças conforme a regra aprovada.
- A tabela apresenta ID, Condomínio/Unidade, Data da cobrança, Competência, Título e Valor usando os dados reais.
- Condomínio/Unidade e Título ficam organizados em uma linha, com truncamento apenas visual e possibilidade acessível de consultar o conteúdo completo.
- As validações de associação são executadas no servidor e não podem ser contornadas por requisições manipuladas.
- Desassociar uma cobrança não a exclui, salvo regra aprovada em sentido contrário.
- As permissões e o fluxo de CRUD existentes são preservados.
- Migrations, se necessárias, preservam os dados e não são aplicadas em produção.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- SMTP, autenticação, permissões globais, módulos não relacionados e infraestrutura fora do escopo não são alterados.

## 11. Sugestões de melhoria a avaliar no plano

Apresente as sugestões abaixo como recomendações, não como decisões já aprovadas:

- Definir explicitamente a cardinalidade antes de escolher entre `ForeignKey`, `ManyToManyField` ou modelo associativo.
- Preferir uma associação cujo sentido e `related_name` reflitam claramente o domínio, sem depender do nome genérico `Financial`.
- Tratar cobranças como registros financeiros preserváveis: desassociação não deve significar exclusão.
- Validar no servidor se a cobrança pertence ao mesmo condomínio/unidade da conta, caso isso seja uma regra de negócio.
- Considerar limitar as opções da busca a cobranças elegíveis e compatíveis, sem usar o filtro visual como substituto de validação.
- Usar os campos reais de valor, competência e data, confirmando a semântica antes de exibi-los.
- Usar `select_related` ou `prefetch_related` somente se a inspeção mostrar consultas repetidas ou excessivas.
- Evitar JavaScript, endpoints e dependências extras se o Admin/Jazzmin atual puder atender à experiência.

## 12. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados e justificativa.
4. Cardinalidade implementada e decisão tomada sobre a relação `accountsReceivable`–`collection`.
5. Campos reais utilizados na tabela e estratégia de truncamento visual.
6. Migrations criadas, se houver, e estratégia de preservação dos dados.
7. Testes e comandos executados, com resultados reais.
8. Pendências, riscos ou comandos que ainda precisam ser executados.
9. Confirmação explícita de que autenticação, permissões globais, SMTP e módulos fora do escopo aprovado não foram alterados.