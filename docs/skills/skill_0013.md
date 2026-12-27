# Prompt técnico de implementação — Auditoria e organização dos módulos de `residents`

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes nos módulos `condominiumunit`, `resident`, `vehicle`, `emergency`, `animal`, `visitor`, `realestateagency` e `documents`, no app **`residents`** do projeto **BrasilCondo**.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, modelos, campos, relações, formulários, abas, serviços ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não modifique arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Se houver uma decisão essencial sem resposta, formule perguntas objetivas e aguarde esclarecimento antes de alterar o comportamento afetado.

## 1. Objetivo e escopo

Ajustar a organização das abas e os campos de auditoria nos seguintes módulos:

| Módulo | Alteração solicitada |
|---|---|
| `condominiumunit` — Unidades | Criar aba **Auditoria**; apresentar `created_by`, `updated_by`, `created_at` e `updated_at`; mover visualmente `created_at` e `updated_at` da aba Principal para Auditoria. |
| `resident` — Moradores | Mover **Ativo** da aba Auditoria para a aba **Principal**, imediatamente após **Residente**. |
| `vehicle` — Veículos | Criar aba **Auditoria** com os quatro campos; mover visualmente os timestamps da aba Principal para Auditoria. |
| `emergency` — Emergências | Criar aba **Auditoria** com os quatro campos; mover visualmente os timestamps da aba Principal para Auditoria. |
| `animal` — Animais | Criar aba **Auditoria** com os quatro campos; mover visualmente os timestamps da aba Principal para Auditoria. |
| `visitor` — Visitantes | Criar aba **Auditoria** depois de **Restrições**, incluindo os quatro campos. A posição atual dos timestamps deve ser inspecionada; se movê-los exigir decidir uma organização não explicitada, registre a pendência no plano. |
| `realestateagency` — Imobiliárias | Criar aba **Auditoria** com os quatro campos; mover visualmente os timestamps da aba Principal para Auditoria. Alterar o valor padrão solicitado de **Ativo** para `False` e apresentar opções **Yes/No**, após esclarecer a forma de widget. |
| `documents` — Documentos | Criar aba **Auditoria** com os quatro campos; mover visualmente os timestamps da aba Principal para Auditoria. |

Mantenha as mudanças limitadas a esses módulos. Não faça refatorações amplas nem altere outros apps, autenticação, permissões globais, regras de negócio não relacionadas ou configurações de infraestrutura.

## 2. Requisitos de auditoria

### 2.1 `created_by` — Usuário que criou o registro

- Deve identificar o usuário autenticado que criou originalmente o registro.
- Deve ser atribuído pelo servidor durante a criação.
- Deve permanecer imutável nas edições.
- Deve ser apresentado como somente leitura na interface.
- Valores enviados pelo navegador para esse campo devem ser ignorados.
- `ocpcps` é apenas um exemplo: não o fixe, não o use como valor padrão e não crie dependência de uma conta específica.

### 2.2 `updated_by` — Usuário da última atualização

- Deve identificar o usuário autenticado responsável pela última edição bem-sucedida.
- Deve ser atribuído pelo servidor, nunca confiado ao navegador.
- Deve ser apresentado como somente leitura na interface.
- Confirme se o padrão do projeto o deixa vazio até a primeira edição ou o preenche também na criação. Não decida isso por suposição.

### 2.3 `created_at` e `updated_at`

Quando os campos existirem ou forem aprovados:

- `created_at` deve preservar o comportamento de preenchimento automático na criação, conforme o padrão real do modelo;
- `updated_at` deve preservar a atualização automática em alterações;
- campos gerenciados pelo sistema não devem ser editáveis nem controláveis por valores enviados pelo navegador;
- reorganizar um campo entre abas é uma alteração visual: não altere seu tipo, nome, nulabilidade ou comportamento automático apenas para movê-lo.

Confirme se os campos são definidos diretamente ou herdados de uma classe-base, mixin ou mecanismo compartilhado. Não duplique campos ou mecanismos existentes.

## 3. Divergências que precisam ser resolvidas

Não resolva silenciosamente as questões abaixo. Apresente evidências do código no diagnóstico e registre no plano como cada questão será tratada. Se a inspeção não fornecer uma resposta segura, solicite esclarecimento antes de implementar o comportamento conflitante.

### 3.1 `on_delete`: instruções incompatíveis

A especificação fornecida combina `on_delete=models.CASCADE` com `SET_NULL`. São políticas diferentes e não podem ser aplicadas simultaneamente. Além disso, `SET_NULL` exige que a relação aceite `NULL`, normalmente com `null=True`.

Durante a inspeção:

- confirme `AUTH_USER_MODEL` e o modelo de usuário efetivamente usado;
- examine as relações de auditoria existentes e suas políticas de exclusão;
- avalie se apagar um usuário poderia apagar registros de negócio ou seu histórico de autoria;
- não altere relações existentes nem crie novas relações de usuário com `CASCADE` ou `SET_NULL` sem avaliar os efeitos;
- se a política correta não estiver documentada nem estabelecida por um padrão aprovado, solicite decisão antes de alterar os models ou criar migrations.

Como recomendação a avaliar, `SET_NULL` com campo anulável pode preservar o registro de negócio se um usuário for excluído, mas deixa de identificar a pessoa associada. `PROTECT` ou outra política pode preservar a autoria, mas restringir a exclusão do usuário. Apresente as consequências; não trate a recomendação como decisão aprovada.

### 3.2 Semântica de `created_by` e `updated_by`

`created_by` não deve ser sobrescrito depois da criação. Se os requisitos ou o código atual indicarem que o usuário é atualizado também durante edições, isso conflita com o significado de autor original. Confirme se:

- `created_by` preserva o autor original; e
- `updated_by` registra o último usuário que editou o registro.

Não altere essa semântica nem crie campos adicionais por inferência.

### 3.3 Datas na aba de visitantes

Para `visitor`, foi pedida uma aba **Auditoria** depois de **Restrições**, com os quatro campos, mas não foi explicitado se `created_at` e `updated_at` devem ser movidos da aba Principal.

Inspecione a disposição atual. Se os timestamps estiverem na aba Principal, registre a diferença e peça confirmação antes de movê-los, caso a organização desejada não possa ser deduzida de uma convenção já aprovada.

### 3.4 Campo Ativo de `realestateagency`

O requisito pede um campo booleano com padrão `False` e opções **Yes/No**, mas não define se o widget deve ser checkbox, rádio ou seletor.

- Confirme o tipo do campo no model e os widgets usados em módulos semelhantes.
- Preserve o tipo booleano do model, se compatível.
- Esclareça se **Yes/No** deve ser uma apresentação como `Select`/`RadioSelect` ou se o checkbox existente é o padrão aprovado.
- Avalie o impacto de mudar o valor padrão para registros criados depois da migration. Não altere os valores dos registros existentes automaticamente.
- Não adicione uma string como tipo de dado para representar um booleano.

### 3.5 Campos já existentes ou herdados

Confirme, módulo a módulo, se os campos de auditoria e o campo **Ativo** já existem, são herdados ou têm nomes equivalentes. Não crie campos, relações, migrations, forms ou sinais duplicados.

## 4. Princípios de implementação

- Reutilize a arquitetura, os formulários, o Admin/Jazzmin e os componentes existentes.
- Confirme como as abas são implementadas na versão instalada do Django e do Jazzmin. Não presuma que o Jazzmin, isoladamente, forneça abas de formulário.
- Atribua os usuários de auditoria no servidor, usando o usuário autenticado da requisição e os fluxos já existentes.
- Proteja a auditoria contra requisições manipuladas; `readonly_fields` na interface, por si só, não substitui a proteção no servidor.
- Preserve CRUD, validações, permissões e comportamento dos módulos.
- Crie ou altere forms, services, signals, views, URLs, templates ou JavaScript somente se a inspeção demonstrar necessidade.
- Não introduza Celery, RabbitMQ, RQ, Flower ou execução assíncrona para atribuição síncrona de auditoria.
- Não altere SMTP, providers ou integrações de e-mail. Interprete **“somente um SMTP padrão”** como restrição para não adicionar, duplicar ou modificar configurações de e-mail.
- Aplique PEP 8, SRP, Separation of Concerns, Clean Code, validação defensiva, segurança, auditabilidade e logging estruturado conforme compatíveis com o projeto.
- Use algoritmos, estruturas de dados ou Design Patterns somente se resolverem um problema concreto. Este escopo de auditoria e organização do Admin, por si só, não exige estruturas ou algoritmos especializados.

## 5. Etapa 1 — Inspeção

Antes de modificar arquivos:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e o caminho real do app `residents`.
2. Confirme a existência dos oito módulos e localize seus models, migrations, forms, Admin, services, views, templates, JavaScript e testes, quando existirem.
3. Para cada módulo, registre:
   - classe e arquivo reais;
   - campos de auditoria existentes, respectivos tipos, nulabilidade e origem;
   - campos herdados de classes-base ou mixins;
   - abas, fieldsets e ordem atuais;
   - localização atual de `created_at` e `updated_at`;
   - posição do campo funcional **Residente** e de **Ativo** em `resident`;
   - posição da aba **Restrições** em `visitor`;
   - tipo, default e widget atuais de **Ativo** em `realestateagency`;
   - como criação e edição atribuem os usuários de auditoria.
4. Confirme `AUTH_USER_MODEL`, relações com usuário e políticas `on_delete`.
5. Examine como o projeto implementa abas e campos somente leitura no Django Admin/Jazzmin.
6. Confirme se há fluxos além do Admin que também criam ou editam esses modelos. A atribuição de auditoria deve cobrir os fluxos existentes, não apenas a tela administrativa, quando isso for compatível com a arquitetura.
7. Verifique migrations e possíveis impactos em dados sem alterá-los. Não aplique migrations durante esta etapa.
8. Execute verificações iniciais apenas se o ambiente permitir e registre os comandos e resultados reais.
9. Não edite arquivos nem altere dados durante a inspeção.

Apresente um diagnóstico conciso com:

- raiz, app e arquivos relevantes;
- inventário dos oito módulos e seu estado atual;
- campos de auditoria existentes, herdados ou ausentes;
- organização atual das abas e dos campos;
- convenções de usuário, auditoria, forms e Admin/Jazzmin;
- riscos para dados e migrations;
- divergências e decisões que precisam de esclarecimento.

## 6. Etapa 2 — Plano

Com base na inspeção, apresente um plano antes de implementar, contendo:

1. Módulos que realmente precisam de alteração e evidências observadas.
2. Arquivos a criar ou modificar e a justificativa.
3. Campos de auditoria existentes, herdados, reutilizados ou que precisariam ser adicionados.
4. Estratégia para atribuir `created_by` e `updated_by` no servidor e proteger esses campos.
5. Modelo de usuário confirmado e decisão ou pendência sobre `on_delete` e nulabilidade.
6. Organização das abas e disposição de cada módulo conforme a seção 1.
7. Tratamento específico dos timestamps em `visitor`.
8. Estratégia para o campo **Ativo** em `realestateagency`, incluindo o widget Yes/No e o default.
9. Necessidade ou não de forms, services, signals, views, templates e JavaScript, justificada pelo código.
10. Migrations necessárias e estratégia de preservação dos dados.
11. Testes a adicionar ou atualizar.
12. Confirmação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo permanecerão inalterados.
13. Decisões pendentes que bloqueiam a implementação.

**Não avance para a implementação enquanto uma decisão essencial sobre autoria, política de exclusão, timestamps de `visitor` ou apresentação de Ativo permanecer sem resposta**, salvo se o código ou uma regra de domínio aprovada resolver claramente a questão.

## 7. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes:

### 7.1 Models e persistência

- Altere models somente quando a inspeção confirmar que isso é necessário e o plano aprovado incluir a alteração.
- Reutilize campos ou mecanismos compartilhados de auditoria quando forem compatíveis.
- Não duplique campos, relações, signals, mixins ou mecanismos de auditoria.
- Mantenha `created_by` imutável depois da criação.
- Atualize `updated_by` após uma edição bem-sucedida, usando o usuário autenticado no servidor.
- Preserve o comportamento automático de `created_at` e `updated_at`.
- A mudança de aba, isoladamente, não deve gerar migration.
- Em `realestateagency`, ajuste o default para `False` somente conforme aprovado. Não modifique os registros já existentes para aplicar o novo padrão.
- Não remova, substitua ou sobrescreva dados existentes.

### 7.2 Forms e validação

- Atualize forms apenas se o fluxo existente precisar deles.
- Não inclua os campos de auditoria como dados editáveis enviados pelo cliente.
- Apresente campos de auditoria como somente leitura, conforme o padrão encontrado.
- Atribua `created_by` apenas na criação e preserve seu valor em edições.
- Atribua `updated_by` após uma edição válida e bem-sucedida.
- Não aceite valores enviados pelo navegador para os campos de auditoria ou timestamps.
- Preserve validações, rótulos e mensagens existentes.
- Configure placeholders, widgets, `help_text` e erros somente quando forem pertinentes; não crie máscaras para campos de auditoria.

### 7.3 Admin/Jazzmin e organização das abas

- Reutilize o mecanismo de abas encontrado no projeto.
- Em `condominiumunit`, `vehicle`, `emergency`, `animal`, `realestateagency` e `documents`, apresente os campos de auditoria na aba **Auditoria** e mova visualmente os timestamps da aba Principal conforme solicitado.
- Em `resident`, mova **Ativo** para a aba **Principal**, imediatamente após **Residente**, mantendo os demais campos e sua ordem sempre que possível.
- Em `visitor`, crie a aba **Auditoria** depois de **Restrições** e apresente os quatro campos, aplicando a decisão aprovada sobre a disposição atual dos timestamps.
- Em `realestateagency`, apresente **Ativo** como booleano com o widget Yes/No aprovado e default `False`.
- Preserve os demais campos, a ordem das abas e as permissões existentes.
- Não crie uma interface paralela se o Admin/Jazzmin atual atender ao requisito.

### 7.4 Arquitetura, segurança e escopo

- Use Service Layer, signals, mixins ou componentes compartilhados apenas quando já adotados ou justificados pelo fluxo real.
- Mantenha a implementação proporcional ao escopo.
- Não introduza Celery, RabbitMQ, RQ, Flower, filas ou processamento assíncrono.
- Não altere autenticação, permissões globais, outros apps, SMTP, Docker ou infraestrutura.
- Não faça refatorações amplas nem alterações de dependências.

### 7.5 Migrations

Crie migrations somente quando houver alteração real de schema. Quando necessárias, elas devem:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar registros existentes;
- avaliar nulabilidade, relações e dados preexistentes;
- evitar alterações destrutivas;
- seguir as convenções do repositório e ser compatíveis com Django e PostgreSQL;
- não ser aplicadas em produção.

Uma reorganização visual de fieldsets ou abas não deve, por si só, gerar migration.

## 8. Etapa 4 — Validação

Adicione ou atualize testes conforme o padrão do projeto. Cubra, quando aplicável:

- `created_by` preenchido pelo servidor na criação e preservado nas edições;
- `updated_by` preenchido após edição bem-sucedida;
- proteção contra valores de auditoria enviados pelo cliente;
- comportamento automático de `created_at` e `updated_at`;
- ausência de campos de auditoria duplicados;
- disposição das abas e dos campos em cada módulo;
- posição de **Ativo** depois de **Residente** em `resident`;
- aba **Auditoria** depois de **Restrições** em `visitor`;
- disposição dos timestamps de `visitor` conforme decisão aprovada;
- widget e default `False` de **Ativo** em `realestateagency`;
- manutenção do CRUD, validações e permissões existentes;
- migrations, somente se houver alteração de schema.

Execute e informe **somente resultados reais**:

- testes dos módulos alterados e, quando viável, testes pertinentes do app `residents`;
- `python manage.py check`;
- `python manage.py makemigrations --check`;
- inspeção das migrations e do plano de aplicação, se houver;
- revisão do diff para confirmar que somente o escopo aprovado foi alterado.

Não declare testes ou comandos como aprovados se não tiverem sido executados. Se um comando não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração.

## 9. Critérios de aceite

- Os módulos corretos foram confirmados no repositório.
- O CRUD existente continua funcionando.
- `created_by` é atribuído pelo servidor e permanece imutável.
- `updated_by` é atribuído pelo servidor após edição, conforme o padrão aprovado.
- Campos de auditoria e timestamps não podem ser controlados pelo navegador.
- A aba **Auditoria** e os campos são organizados conforme o escopo aprovado.
- Em `resident`, **Ativo** aparece na aba Principal imediatamente após **Residente**.
- Em `visitor`, **Auditoria** aparece depois de **Restrições**.
- Em `realestateagency`, **Ativo** permanece booleano, tem default `False` conforme aprovado e é apresentado com o widget Yes/No definido no plano.
- Migrations, se necessárias, preservam os dados existentes e não são criadas para mudanças exclusivamente visuais.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo permanecem inalterados.

## 10. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Módulos alterados e módulos que já atendiam aos requisitos.
3. Resumo técnico das mudanças e relação dos arquivos criados ou modificados.
4. Campos de auditoria reutilizados ou adicionados e como `created_by`/`updated_by` são atribuídos.
5. Decisão sobre o modelo de usuário, `on_delete` e nulabilidade.
6. Organização das abas e dos timestamps em cada módulo.
7. Tratamento do campo **Ativo** em `resident` e `realestateagency`.
8. Migrations criadas, se houver, e estratégia de preservação dos dados.
9. Testes e comandos executados, com resultados reais.
10. Pendências e riscos remanescentes.
11. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.