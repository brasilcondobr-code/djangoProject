# Prompt técnico de implementação — Ajustes nos módulos do domínio `condominium`

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente os ajustes solicitados nos módulos `condominium`, `typescollaborator` e `collaborator`, pertencentes ao app `condominium` do projeto BrasilCondo.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de modelos, campos, formulários, abas, serviços, views ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas controladas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Se houver decisão essencial de domínio ou risco de dados sem resposta, formule perguntas objetivas e aguarde esclarecimento antes de implementar a parte afetada.

## 1. Objetivo e escopo

Implementar somente as alterações abaixo, preservando o CRUD, os dados, as permissões e as regras de negócio existentes:

1. No módulo `condominium`, posicionar o campo **Ativo** imediatamente abaixo de **Logotipo** na aba **Principal**.
2. No módulo `typescollaborator`, criar ou ajustar a aba **Auditoria** para apresentar:
   - `created_by`;
   - `updated_by`;
   - `created_at`;
   - `updated_at`.
3. No módulo `collaborator`, criar ou ajustar a aba **Auditoria** imediatamente depois da aba **Antecedentes**, com os mesmos quatro campos.

As alterações de posição e organização dos campos são de apresentação, salvo se a inspeção comprovar que é necessário alterar o esquema do banco. Não introduza algoritmos, estruturas de dados, serviços ou abstrações sem necessidade funcional comprovada.

## 2. Requisitos por módulo

### 2.1 `condominium` — Condomínios

- Mantenha o campo funcional **Ativo** com seu nome técnico atual — por exemplo, `is_active`, se confirmado no código.
- Na aba **Principal**, posicione **Ativo** imediatamente abaixo de **Logotipo**.
- Preserve os demais campos, sua ordem e seu comportamento atual.
- Não altere o modelo ou crie migration somente para reposicionar o campo no formulário/Admin.

### 2.2 `typescollaborator` — Tipos de Colaboradores

Criar ou ajustar a aba **Auditoria**, contendo os campos abaixo, caso já existam ou sejam aprovados após inspeção:

| Campo | Rótulo | Comportamento |
|---|---|---|
| `created_by` | Usuário que criou o registro | Preenchido pelo servidor na criação; somente leitura na interface; imutável após a criação |
| `updated_by` | Usuário de atualização | Preenchido pelo servidor após uma edição bem-sucedida; somente leitura na interface |
| `created_at` | Criado em | Preenchido automaticamente na criação |
| `updated_at` | Atualizado em | Atualizado automaticamente nas alterações |

Se `created_at` e `updated_at` estiverem atualmente na aba **Principal**, mova-os visualmente para **Auditoria**, sem alterar seu tipo, nulabilidade ou comportamento automático.

### 2.3 `collaborator` — Colaboradores

Criar ou ajustar a aba **Auditoria** imediatamente depois da aba **Antecedentes**, contendo:

| Campo | Rótulo | Comportamento |
|---|---|---|
| `created_by` | Usuário que criou o registro | Preenchido pelo servidor na criação; somente leitura na interface; imutável após a criação |
| `updated_by` | Usuário de atualização | Preenchido pelo servidor após uma edição bem-sucedida; somente leitura na interface |
| `created_at` | Criado em | Preenchido automaticamente na criação |
| `updated_at` | Atualizado em | Atualizado automaticamente nas alterações |

Não adicione `is_active`, `status` ou outros campos a este módulo por inferência. Se os campos de auditoria já existirem, reutilize-os, sem duplicar atributos, relações ou mecanismos compartilhados.

## 3. Regras de auditoria e segurança

- Obtenha o usuário autenticado no servidor a partir da requisição e do fluxo existente.
- Atribua `created_by` na criação e preserve esse usuário durante as edições.
- Atribua `updated_by` após uma edição concluída com sucesso, conforme o padrão do projeto.
- Nunca confie em valores de `created_by` ou `updated_by` enviados pelo navegador.
- Mantenha os campos de auditoria somente leitura na interface, sem tratar a interface como mecanismo de segurança.
- Preserve o comportamento automático de `created_at` e `updated_at`.
- O exemplo de usuário `ocpcps` é apenas ilustrativo: não o fixe, não o use como valor padrão e não crie dependência de uma conta específica.
- Confirme se `updated_by` deve permanecer vazio até a primeira edição ou receber valor também na criação, seguindo o padrão real do projeto.
- Não altere autenticação nem permissões globais para registrar autoria.

### Modelo de usuário e exclusão

A solicitação sugere `ForeignKey` para `users` com `on_delete=models.CASCADE`. Antes de criar ou alterar relações:

- confirme `AUTH_USER_MODEL`, a classe de usuário real e as relações já utilizadas;
- inspecione os tipos, nulabilidade, migrations e políticas `on_delete` dos campos existentes;
- avalie se excluir um usuário poderia apagar registros de negócio ou seu histórico de auditoria;
- não presuma que a classe de usuário se chama `users`;
- não introduza `CASCADE` sem avaliar seu impacto.

Se a política sugerida divergir do padrão do projeto ou puder apagar registros de negócio, apresente a evidência e solicite uma decisão antes de alterar ou criar a relação.

## 4. Escopo técnico e restrições

- Reutilize formulários, Admin, serviços, views, templates, widgets e mecanismos de abas existentes.
- Confirme como o projeto implementa abas no Django Admin/Jazzmin. Não presuma que a versão instalada ofereça abas sem configuração adicional.
- Crie ou altere um `ModelForm`, service, signal, view, template ou JavaScript somente se a inspeção demonstrar necessidade.
- Os campos de auditoria não exigem máscaras. Não adicione máscaras ou JavaScript desnecessários.
- Configure rótulos, `help_text`, placeholders e mensagens de erro somente quando forem úteis e coerentes com o projeto.
- Centralize a atribuição de autoria na camada já adotada; evite duplicar lógica entre Admin, forms e views.
- Crie migrations somente para mudanças reais no esquema. Reorganizar fieldsets ou abas não deve, por si só, gerar migration.
- Mantenha as operações CRUD síncronas. Não introduza Celery, RabbitMQ, Flower, RQ ou filas para preencher campos de auditoria.
- Não altere autenticação, permissões, outros apps, regras fora do escopo, SMTP, integrações ou infraestrutura global.
- Não faça refatorações amplas nem alterações de dependências.
- Siga PEP 8, SRP, Separation of Concerns, Clean Code, segurança, auditabilidade e logging estruturado conforme compatíveis com os padrões existentes.
- Use algoritmos, estruturas de dados e padrões de projeto somente se forem necessários para resolver um problema concreto. Este escopo, por si só, não exige algoritmos ou estruturas de dados especializados.

## 5. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do repositório, as configurações Django, as versões relevantes e o caminho real do app `condominium`.
2. Localize os arquivos reais de models, forms, Admin, views, URLs, templates, JavaScript, services, migrations e testes dos três módulos.
3. Para cada módulo, registre:
   - classe e arquivo reais;
   - presença, tipo e origem de `created_by`, `updated_by`, `created_at` e `updated_at`;
   - existência de classes-base, mixins ou mecanismos compartilhados de auditoria;
   - configuração e ordem atual das abas ou fieldsets;
   - posição atual de **Logotipo** e **Ativo** em `condominium`;
   - posição atual da aba **Antecedentes** em `collaborator`;
   - fluxos de criação e edição que precisam atribuir os usuários de auditoria.
4. Confirme como o sistema obtém o usuário autenticado nos fluxos existentes.
5. Confirme o modelo de usuário, `AUTH_USER_MODEL`, as relações de auditoria e as políticas `on_delete`.
6. Verifique se os CRUDs são exclusivamente administrados pelo Django Admin/Jazzmin ou se existem interfaces próprias que também precisam ser preservadas.
7. Examine migrations e testes relevantes, sem alterar arquivos, dados ou aplicar migrations.
8. Diferencie fatos verificados no código de hipóteses e recomendações.
9. Registre comandos de diagnóstico executados e seus resultados reais, se houver.
10. Não implemente mudanças durante esta etapa.

Apresente um diagnóstico conciso contendo:

- raiz, apps e arquivos relevantes;
- estado atual dos três módulos;
- campos e mecanismos de auditoria existentes;
- organização das abas e posições atuais;
- convenções reais de usuário, auditoria e Admin/Jazzmin;
- migrations necessárias ou desnecessárias;
- riscos para dados e decisões pendentes.

## 6. Etapa 2 — Plano

Com base na inspeção, apresente um plano antes de implementar, incluindo:

1. Alterações propostas para cada módulo e as evidências observadas.
2. Arquivos a criar ou modificar e a justificativa.
3. Campos de auditoria existentes, herdados, reutilizados ou que precisariam ser adicionados.
4. Estratégia para preencher `created_by` e `updated_by` em todos os fluxos de criação e edição identificados.
5. Modelo de usuário confirmado e avaliação da política `on_delete`.
6. Organização das abas e dos campos em cada módulo.
7. Necessidade ou não de forms, services, signals, views, templates ou JavaScript.
8. Migrations necessárias, se houver, e estratégia para preservar os dados.
9. Testes a adicionar ou atualizar.
10. Confirmação de que autenticação, permissões, SMTP, outros apps e infraestrutura permanecerão inalterados.
11. Decisões pendentes que bloqueiam a implementação.

Não avance para a implementação enquanto houver uma decisão essencial sobre autoria, política de exclusão ou preservação de dados sem resposta. Se uma convenção documentada e aprovada no projeto resolver a questão, registre a evidência no plano.

## 7. Etapa 3 — Implementação

Após a inspeção, aprovação do plano e resolução das decisões bloqueantes:

1. Em `condominium`, posicione **Ativo** imediatamente abaixo de **Logotipo** na aba **Principal**, preservando os demais campos.
2. Em `typescollaborator`, apresente a aba **Auditoria** com os campos solicitados e mova visualmente `created_at` e `updated_at` da aba **Principal**, caso estejam nela.
3. Em `collaborator`, apresente a aba **Auditoria** imediatamente depois de **Antecedentes**, com os campos solicitados.
4. Reutilize campos e mecanismos de auditoria existentes, sem duplicação.
5. Atribua `created_by` pelo servidor na criação, preserve-o nas edições e atualize `updated_by` após edições bem-sucedidas.
6. Preserve o comportamento automático atual dos timestamps.
7. Garanta que valores de auditoria enviados pelo navegador não substituam os valores definidos pelo servidor.
8. Preserve o fluxo CRUD e as permissões existentes.
9. Crie migrations somente se houver uma mudança aprovada e necessária no esquema.
10. Não altere outros módulos ou apps.

## 8. Etapa 4 — Validação

Adicione ou atualize testes conforme o padrão do repositório. Cubra, quando aplicável:

- posição de **Ativo** abaixo de **Logotipo**;
- presença e ordem das abas **Auditoria** nos dois módulos;
- movimento visual dos timestamps em `typescollaborator`, sem alteração de schema quando não necessária;
- criação com `created_by` derivado do usuário autenticado;
- preservação de `created_by` em edições;
- atualização de `updated_by` em edições bem-sucedidas;
- rejeição ou ignorância de valores de auditoria enviados pelo cliente;
- comportamento automático de `created_at` e `updated_at`;
- funcionamento dos fluxos CRUD e ausência de regressões.

Execute e informe somente resultados reais:

- testes direcionados aos módulos alterados;
- verificação do Django com `python manage.py check`;
- verificação de migrations com `python manage.py makemigrations --check --dry-run`;
- inspeção das migrations, quando houver alteração de schema;
- revisão do diff para confirmar que as alterações ficaram limitadas ao escopo aprovado.

Se algum comando não puder ser executado, informe o motivo e a validação necessária. Não declare testes ou comandos como aprovados se não tiverem sido executados. Não aplique migrations em produção.

## 9. Critérios de aceite

- Em `condominium`, **Ativo** aparece imediatamente abaixo de **Logotipo** na aba **Principal**.
- `typescollaborator` possui uma aba **Auditoria** com os campos solicitados.
- `collaborator` possui uma aba **Auditoria** imediatamente depois de **Antecedentes**.
- `created_by` é atribuído na criação e permanece imutável durante as edições.
- `updated_by` é atribuído pelo servidor após edições bem-sucedidas.
- Os campos de auditoria são somente leitura na interface e não podem ser controlados por requisições manipuladas.
- `created_at` e `updated_at` mantêm o comportamento automático existente.
- O CRUD, as permissões e os demais fluxos continuam funcionando.
- Não há migrations desnecessárias para mudanças exclusivamente visuais.
- A verificação `python manage.py check` não apresenta erros atribuíveis às alterações, quando executada.
- As migrations necessárias preservam os dados e seguem os padrões do projeto.
- Testes e comandos são relatados com resultados reais.
- Não há alterações fora do escopo aprovado.

## 10. Entrega final

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações por módulo.
3. Lista dos arquivos criados ou modificados e justificativa.
4. Campos de auditoria existentes, reutilizados ou adicionados.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Como foram preenchidos `created_by` e `updated_by` e tratada a política `on_delete`.
7. Como foram organizadas as abas e posicionados os campos.
8. Testes e comandos executados, com resultados reais.
9. Pendências e riscos remanescentes.
10. Confirmação explícita de que autenticação, permissões, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.