# Prompt técnico de implementação — Auditoria do domínio “01. Parâmetros” (`parameters`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes de auditoria e de organização dos formulários nos módulos do domínio **“01. Parâmetros” (`parameters`)** do projeto **BrasilCondo**, respeitando a arquitetura, as convenções e as regras de domínio confirmadas no repositório.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de classes, modelos, relações, formulários, abas, serviços ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente diagnóstico e plano antes da implementação. Se houver incoerências ou decisões essenciais pendentes, formule perguntas objetivas e aguarde esclarecimento antes de fechar o escopo afetado.

## 1. Objetivo e escopo

Ajustar os campos de auditoria e a organização das abas administrativas dos módulos listados neste documento. Reutilize o fluxo CRUD existente, provavelmente baseado em Django Admin/Jazzmin, somente após confirmar sua implementação no repositório.

O escopo inclui:

- apresentar os campos de auditoria especificados na aba **Auditoria**;
- preencher autoria no servidor, usando o usuário autenticado;
- manter o usuário criador imutável após a criação;
- registrar o último usuário responsável por uma edição em `updated_by`;
- mover os campos `created_at` e `updated_at` da aba **Principal** para **Auditoria** somente nos módulos explicitamente indicados;
- reposicionar o campo **Ativo** no módulo `addresses`;
- preservar o comportamento CRUD, os dados e as regras existentes.

**Não presuma que todos os módulos necessitam de novos campos, migrations, formulários, services, views, templates ou JavaScript.** Primeiro verifique o estado atual. Crie ou altere apenas os componentes estritamente necessários.

## 2. Módulos incluídos

O escopo solicitado compreende os seguintes 30 módulos do app `parameters`:

1. `typescondominium` — Tipos de Condomínios
2. `structioncondominium` — Estruturas dos Condomínios
3. `states` — Estados
4. `addresses` — Endereços
5. `typesvisitorrestrictions` — Tipos de Restrição/Visitantes
6. `residenttype` — Tipos de Residentes
7. `documenttype` — Tipos de Documentos
8. `infractionstype` — Tipos de Infrações
9. `metertype` — Tipos de Medidores
10. `assetcategory` — Categorias de Patrimônios
11. `assetstatecondition` — Estados de Conservação
12. `assetmaintenancefrequency` — Frequências de Manutenção
13. `assetbrand` — Marcas de Patrimônios
14. `assetstatus` — Status de Patrimônios
15. `assettype` — Tipos de Patrimônios
16. `bankaccounttype` — Tipos de Contas Bancárias
17. `chartofaccountstype` — Tipos de Contas Contábeis
18. `accountingclasstypes` — Classes Contábeis
19. `chartofaccountsmaingroup` — Grupos Principais de Contas Contábeis
20. `chartofaccountssubgroup` — Subgrupos de Contas Contábeis
21. `chartofaccountsstatus` — Situações de Contas Contábeis
22. `votingtype` — Tipos de Votações
23. `assemblystatus` — Status das Assembleias
24. `topicoption` — Opções de Pautas
25. `conciergeservicecategory` — Categorias de Serviço Portaria
26. `categoryphone` — Categorias de Telefone
27. `typesofrental` — Tipos de Locações
28. `typesofmaintenancereservations` — Tipos de Manutenções
29. `fundfinancial` — Fundos
30. `financialtransaction` — Operações Financeiras

Confirme os nomes reais de apps, módulos, classes e arquivos. A lista é o escopo funcional solicitado, não uma confirmação dos caminhos ou nomes de modelos no repositório.

## 3. Matriz de mudanças solicitadas

Use esta matriz para planejar o escopo sem generalizar campos entre módulos.

| Grupo | Módulos | Alterações solicitadas |
|---|---|---|
| A — Auditoria completa com transferência dos timestamps | `typescondominium`, `structioncondominium`, `states`, `addresses`, `metertype`, `assetcategory`, `assetstatecondition`, `assetmaintenancefrequency`, `assetbrand`, `assetstatus`, `assettype`, `bankaccounttype`, `chartofaccountstype`, `accountingclasstypes`, `chartofaccountsmaingroup`, `chartofaccountssubgroup`, `chartofaccountsstatus`, `assemblystatus`, `topicoption`, `categoryphone` | Exibir `created_by`, `updated_by`, `created_at` e `updated_at` na aba **Auditoria**. Nos módulos em que os timestamps já estão na aba **Principal**, movê-los para **Auditoria** sem alterar seus dados nem seu comportamento automático. |
| B — Auditoria com quatro campos, sem instrução explícita para mover timestamps existentes | `typesvisitorrestrictions`, `residenttype`, `documenttype`, `infractionstype` | Adicionar ou organizar na aba **Auditoria** `created_by`, `updated_by`, `created_at` e `updated_at`. Não mover timestamps de outra aba sem verificar o estado atual e obter aprovação, caso a mudança altere o comportamento ou a disposição existente. |
| C — Auditoria com quatro campos, sem instrução para transferir timestamps | `votingtype` | Atualizar a aba **Auditoria** para incluir `created_by`, `updated_by`, `created_at` e `updated_at`. Não mover timestamps de outra aba por inferência. |
| D — Auditoria somente com usuários | `conciergeservicecategory`, `typesofrental`, `typesofmaintenancereservations`, `fundfinancial`, `financialtransaction` | Atualizar a aba **Auditoria** para exibir `created_by` e `updated_by`. Não adicionar nem mover timestamps ou outros campos sem requisito confirmado e aprovação. |
| E — Organização específica do formulário | `addresses` | Além das mudanças do grupo A, posicionar **Ativo** imediatamente depois de **País** na aba **Principal**. |

A matriz expressa o pedido, mas não substitui a inspeção. Se o código já satisfizer um requisito, não duplique campos ou componentes; registre a evidência e inclua apenas o ajuste realmente necessário.

## 4. Requisitos comuns de auditoria

### 4.1 `created_by`

- Representa o usuário que criou originalmente o registro.
- Deve ser preenchido no servidor durante a criação, usando o usuário da requisição autenticada.
- Deve permanecer inalterado nas edições.
- Deve ser somente leitura na interface ou apresentado por um mecanismo equivalente que impeça alteração pelo cliente.
- Nunca aceitar como confiável um valor recebido do navegador.
- O valor ilustrativo `ocpcps` não deve ser fixado, usado como padrão nem tratado como usuário obrigatório.

### 4.2 `updated_by`

- Representa o usuário autenticado responsável pela última edição bem-sucedida.
- Deve ser atribuído pelo servidor após uma edição concluída com sucesso.
- Não deve ser alterável diretamente pelo cliente.
- Confirme, a partir dos padrões do projeto, se deve ser preenchido também na criação ou permanecer vazio até a primeira edição.

### 4.3 `created_at` e `updated_at`

Nos módulos em que esses campos são solicitados:

- `created_at` deve registrar automaticamente a criação;
- `updated_at` deve ser atualizado automaticamente nas alterações;
- respeitar tipos e convenções já existentes, como campos automáticos do Django ou mecanismos compartilhados;
- não duplicar campos, managers, signals ou componentes de auditoria já existentes;
- não permitir que valores enviados pelo navegador sobrescrevam os valores gerenciados pelo servidor.

O requisito especifica a movimentação visual desses campos entre abas em determinados módulos. **Mover um campo de aba não deve modificar seu tipo, nome, nulabilidade, valor, migration ou comportamento automático.**

### 4.4 Relação com o usuário e política de exclusão

Foi informado `ForeignKey` para `users` com `on_delete=models.CASCADE` para `created_by` e `updated_by`. Antes de aplicar essa definição:

- confirme o modelo de usuário real, `AUTH_USER_MODEL`, os imports e o padrão usado nas migrations;
- verifique se já existem campos equivalentes ou um componente de auditoria compartilhado;
- avalie se excluir um usuário poderia apagar registros de parâmetros ou seu histórico de autoria;
- inspecione a política de exclusão existente e seus efeitos;
- não substitua relações existentes nem introduza exclusão em cascata sem avaliar o impacto;
- se a política de `on_delete` necessária divergir do pedido ou puder causar perda de dados, documente o risco e solicite decisão antes de implementar essa relação.

Não crie uma classe de usuário presumida chamada `users` sem confirmar sua existência.

## 5. Interface e validação

- Reutilize o fluxo de CRUD e a configuração de formulários/Admin já adotados no projeto.
- Confirme como o repositório implementa abas no Django Admin/Jazzmin. Não presuma que o Jazzmin instalado forneça abas de formulário sem configuração adicional.
- Mantenha os campos de auditoria como somente leitura e atribua seus valores no servidor.
- Configure rótulos em português, widgets, placeholders, `help_text` e mensagens de erro somente quando forem necessários e coerentes com os padrões existentes.
- Não adicione máscaras aos campos de auditoria: os campos solicitados não exigem esse recurso.
- Não crie views, URLs, templates, JavaScript ou endpoints sem necessidade comprovada pelo fluxo existente.
- Não altere o comportamento das regras de negócio, validações ou permissões atuais dos módulos.
- Não use JavaScript para impor autoria, segurança, integridade ou validações que devam ocorrer no servidor.

## 6. Decisões e divergências a resolver

Não resolva silenciosamente as questões abaixo. Na inspeção, determine se o código ou a documentação aprovada já fornecem uma resposta. Caso contrário, registre perguntas objetivas e aguarde esclarecimento antes de implementar a parte afetada.

1. **Identidade do modelo de usuário:** confirme a classe configurada e as relações já usadas para autoria.
2. **Política `on_delete`:** confirme se `CASCADE` é compatível com a preservação dos registros de parâmetros e do histórico de auditoria. Se houver risco de exclusão de dados, solicite decisão sobre a política apropriada.
3. **Semântica da autoria:** confirme se `created_by` já registra o criador e deve permanecer imutável; não substitua a autoria original para representar o último editor.
4. **`updated_by` na criação:** confirme se é nulo até a primeira edição ou se o padrão do projeto o preenche durante a criação.
5. **Campos já existentes:** confirme se `created_by`, `updated_by`, `created_at` ou `updated_at` já existem, inclusive por meio de abstrações ou classes-base. Não os duplique.
6. **Divergências entre o pedido e o código:** se o tipo, a nulabilidade, a origem dos campos ou o mecanismo de auditoria atual forem diferentes, apresente evidências e solicite decisão quando a alteração puder afetar dados ou comportamento.
7. **Módulos do grupo B e C:** confirme a disposição atual dos timestamps. A solicitação não autoriza movê-los de aba nesses grupos.
8. **Edição de dados:** o escopo pede manter o CRUD existente; não interpretar a solicitação como autorização para bloquear edição, exclusão ou leitura.

## 7. Etapa 1 — Inspeção

Antes de alterar qualquer arquivo:

1. Confirme a raiz do projeto, as configurações Django, as versões relevantes, o app `parameters` e os caminhos reais dos módulos.
2. Inspecione a estrutura do app, incluindo, quando existirem:
   - models e classes-base;
   - formulários;
   - `admin.py` e configurações do Jazzmin;
   - services, repositories, selectors e validators;
   - views, URLs, templates e JavaScript;
   - migrations e testes.
3. Para cada um dos 30 módulos, registre:
   - classe e arquivo reais;
   - presença e tipo dos campos de auditoria;
   - aba/fieldset em que cada campo aparece;
   - mecanismo de atribuição de `created_by` e `updated_by`;
   - permissões e comportamento CRUD atuais;
   - necessidade ou não de alteração.
4. Confirme o modelo de usuário, `AUTH_USER_MODEL`, relações de auditoria, nomes de campos e políticas `on_delete`.
5. Verifique se os módulos compartilham uma classe-base, mixin, formulário ou mecanismo comum de auditoria. Não altere uma abstração compartilhada se isso ampliar o escopo ou afetar módulos não listados.
6. Confirme como abas e campos somente leitura são implementados na versão instalada do Django/Jazzmin.
7. Inspecione as migrations existentes e determine se mudanças no modelo são realmente necessárias. Se houver acesso seguro ao banco de desenvolvimento, examine os dados relevantes sem alterá-los.
8. Identifique possíveis impactos de alterações nas relações com usuários e nos registros existentes. Não aplique migrations nem modifique dados durante esta etapa.
9. Execute verificações iniciais somente se o ambiente permitir. Registre os comandos e os resultados observados, sem atribuir antecipadamente falhas à mudança.
10. **Não edite arquivos, não altere dados e não aplique migrations nesta etapa.**

Apresente um diagnóstico conciso com:

- raiz, app e arquivos relevantes;
- inventário dos 30 módulos e seu estado de auditoria;
- convenções reais de models, forms, Admin/Jazzmin e auditoria;
- estado das abas e dos timestamps;
- modelo de usuário e riscos de `on_delete`;
- migrations necessárias ou desnecessárias;
- divergências e decisões pendentes.

## 8. Etapa 2 — Plano

Com base na inspeção, apresente um plano antes de implementar. Inclua:

1. Lista de módulos que realmente precisam de alteração e evidências para cada um.
2. Arquivos a criar ou modificar e a justificativa.
3. Campos de auditoria novos, existentes ou fornecidos por componentes compartilhados.
4. Estratégia de atribuição de `created_by` e `updated_by` no servidor.
5. Decisão sobre o modelo de usuário, nulabilidade e `on_delete`.
6. Configuração das abas segundo a matriz da seção 3.
7. Campos `created_at` e `updated_at` que serão movidos, preservados ou não incluídos, módulo a módulo.
8. Reposicionamento de **Ativo** depois de **País** em `addresses`.
9. Necessidade ou não de forms, services, signals, views, templates ou JavaScript, com justificativa baseada no código.
10. Migrations necessárias, compatibilidade e estratégia para preservar os dados.
11. Testes que serão adicionados ou atualizados.
12. Áreas explicitamente fora do escopo e confirmação de que autenticação, permissões, outros apps e SMTP permanecerão inalterados.
13. Decisões de domínio ainda pendentes.

**Não avance para a implementação enquanto uma decisão essencial sobre autoria, relação com usuários, política de exclusão ou preservação de dados permanecer sem resposta.** Se a inspeção resolver uma divergência, registre a evidência e a decisão no plano.

## 9. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes:

### 9.1 Models e persistência

- Altere somente os módulos e campos aprovados.
- Reutilize os padrões existentes de auditoria quando forem compatíveis.
- Não duplique campos herdados, propriedades, sinais ou mecanismos de auditoria.
- Mantenha `created_by` imutável depois da criação.
- Atribua `updated_by` no servidor em edições bem-sucedidas.
- Preserve os comportamentos automáticos atuais de `created_at` e `updated_at`.
- Não altere tipos, nulabilidade, nomes, constraints ou dados apenas para reorganizar campos visualmente.
- Não adicione campos de auditoria a módulos do grupo D além dos dois campos de usuário solicitados.
- Não mova timestamps nos módulos do grupo B ou C sem aprovação explícita.
- Não altere relações com usuários nem a política `on_delete` sem a decisão registrada no plano.

### 9.2 Forms e validação

- Atualize formulários apenas quando o fluxo existente exigir isso.
- Remova os campos de auditoria da entrada editável do cliente e apresente-os como somente leitura, conforme os padrões encontrados.
- Obtenha o usuário autenticado no servidor no momento de criação ou atualização.
- Não aceite valores recebidos do navegador para `created_by`, `updated_by`, `created_at` ou `updated_at`.
- Preserve as regras de validação, os valores e as mensagens existentes.
- Configure rótulos, `help_text`, placeholders e widgets somente quando aplicáveis.
- Apresente erros claros e seguros, sem expor detalhes internos ou dados sensíveis.

### 9.3 Admin/Jazzmin e disposição dos campos

- Reorganize os fieldsets, inlines ou abas conforme a matriz de escopo.
- Nos módulos do grupo A, mova `created_at` e `updated_at` da aba **Principal** para **Auditoria** somente quando a inspeção confirmar que estão atualmente na Principal.
- Nos módulos dos grupos B e C, não mova timestamps de outras abas sem aprovação.
- Nos módulos do grupo D, inclua somente `created_by` e `updated_by` na aba **Auditoria**, salvo decisão aprovada.
- Em `addresses`, mantenha **Ativo** imediatamente depois de **País** na aba **Principal**.
- Não altere a ordem dos demais campos sem necessidade comprovada.
- Não crie componentes de interface paralelos quando o Admin/Jazzmin atual for suficiente.

### 9.4 Arquitetura e processamento

- Utilize Service Layer, signals, mixins ou componentes compartilhados somente se já forem adotados ou se houver justificativa clara e aprovada.
- Mantenha a solução proporcional: este escopo é de auditoria e organização de formulários, não requer por si só algoritmos ou estruturas de dados complexos.
- Não introduza Celery, RabbitMQ, RQ, Flower ou processamento assíncrono para preenchimento síncrono de auditoria.
- Não altere providers externos, SMTP, autenticação, permissões globais, configurações Docker ou outros apps.
- Não faça refatorações amplas nem mudanças de dependências.

### 9.5 Migrations

Crie migrations somente quando o estado real dos models exigir. Quando necessárias, elas devem:

- ter nomes descritivos;
- ser reversíveis quando tecnicamente possível;
- preservar registros e valores existentes;
- avaliar nulabilidade e dependências antes de alterar campos;
- evitar remoção ou sobrescrita automática de dados;
- ser compatíveis com a versão do Django e o PostgreSQL encontrados;
- seguir as convenções do repositório;
- não ser aplicadas em produção.

Mover um campo de um fieldset para outro, sem alterar seu model, não deve gerar migration.

## 10. Etapa 4 — Testes e validação

Adicione ou atualize testes de acordo com o padrão existente. Cubra, conforme aplicável:

- criação com `created_by` derivado do usuário autenticado;
- preservação de `created_by` durante edição;
- preenchimento correto de `updated_by` após uma edição bem-sucedida;
- rejeição ou ignorância de valores de auditoria enviados pelo cliente;
- comportamento de `created_at` e `updated_at`;
- ausência de duplicação dos campos de auditoria;
- configuração da aba **Auditoria** para cada grupo de módulos;
- movimentação de timestamps apenas nos módulos do grupo A;
- ausência de movimentação não aprovada nos grupos B e C;
- inclusão somente de `created_by` e `updated_by` nos módulos do grupo D;
- posição do campo **Ativo** depois de **País** em `addresses`;
- manutenção do CRUD, validações e permissões existentes;
- migrations e compatibilidade dos dados, quando houver mudança de schema;
- regressões em imports ou componentes compartilhados, caso tenham sido alterados.

Execute e informe **somente resultados reais**:

1. Testes direcionados aos módulos alterados e, quando viável, testes pertinentes de `parameters`.
2. Verificação do Django com `python manage.py check`.
3. Verificação de migrations com `python manage.py makemigrations --check`.
4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que somente o escopo aprovado foi modificado.
6. Verificação de que autenticação, permissões, outros apps, SMTP e integrações não foram alterados.

Não declare como aprovado um comando ou teste que não tenha sido executado. Se algo não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela implementação. Não aplique migrations em produção.

## 11. Critérios de aceite

1. Os 30 módulos são inspecionados individualmente; nenhum é considerado alterado sem necessidade confirmada.
2. Os campos de autoria são atribuídos pelo servidor com o usuário autenticado.
3. `created_by` permanece como autor original e não é sobrescrito em edições.
4. `updated_by` é atribuído após uma edição bem-sucedida, conforme a convenção aprovada.
5. Os campos de auditoria são somente leitura e não podem ser controlados pelo navegador.
6. Os timestamps são transferidos para Auditoria somente nos módulos indicados na matriz.
7. `addresses` apresenta **Ativo** imediatamente após **País** na aba Principal.
8. Os módulos dos grupos B, C e D não recebem campos ou movimentações adicionais por inferência.
9. As relações com o usuário e as políticas de exclusão respeitam as decisões registradas e preservam os dados.
10. O CRUD e as regras existentes continuam funcionando.
11. As abas e o Admin/Jazzmin funcionam conforme os recursos realmente instalados.
12. `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
13. Migrations, quando necessárias, preservam os dados e executam conforme o ambiente suportado.
14. Os testes pertinentes são executados e seus resultados são relatados com precisão.
15. Autenticação, permissões, outros apps, SMTP e infraestrutura fora do escopo permanecem inalterados.

## 12. Restrições

Não alterar:

- autenticação ou modelo global de permissões;
- apps ou módulos fora da lista aprovada;
- regras de negócio que não sejam necessárias para este escopo;
- estrutura geral do projeto ou convenções arquiteturais;
- configurações SMTP, providers ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower;
- dados existentes por remoção, substituição ou atualização automática;
- campos, relações ou comportamentos não aprovados.

Não realizar refatorações amplas, mudanças de dependências ou introdução de infraestrutura sem necessidade comprovada e aprovação.

Interprete **“somente um SMTP padrão”** como restrição para não adicionar, duplicar ou modificar configurações SMTP, providers ou integrações de e-mail. Este trabalho não deve criar notificações.

## 13. Sugestões de melhoria a avaliar no plano

Apresente as opções abaixo como recomendações, não como decisões automaticamente aprovadas:

- Verificar se os módulos podem reutilizar um mecanismo de auditoria já existente, evitando implementações divergentes.
- Considerar uma classe-base ou mixin compartilhado apenas se o projeto já o adotar ou se a mudança for localizada, necessária e não ampliar o impacto para módulos não solicitados.
- Usar o modelo de usuário configurado em Django em vez de acoplar os módulos a um nome de classe presumido.
- Reavaliar o uso de `on_delete=models.CASCADE` em campos de auditoria, para que excluir um usuário não apague registros de parâmetros ou evidências históricas.
- Preferir validação de serviço ou hook do Admin existente para atribuir usuários, em vez de aceitar valores dos formulários.
- Manter os campos de auditoria visualmente somente leitura, sem tratar a interface como mecanismo de segurança.
- Evitar migrations quando a mudança for somente de disposição dos campos no Admin.
- Testar as diferenças entre os grupos de módulos com parâmetros e casos de teste direcionados, reduzindo o risco de adicionar campos em excesso.

## 14. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Lista dos módulos que realmente foram alterados e dos que já atendiam aos requisitos.
3. Resumo técnico das mudanças.
4. Relação dos arquivos criados ou modificados, com justificativa.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Como foram aplicados `created_by`, `updated_by`, `created_at` e `updated_at`.
7. Como foram tratados modelo de usuário e `on_delete`.
8. Quais timestamps foram movidos e em quais módulos.
9. Como foi reposicionado **Ativo** em `addresses`.
10. Testes e comandos executados, com resultados reais.
11. Pendências, riscos e comandos ainda necessários.
12. Confirmação explícita de que autenticação, permissões globais, outros apps, SMTP e infraestrutura fora do escopo não foram alterados.