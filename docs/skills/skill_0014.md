# Prompt técnico de implementação — Auditoria do domínio “05. Administrativo” (`administrative`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes solicitados nos módulos do app **`administrative`** do projeto **BrasilCondo**, respeitando a arquitetura, as convenções e as regras de domínio confirmadas no repositório.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, campos, relações, formulários, abas, serviços, views, templates ou comportamentos que não tenham sido confirmados.

Divida o trabalho nas etapas **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes da implementação. **Aguarde a aprovação do plano e o esclarecimento das decisões bloqueantes antes de implementar os comportamentos afetados.**

## 1. Objetivo e escopo

Atualizar a auditoria e a organização dos formulários administrativos dos módulos abaixo:

1. `bank` — Bancos;
2. `bankaccount` — Contas Bancárias;
3. `circular` — Circulares;
4. `documents` — Documentos;
5. `infraction` — Infrações;
6. `meters` — Medidores;
7. `patrimony` — Patrimônios;
8. `task` — Tarefas;
9. `virtualmeeting` — Votações Virtuais.

As alterações devem ficar limitadas a esses módulos e aos componentes estritamente necessários para atendê-las. Preserve o CRUD, os dados, as permissões e as regras existentes.

Não presuma que todos os módulos precisam de novos campos, migrations, formulários, services, views, templates ou JavaScript. Primeiro verifique o estado atual e altere somente o que for necessário.

## 2. Matriz de alterações solicitadas

Use esta matriz como escopo funcional. Confirme os nomes e caminhos reais dos módulos no repositório antes de editar.

| Módulo | Alterações solicitadas |
|---|---|
| `bank` | Criar a aba **Auditoria** imediatamente após **Gerente**. Apresentar `created_by`, `updated_by`, `created_at` e `updated_at`. Mover visualmente os timestamps de **Principal** para **Auditoria**, se estiverem atualmente em Principal. |
| `bankaccount` | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover timestamps nem alterar outros campos sem necessidade confirmada. |
| `circular` | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover timestamps nem alterar outros campos sem necessidade confirmada. |
| `documents` | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover timestamps nem alterar outros campos sem necessidade confirmada. |
| `infraction` | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover timestamps nem alterar outros campos sem necessidade confirmada. |
| `meters` | Atualizar a aba **Auditoria** para incluir `created_by` e `updated_by`. Não mover timestamps nem alterar outros campos sem necessidade confirmada. |
| `patrimony` | Criar ou ajustar a aba **Auditoria** imediatamente após **Gerente**. Apresentar o campo de autoria como **Usuário Responsável (`created_by`)** e incluir `updated_by`. Mover **Ativo** da aba Auditoria para a aba **Principal**, imediatamente após **Quantidade**. |
| `task` | Criar a aba **Auditoria** imediatamente após **Histórico da Tarefa**. Apresentar `created_by`, `updated_by`, `created_at` e `updated_at`. Mover visualmente os timestamps de **Principal** para **Auditoria**, se estiverem atualmente em Principal. |
| `virtualmeeting` | Atualizar a aba **Auditoria** imediatamente após **Gerente**, incluindo `created_by` com rótulo **Criado por** e `updated_by`. Na aba **Participantes**, apresentar a seleção de participantes de forma equivalente à adotada no formulário do módulo `gatehouse.occurrence`, após inspecionar sua implementação real. |

Se um módulo já satisfizer algum requisito, não duplique campos ou mecanismos. Registre a evidência e limite a alteração ao que ainda faltar.

## 3. Requisitos de auditoria

### 3.1 `created_by`

- Representa o usuário que criou originalmente o registro.
- Deve ser atribuído pelo servidor durante a criação, usando o usuário autenticado do fluxo existente.
- Deve permanecer imutável durante edições.
- Deve ser apresentado como somente leitura quando exibido na interface.
- Valores enviados pelo navegador para esse campo devem ser ignorados ou rejeitados, conforme o padrão seguro do projeto.
- `ocpcps` é apenas um exemplo: não o fixe, não o use como padrão e não crie dependência de uma conta específica.

### 3.2 `updated_by`

- Representa o usuário autenticado responsável pela última edição bem-sucedida.
- Deve ser atribuído pelo servidor e não aceito como valor confiável do navegador.
- Deve ser apresentado como somente leitura quando exibido na interface.
- Confirme se o padrão do projeto o preenche também na criação ou se permanece vazio até a primeira edição.
- Não amplie a regra para ações de status ou outros eventos sem evidência no projeto ou aprovação explícita.

### 3.3 `created_at` e `updated_at`

Nos módulos `bank` e `task`, os requisitos pedem que esses campos apareçam na aba **Auditoria** e sejam movidos visualmente de **Principal** caso estejam nessa aba.

- Preserve o comportamento automático existente ou o comportamento aprovado:
  - `created_at`: preenchimento automático na criação;
  - `updated_at`: atualização automática nas alterações.
- Não altere tipo, nome, nulabilidade, valor ou comportamento automático apenas para mover os campos entre abas.
- Proteja os campos contra valores enviados pelo navegador.
- Confirme se os campos são definidos diretamente, herdados de uma classe-base ou fornecidos por um mecanismo compartilhado. Não os duplique.

Nos demais módulos, não adicione nem mova timestamps por inferência. Preserve a disposição e o comportamento atuais, salvo requisito adicional aprovado.

## 4. Usuário de auditoria e política `on_delete`

A solicitação combina `on_delete=models.CASCADE` e `SET_NULL` para os relacionamentos de usuário. São políticas incompatíveis: cada `ForeignKey` aceita uma única política `on_delete`, e `SET_NULL` requer que o campo aceite `NULL`.

Durante a inspeção:

- confirme `AUTH_USER_MODEL` e a classe de usuário real;
- examine as relações e migrations de auditoria já existentes;
- confirme tipos, nulabilidade, `related_name` e políticas `on_delete`;
- avalie o risco de apagar registros de negócio ou seu histórico caso a exclusão de um usuário provoque cascata;
- verifique se há campos, classes-base, mixins, signals ou serviços de auditoria compartilhados.

**Não crie nem altere relações de auditoria com `CASCADE` ou `SET_NULL` por suposição.** Reutilize o padrão existente se for seguro e aplicável. Se a política necessária não estiver estabelecida, apresente as opções, consequências e a decisão necessária antes de alterar models ou migrations.

Como alternativas a avaliar, não como decisões previamente aprovadas:

- `SET_NULL` com `null=True` pode preservar o registro de negócio quando um usuário for excluído, mas perde a referência ao usuário;
- `PROTECT` pode preservar a relação de autoria, mas impede a exclusão do usuário enquanto houver registros relacionados;
- `CASCADE` pode apagar dados de negócio ou histórico e não deve ser adotado sem justificativa explícita do domínio.

Não presuma que o modelo de usuário se chame `users`.

## 5. Interface e comportamento específico dos módulos

### 5.1 Abas, campos e somente leitura

- Inspecione como o projeto implementa abas e campos somente leitura no Django Admin/Jazzmin.
- Confirme a compatibilidade dos recursos com as versões instaladas. Não presuma que Jazzmin, por si só, implemente abas de formulário.
- Reutilize o mecanismo existente de `ModelAdmin`, fieldsets, formulários, extensões ou componentes administrativos.
- Mover um campo entre abas é uma mudança visual e não deve gerar migration quando o modelo não muda.
- Preserve os demais campos, a ordem das abas e os comportamentos atuais, exceto pelas alterações solicitadas e aprovadas.

### 5.2 `patrimony`: Responsável e Ativo

- Inspecione o significado e a origem do campo atualmente apresentado como **Responsável**.
- Altere o rótulo para **Usuário Responsável (`created_by`)** somente se o campo existente representar de fato o usuário que criou o registro ou se a alteração de significado tiver sido aprovada.
- Não converta ou substitua silenciosamente um campo de responsável funcional — por exemplo, gerente, colaborador ou responsável pelo patrimônio — por um campo de auditoria.
- Apresente `created_by` como somente leitura e atribua-o no servidor.
- Inclua `updated_by` conforme os requisitos de auditoria.
- Mova **Ativo** para **Principal**, imediatamente após **Quantidade**, preservando o tipo e o comportamento existentes.

Se a inspeção revelar que **Responsável** e `created_by` têm significados distintos, registre a divergência e aguarde esclarecimento antes de renomear, substituir ou redefinir o campo.

### 5.3 `task`: posição da aba Auditoria

- Crie ou configure **Auditoria** imediatamente após **Histórico da Tarefa**.
- Confirme como o histórico é representado — aba, inline, fieldset ou componente próprio — e não o altere além do necessário.
- Inclua os campos de auditoria solicitados sem duplicar informações que já sejam apresentadas por um histórico ou mecanismo compartilhado.

### 5.4 `virtualmeeting`: participantes

A solicitação pede que o campo **Participantes** seja apresentado como o campo homônimo do formulário `gatehouse.occurrence`.

Antes de implementar:

- localize o model, formulário, `ModelAdmin`, widgets, queryset, filtragem e eventual JavaScript usados em `gatehouse.occurrence`;
- confirme se `virtualmeeting` e `occurrence` usam o mesmo modelo de participantes, a mesma relação e as mesmas regras de escopo;
- identifique o que significa “apresentado como”: widget, busca, seleção múltipla, filtragem de opções, layout, comportamento dinâmico ou combinação desses recursos;
- verifique se copiar o mecanismo é compatível com a arquitetura do módulo `virtualmeeting`;
- não copie caminhos, imports, JavaScript ou dependências sem confirmar que existem e são apropriados.

Reutilize ou reproduza somente o comportamento visual e funcional que seja compatível com `virtualmeeting`. Não altere a modelagem da relação de participantes nem amplie as permissões por inferência. Se os modelos ou as regras forem diferentes e a equivalência não estiver clara, registre a diferença e solicite decisão.

## 6. Regras de escopo e qualidade

- Atribua os usuários de auditoria no servidor, usando o usuário autenticado do fluxo existente.
- Proteja a autoria contra requisições manipuladas; somente leitura na interface não é suficiente.
- Considere todos os fluxos existentes que criam ou editam esses registros, não apenas a tela do Admin, quando isso for compatível com a arquitetura.
- Preserve o CRUD, as validações, as permissões e os dados existentes.
- Não crie forms, services, signals, views, URLs, templates ou JavaScript se o fluxo existente atender aos requisitos.
- Não adicione máscaras aos campos de auditoria. Para outros campos, implemente máscaras somente se houver requisito funcional e padrão existente.
- Use placeholders, widgets, `help_text` e mensagens de erro em português apenas quando forem necessários e coerentes com a interface existente.
- Não introduza Celery, RabbitMQ, RQ, Flower ou filas para atribuição síncrona de auditoria ou para reorganização de formulários.
- Não adicione nem altere SMTP, providers, notificações ou integrações de e-mail. Interprete **“somente um SMTP padrão”** como restrição para manter inalteradas as configurações existentes.
- Não altere autenticação, permissões globais, outros apps, regras não relacionadas ou infraestrutura.
- Não faça refatorações amplas nem mudanças de dependências.

### Uso proporcional de algoritmos e estruturas de dados

Aplique DDD, Service Layer, Clean Architecture, SRP, Separation of Concerns, PEP 8, validações defensivas, segurança, auditabilidade e logging estruturado conforme os padrões reais do projeto.

Use algoritmos, estruturas de dados ou Design Patterns somente se a inspeção identificar um problema concreto que os exija. Este escopo é principalmente de auditoria e organização do Admin; não justifica, por si só, complexidade adicional. Priorize uma solução simples, segura, testável e compatível com o código existente.

## 7. Etapa 1 — Inspeção

Antes de modificar qualquer arquivo:

1. Confirme a raiz do repositório, a configuração Django, as versões relevantes e o caminho real do app `administrative`.
2. Confirme a existência dos nove módulos e localize seus models, migrations, forms, Admin, services, views, URLs, templates, JavaScript e testes, quando existirem.
3. Para cada módulo, registre:
   - classe e arquivo reais;
   - campos de auditoria existentes e sua origem;
   - tipos, nulabilidade, `on_delete` e `related_name` dos campos de usuário;
   - mecanismo atual de atribuição de `created_by` e `updated_by`;
   - abas, fieldsets e ordem atuais;
   - posição atual dos timestamps;
   - se há fluxos de criação e edição fora do Admin;
   - se o requisito já está atendido, parcialmente atendido ou ausente.
4. Confirme `AUTH_USER_MODEL` e as convenções de auditoria do projeto.
5. Em `bank`, confirme a existência e a posição da aba **Gerente** e dos timestamps.
6. Em `patrimony`, confirme:
   - a semântica real do campo **Responsável**;
   - a posição atual do campo **Ativo**;
   - a posição da aba **Gerente**;
   - se `created_by` já existe e se corresponde ao campo apresentado como Responsável.
7. Em `task`, confirme a posição da aba **Histórico da Tarefa** e dos timestamps.
8. Em `virtualmeeting`, inspecione o campo **Participantes** e compare-o diretamente com o campo de `gatehouse.occurrence`, incluindo os modelos relacionados e eventuais regras de escopo.
9. Verifique a implementação real de abas e campos somente leitura nas versões instaladas do Django e Jazzmin.
10. Inspecione migrations e avalie impactos nos dados sem modificá-los nem aplicar migrations.
11. Execute verificações iniciais somente se o ambiente permitir; registre os comandos e resultados reais.
12. **Não edite arquivos, não altere dados e não aplique migrations durante esta etapa.**

Apresente um diagnóstico conciso com:

- raiz, app e arquivos relevantes;
- inventário dos nove módulos e seu estado atual;
- convenções de auditoria, usuário, forms e Admin/Jazzmin;
- estado das abas e da posição dos campos;
- análise do campo **Responsável** em `patrimony`;
- comparação dos campos **Participantes** de `virtualmeeting` e `gatehouse.occurrence`;
- migrations necessárias ou desnecessárias;
- riscos para dados e decisões pendentes.

## 8. Etapa 2 — Plano

Com base na inspeção, apresente um plano antes de implementar, contendo:

1. Módulos que realmente precisam de alteração e evidências observadas.
2. Arquivos a criar ou modificar e justificativa.
3. Campos de auditoria existentes, herdados, reutilizáveis ou ausentes.
4. Estratégia de atribuição e proteção de `created_by` e `updated_by` nos fluxos identificados.
5. Modelo de usuário confirmado e decisão ou pendência sobre `on_delete` e nulabilidade.
6. Organização das abas por módulo, conforme a matriz da seção 2.
7. Timestamps que serão movidos somente em `bank` e `task`, se atualmente estiverem em **Principal**.
8. Tratamento do campo **Responsável** e do campo **Ativo** em `patrimony`.
9. Implementação de **Participantes** em `virtualmeeting`, incluindo as diferenças observadas em relação a `gatehouse.occurrence`.
10. Necessidade ou não de forms, services, signals, views, templates e JavaScript, com justificativa baseada no código.
11. Migrations necessárias e estratégia de preservação dos dados.
12. Testes a adicionar ou atualizar.
13. Confirmação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura permanecerão inalterados.
14. Lista explícita das decisões ainda pendentes e dos comportamentos bloqueados por elas.

**Aguarde a aprovação do plano antes de iniciar a Etapa 3.** Se houver decisão essencial sem resposta, apresente perguntas objetivas e não implemente o comportamento conflitante.

## 9. Etapa 3 — Implementação

Após concluir a inspeção, obter a aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 9.1 Models e persistência

- Altere models somente quando a inspeção confirmar que isso é necessário e o plano aprovado incluir a alteração.
- Reutilize mecanismos existentes de auditoria quando forem compatíveis.
- Não duplique campos herdados, relations, mixins, signals ou mecanismos compartilhados.
- Preserve `created_by` como autor original; atualize `updated_by` nas edições bem-sucedidas, conforme o padrão aprovado.
- Não altere a política `on_delete` existente sem justificativa e aprovação.
- Não altere o comportamento automático dos timestamps apenas para movê-los entre abas.
- Não adicione campos de auditoria a módulos onde não foram solicitados, salvo decisão aprovada.
- Não remova nem sobrescreva dados existentes.

### 9.2 Forms e validação

- Atualize forms somente se os fluxos existentes precisarem deles.
- Não exponha campos de auditoria como entrada editável do cliente.
- Obtenha o usuário autenticado no servidor e atribua os campos conforme a operação.
- Ignore ou rejeite valores enviados pelo cliente para campos de auditoria e timestamps.
- Configure os campos como somente leitura na interface, conforme o mecanismo existente.
- Preserve validações, mensagens e comportamento dos formulários atuais.
- Não adicione regras de negócio que não sejam necessárias ao escopo aprovado.

### 9.3 Admin/Jazzmin e organização das abas

- Reutilize o mecanismo de abas encontrado na inspeção.
- Em `bank`, apresente **Auditoria** após **Gerente**, com os campos definidos na matriz.
- Em `bankaccount`, `circular`, `documents`, `infraction` e `meters`, inclua `created_by` e `updated_by` na aba **Auditoria**, sem adicionar ou mover timestamps por inferência.
- Em `patrimony`, apresente **Auditoria** após **Gerente**, trate **Usuário Responsável (`created_by`)** conforme a decisão aprovada e mova **Ativo** para **Principal**, imediatamente após **Quantidade**.
- Em `task`, apresente **Auditoria** após **Histórico da Tarefa**, com os quatro campos solicitados.
- Em `virtualmeeting`, apresente **Auditoria** após **Gerente**, usando o rótulo **Criado por** para `created_by`, e ajuste **Participantes** de acordo com a equivalência confirmada com `gatehouse.occurrence`.
- Mova timestamps visualmente apenas em `bank` e `task`, e somente se estiverem atualmente na aba **Principal**.
- Preserve os demais campos, a ordem das abas e as permissões atuais.
- Não gere migrations para alterações exclusivamente visuais.

### 9.4 Arquitetura, segurança e escopo

- Use Service Layer, signals ou componentes compartilhados somente se já forem adotados ou necessários para cobrir os fluxos reais identificados.
- Mantenha a solução simples e proporcional.
- Não introduza processamento assíncrono para operações síncronas de CRUD e auditoria.
- Não altere autenticação, permissões globais, outros apps, SMTP, Docker ou infraestrutura.
- Não faça refatorações amplas, alterações de dependências ou mudanças de regras fora do escopo aprovado.
- Use logging estruturado conforme os padrões existentes, sem registrar dados pessoais desnecessários.

### 9.5 Migrations

Crie migrations somente quando o estado real dos models exigir. Quando necessárias, elas devem:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar registros existentes;
- avaliar nulabilidade e relações antes de adicionar campos;
- evitar alterações destrutivas ou preenchimentos com usuário fixo;
- seguir as convenções do repositório e ser compatíveis com Django e PostgreSQL;
- não ser aplicadas em produção.

Mover um campo entre abas, sem alterar o model, não deve gerar migration.

## 10. Etapa 4 — Validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, quando aplicável:

- criação com `created_by` obtido do usuário autenticado;
- preservação de `created_by` durante edições;
- atribuição de `updated_by` após edição bem-sucedida;
- proteção contra valores de auditoria enviados pelo cliente;
- comportamento automático de `created_at` e `updated_at`;
- ausência de duplicação de campos existentes ou herdados;
- posição e conteúdo das abas em cada módulo;
- movimentação de timestamps somente em `bank` e `task`, se aplicável;
- posição de **Ativo** após **Quantidade** em `patrimony`;
- tratamento do campo **Responsável** em `patrimony` conforme a decisão aprovada;
- equivalência do campo **Participantes** em `virtualmeeting` com `gatehouse.occurrence`, sem presumir que os modelos sejam idênticos;
- manutenção do CRUD, das validações e das permissões existentes;
- migrations, somente se houver mudança de schema.

Execute e informe **somente resultados reais**:

- testes específicos dos módulos alterados e, quando viável, testes pertinentes do app `administrative`;
- `python manage.py check`;
- `python manage.py makemigrations --check`;
- inspeção das migrations e do plano de aplicação, se houver;
- revisão do diff para confirmar que as alterações ficaram restritas ao escopo aprovado.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se algum comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pelas alterações. Não aplique migrations em produção.

## 11. Critérios de aceite

- O escopo implementado corresponde somente aos nove módulos definidos e às dependências aprovadas.
- O CRUD, as validações e as permissões existentes continuam funcionando.
- `created_by` é atribuído pelo servidor na criação e permanece imutável.
- `updated_by` é atribuído pelo servidor após edição bem-sucedida, conforme a convenção aprovada.
- Campos de auditoria e timestamps não podem ser controlados pelo navegador.
- As abas são posicionadas conforme a matriz.
- Timestamps são movidos apenas em `bank` e `task`, sem alteração de schema quando a mudança é exclusivamente visual.
- Em `patrimony`, **Ativo** aparece na aba **Principal**, após **Quantidade**; a alteração do rótulo **Responsável** não muda sua semântica sem aprovação.
- Em `virtualmeeting`, o campo **Participantes** segue o comportamento compatível confirmado em `gatehouse.occurrence`.
- A política de usuário, nulabilidade e `on_delete` respeita evidências do repositório e decisões aprovadas.
- Não são criadas migrations para mudanças exclusivamente visuais.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- As migrations necessárias preservam os dados.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões globais, outros apps, SMTP e infraestrutura fora do escopo permanecem inalterados.

## 12. Sugestões de melhoria a avaliar no plano

Apresente estas opções como recomendações, não como decisões automaticamente aprovadas:

- Reutilizar o mecanismo de auditoria existente para manter comportamento uniforme entre módulos, evitando ampliar o impacto a modelos fora do escopo.
- Usar o modelo configurado em `AUTH_USER_MODEL` em vez de acoplar novos campos a uma classe presumida.
- Preservar a autoria original em `created_by` e separar a última edição em `updated_by`.
- Evitar `CASCADE` em relações de auditoria quando isso puder apagar registros de negócio.
- Manter `updated_by` vazio até a primeira edição, caso esse seja o padrão adotado pelo projeto.
- Não criar migrations quando a mudança for apenas visual.
- Reutilizar o widget e o comportamento de participantes de `gatehouse.occurrence` somente após confirmar compatibilidade dos modelos e das regras de escopo.
- Evitar JavaScript, filas, dependências, abstrações e algoritmos que não resolvam uma necessidade comprovada.
- Cobrir a ordenação das abas e dos campos com testes direcionados para evitar regressões administrativas.

## 13. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Módulos alterados e módulos que já atendiam aos requisitos.
3. Resumo técnico das alterações e justificativa de cada arquivo criado ou modificado.
4. Campos de auditoria existentes, reutilizados ou adicionados.
5. Como `created_by` e `updated_by` são atribuídos e protegidos.
6. Decisão sobre o modelo de usuário, nulabilidade e `on_delete`.
7. Organização das abas e movimentação dos campos por módulo.
8. Tratamento do campo **Responsável** e do campo **Ativo** em `patrimony`.
9. Como foi adaptado **Participantes** em `virtualmeeting` e quais diferenças existiam em relação a `gatehouse.occurrence`.
10. Migrations criadas, se houver, e estratégia de preservação dos dados.
11. Testes e comandos executados, com resultados reais.
12. Pendências e riscos remanescentes.
13. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.