# Prompt de implementação — “12. Contas a Pagar” (`accountsPayable`)

Atue como engenheiro(a) de software sênior com experiência em Python, Django, PostgreSQL, Django Admin/Jazzmin e engenharia de software. Analise e implemente o módulo **“12. Contas a Pagar” (`accountsPayable`)**, no app **`financial`** do projeto **BrasilCondo**, respeitando a arquitetura, as convenções e as regras de domínio confirmadas no repositório.

**O código atual e as decisões de domínio aprovadas são as fontes de verdade. Inspecione o repositório antes de propor ou alterar arquivos.** Não presuma caminhos, nomes de modelos, campos, relações, permissões, interfaces ou comportamentos que não tenham sido confirmados.

Divida o trabalho em quatro etapas: **Inspeção, Plano, Implementação e Validação**. Não altere arquivos durante a inspeção. Apresente o diagnóstico e o plano antes de implementar. Se faltar uma decisão essencial de domínio, registre a pendência e aguarde esclarecimento antes de implementar o comportamento conflitante.

## 1. Objetivo e escopo

Implementar o CRUD de Contas a Pagar pelo fluxo atual do app `financial`, incluindo:

- cadastro, consulta, edição e exclusão conforme as regras de status aprovadas;
- cálculo e validação de valores financeiros no servidor;
- registro e consulta de pagamentos associados;
- ações administrativas **“Atualizar Contas a Pagar”** e **“Efetuar Pagamento”**, depois de esclarecidas as regras;
- auditoria de criação e atualização;
- interface compatível com Django Admin/Jazzmin ou com outro fluxo já existente no projeto.

As validações de domínio devem ocorrer no servidor. Admin, formulários, widgets, JavaScript e máscaras podem melhorar a experiência, mas não substituem a validação no backend nem a integridade do banco.

O requisito de associar pagamentos a uma conta a pagar precisa ser confirmado em relação aos modelos existentes. **Não crie modelos, relações, views ou endpoints por inferência.**

## 2. Contexto técnico a confirmar

As informações fornecidas indicam, como contexto inicial:

- Projeto: **BrasilCondo**.
- App: **`financial`**.
- Módulo: **`accountsPayable`**, apresentado como “12. Contas a Pagar”.
- Tecnologias possíveis: Python, Django, PostgreSQL, Django Admin/Jazzmin e Docker.
- O projeto pode utilizar DDD, Service Layer, Clean Architecture, Celery, RabbitMQ e Flower.

Confirme caminhos, versões, dependências, arquitetura e padrões diretamente no repositório. Reutilize os componentes existentes quando adequados. Não introduza Celery, RabbitMQ, RQ, Flower, provedores externos ou infraestrutura assíncrona para CRUD e ações síncronas sem requisito aprovado que justifique essa necessidade.

## 3. Campos solicitados

Os nomes abaixo são os informados inicialmente. Confirme no código os nomes reais, tipos, relações, nulabilidade, escolhas, `on_delete` e convenções antes de criar ou modificar campos.

### 3.1 Aba “Principal”

#### `condominium` — Condomínio

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível já utilizado pelo projeto.
- Relação informada: `ForeignKey` para o modelo `condominium`, com `on_delete=models.CASCADE` e `related_name="condominium"`.
- Deve apresentar condomínios cadastrados.

Confirme a classe real, o app e a relação correta. Avalie os efeitos de exclusão em cascata sobre registros financeiros. Não copie automaticamente o nome do modelo, `related_name` ou `on_delete` informado.

#### `paymaster` — Entidade pagadora

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível.
- Relação informada: `ForeignKey` para `entity`, com `on_delete=models.CASCADE` e `related_name="personalities"`.
- Deve apresentar entidades cadastradas.

Confirme o modelo real e se a entidade pagadora precisa pertencer ou estar associada ao condomínio selecionado. Se essa relação for exigida pelo domínio, valide-a no servidor; não confie somente nas opções do formulário.

#### `financialOperations` — Operação financeira

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível.
- Relação informada: `ForeignKey` para `financialtransaction`, com `on_delete=models.CASCADE` e `related_name="parameters"`.
- Deve apresentar operações financeiras cadastradas.

Confirme o modelo real, o significado da relação e sua compatibilidade com os lançamentos de pagamento descritos adiante.

#### `title` — Título

- Campo obrigatório.
- Texto alfanumérico com até 255 caracteres.

#### `paymentDate` — Data do pagamento

- Campo obrigatório, do tipo `DateField`.
- Usar widget de calendário.
- A solicitação pede apresentar a data atual ao incluir um registro.

O nome do campo sugere a data em que o pagamento ocorreu, mas a ação de pagamento também tem `creditDate`, enquanto o título e as regras tratam o registro como uma obrigação a pagar. **Confirme a semântica de `paymentDate` antes de implementá-lo.** Não use a data atual como valor padrão definitivo se isso significar registrar como pago algo que ainda não foi pago.

#### `dueDate` — Data de vencimento

- Campo obrigatório, do tipo `DateField`.
- Usar widget de calendário.
- A solicitação pede apresentar a data atual ao incluir um registro.

Confirme se a data atual é um valor inicial editável ou se há uma regra de preenchimento diferente. A semântica de vencimento também determina os estados “A vencer” e “Vencido”; não a presuma.

#### `scope` — Competência

- Competência informada como mês e ano.
- Tipo inicialmente sugerido: `DateField`.
- Widget desejado: seletor mensal, como `input_type="month"`, se compatível com o formulário e o navegador.
- Na inclusão, apresentar o mês e o ano atuais.
- Exemplo de exibição: `11/2026`.

Confirme como o projeto representa competências mensais. Prefira uma representação canônica compatível com o domínio, como o primeiro dia do mês armazenado como data, se isso seguir os padrões existentes. A entrada e a normalização devem ser validadas no servidor. Não armazene nomes traduzidos dos meses como dado principal, salvo se esse for o padrão do domínio.

#### `documentNumber` — Número do documento

- Campo opcional.
- Texto alfanumérico com até 50 caracteres.

#### Valores e percentuais

Os nomes com `%` não são nomes adequados para atributos Python ou campos Django. Preserve o significado e os rótulos de interface, mas confirme e proponha nomes técnicos válidos, como `discount_percent`, `penalty_percent`, `fees_percent` e `charges_percent`, respeitando as convenções reais do projeto.

Os nomes abaixo são requisitos funcionais iniciais; confirme os existentes antes de criar campos:

| Campo funcional | Tipo informado | Regra informada |
|---|---|---|
| `originalValue` — Valor original | Decimal opcional; 14 dígitos, 2 casas decimais | Valor principal antes de descontos, multa, juros e encargos |
| `%discount` — Percentual de desconto | Decimal opcional; 4 dígitos, 2 casas decimais | Percentual informado pelo usuário |
| `discountAmount` — Valor do desconto | Decimal opcional; 14 dígitos, 2 casas decimais | Calculado a partir do valor original e do percentual |
| `%penalty` — Percentual de multa | Decimal opcional; 4 dígitos, 2 casas decimais | Percentual informado pelo usuário |
| `fineAmount` — Valor da multa | Decimal opcional; 14 dígitos, 2 casas decimais | Calculado a partir do valor original e do percentual |
| `%fees` — Percentual de juros | Decimal opcional; 4 dígitos, 2 casas decimais | Percentual informado pelo usuário |
| `interestAmount` — Valor dos juros | Decimal opcional; 14 dígitos, 2 casas decimais | Calculado a partir do valor original e do percentual |
| `%charges` — Percentual de encargos | Decimal opcional; 4 dígitos, 2 casas decimais | Percentual informado pelo usuário |
| `chargesAmount` — Valor dos encargos | Decimal opcional; 14 dígitos, 2 casas decimais | Calculado a partir do valor original e do percentual |
| `totalAmount` — Valor total | Decimal opcional; 14 dígitos, 2 casas decimais | Calculado segundo a fórmula de domínio aprovada |
| `balance` — Saldo | Decimal; 14 dígitos, 2 casas decimais | Saldo restante, calculado e controlado pelo servidor |

As fórmulas de valor informadas são:

- Desconto: $$\text{discountAmount} = \text{originalValue} \times \frac{\text{discountPercent}}{100}$$
- Multa: $$\text{fineAmount} = \text{originalValue} \times \frac{\text{penaltyPercent}}{100}$$
- Juros: $$\text{interestAmount} = \text{originalValue} \times \frac{\text{feesPercent}}{100}$$
- Encargos: $$\text{chargesAmount} = \text{originalValue} \times \frac{\text{chargesPercent}}{100}$$

A fórmula fornecida para o total soma todos os componentes, inclusive o desconto:

$$\text{totalAmount} = \text{originalValue} + \text{discountAmount} + \text{fineAmount} + \text{interestAmount} + \text{chargesAmount}$$

Essa fórmula pode estar semanticamente invertida, pois um desconto normalmente reduz o total. **Não escolha silenciosamente entre somar ou subtrair o desconto.** Confirme a regra de domínio e a política de arredondamento antes da implementação.

Requisitos técnicos:

- Usar aritmética decimal para cálculos financeiros; não usar ponto flutuante binário.
- Confirmar se os valores calculados podem ser editados manualmente ou se são sempre derivados.
- Calcular e validar no servidor; JavaScript pode apresentar uma prévia, mas não é fonte de verdade.
- Definir limites e validações de percentuais, valores negativos, valores nulos, zero, precisão e arredondamento conforme o domínio aprovado.
- Se a interface usar máscara monetária sem símbolo, tratar a máscara somente como conveniência de entrada. Converter e validar no servidor usando o formato adotado pelo projeto.

#### `chartOfAccounts` — Plano de contas

- Campo obrigatório.
- Seletor com busca, se houver recurso compatível.
- Relação informada: `ForeignKey` para `chartofaccount`, com `on_delete=models.CASCADE` e `related_name="administrative"`.
- Deve apresentar planos de contas cadastrados.

Confirme o modelo real e a política de exclusão. Não use automaticamente `CASCADE` ou o `related_name` informado para um registro financeiro.

#### `cashAccount` — Conta de caixa

- Campo opcional, informado como `CharField(max_length=20)`.
- A solicitação descreve uma máscara `999.999`, permitindo somente números, e pede apresentar contas de caixa cadastradas.

Há uma inconsistência entre “input com máscara” e “campo com listagem de contas de caixa”. Confirme se o requisito significa:

- uma relação para um cadastro existente de contas caixa; ou
- um código em texto digitado pelo usuário; ou
- outro comportamento do modelo existente.

Não implemente uma relação ou campo de texto baseado apenas nessa descrição. Se for relação, valide no servidor que a conta selecionada é válida para o condomínio, caso essa regra exista no domínio.

#### `balance` — Saldo

- Somente leitura na inclusão e na alteração.
- O cliente não pode enviar um valor que sobrescreva o saldo persistido.
- A solicitação pede inicializar o saldo igual ao total da conta.

A regra deve ser aplicada no servidor. JavaScript pode espelhar o total na interface, mas não pode determinar o valor persistido.

### 3.2 Aba “Pagamento”

A interface solicitada deve apresentar uma tabela responsiva denominada `payments_accountsPayable`, contendo:

- `id`;
- `financialTransaction` — Operação financeira;
- `creditDate` — Data do pagamento;
- `amountCredit` — Valor do pagamento.

A coluna `financialTransaction` deve permanecer em uma linha e ter truncamento somente visual, preservando o texto integral.

Abaixo da tabela, apresentar um formulário para adicionar um pagamento com:

#### `financialTransaction` — Operação financeira do pagamento

- Campo obrigatório, com seletor e busca se houver recurso compatível.
- Relação informada como `ForeignKey` para `Parameters`, com `on_delete=models.CASCADE` e `related_name="financialtransaction"`.

Confirme a classe e o app reais. Não presuma que `Parameters` seja o modelo correto, nem que essa relação seja a mesma coisa que o campo `financialOperations` da conta a pagar.

#### `creditDate` — Data do pagamento

- Campo obrigatório, `DateField`, com widget de calendário.

#### `amountCredit` — Valor do pagamento

- Campo opcional, `DecimalField(max_digits=14, decimal_places=2)`.
- Máscara monetária sem símbolo somente como auxílio visual.

Após a validação e a inclusão do pagamento, a tabela deve ser atualizada sem recarregar a página, se isso for compatível com a arquitetura existente. Toda gravação deve ser revalidada e autorizada no servidor.

A regra informada para saldo é subtrair o pagamento:

$$\text{balance}_{novo} = \text{balance}_{anterior} - \text{amountCredit}$$

Confirme como essa regra interage com múltiplos pagamentos, pagamentos parciais, pagamento excedente, reexecução da requisição e concorrência. Não trate `amountCredit` como valor pago confirmado sem validar os registros anteriores.

**A modelagem de `payments_accountsPayable` precisa ser confirmada.** Inspecione se já existe um modelo ou relacionamento para vários pagamentos por conta a pagar. Não crie uma relação, tabela ou endpoint novo sem evidência no repositório e aprovação no plano.

### 3.3 Aba “Auditoria”

Os campos informados são:

- `is_active`: booleano com padrão `True`;
- `status`: obrigatório, com comprimento máximo 20 e valor inicial informado como `pending`;
- `errorStatus`: texto opcional;
- `created_by`: usuário criador, preenchido no servidor e imutável;
- `updated_by`: usuário da última edição ou ação, preenchido no servidor;
- `created_at`: data e hora automáticas na criação;
- `updated_at`: data e hora automáticas em alterações.

As escolhas inicialmente informadas para `status` são:

| Valor interno informado | Rótulo |
|---|---|
| `pending` | Pendente |
| `YetToBeWon` | A vencer |
| `expired` | Vencido |
| `paid` | Pago |
| `partial` | Parcial |

Confirme se os valores internos e a capitalização correspondem aos padrões do projeto. Não use texto livre se o modelo já possuir choices, enums ou constantes. O cliente não pode escolher diretamente o status inicial nem alterar transições de forma manipulada.

Requisitos de auditoria:

- Obter o usuário exclusivamente da requisição autenticada no servidor.
- `created_by` deve representar o autor original e permanecer imutável.
- `updated_by` deve representar o último usuário que editou ou executou uma ação, conforme decisão de domínio e padrão existente.
- Não confiar em valores de auditoria enviados pelo navegador.
- Confirmar o modelo de usuário e avaliar a política de exclusão, sem copiar automaticamente `on_delete=models.CASCADE`.
- Não duplicar campos ou mecanismos de auditoria existentes.
- Usar `created_at` e `updated_at` conforme os padrões e a nulabilidade do modelo real.

## 4. Unicidade solicitada

Foi informada uma unicidade composta equivalente a:

`condominium`, `paymaster`, `title`, `paymentDate`, `dueDate` e `scope`.

Antes de implementar:

1. Confirme que essa combinação corresponde a uma regra de domínio desejada.
2. Inspecione migrations, constraints e dados existentes.
3. Verifique nulos e o comportamento de unicidade no PostgreSQL.
4. Avalie se a regra impede lançamentos legítimos com o mesmo título, condomínio e período.
5. Se aprovada, implemente uma única definição de unicidade, compatível com a versão do Django encontrada.
6. Não combine `unique_together`, `unique=True` e `UniqueConstraint` para expressar a mesma regra.
7. Não remova, consolide ou altere dados duplicados automaticamente.

Se os dados existentes forem incompatíveis com a constraint, interrompa a implementação da constraint e solicite uma estratégia de tratamento aprovada.

## 5. Regras de domínio informadas

### 5.1 Criação e status inicial

O servidor deve definir o status inicial; o cliente não pode escolhê-lo.

As regras fornecidas são contraditórias:

- A tabela de transições diz que a criação resulta em **“A vencer”**.
- Uma regra de criação diz que, se `dueDate` for igual ou anterior à data atual, o registro deve ser **“A vencer”**; se for posterior, deve ser **“Vencido”**.
- A ação de atualização descreve uma condição temporal aparentemente invertida.

Não implemente uma das interpretações por inferência. Confirme:

- o significado de `dueDate`;
- a condição para “A vencer” e “Vencido”;
- o tratamento de vencimento na data atual;
- os valores internos de status a persistir;
- a fonte de data e fuso horário do projeto.

### 5.2 Edição e exclusão

As regras informadas dizem que:

- certos registros em “A vencer” ou “Pendente” não podem ser editados;
- certos registros em “A vencer” ou “Pendente” não podem ser excluídos;
- o escopo geral pede CRUD completo.

Essas instruções não definem claramente quais estados permitem edição ou exclusão, e os critérios de aceite não resolvem a divergência. Durante a inspeção e o plano, determine se há uma regra existente no código ou em documentação aprovada. Caso contrário, solicite decisão explícita sobre edição e exclusão por estado.

Não habilite nem bloqueie operações por suposição. Toda restrição aprovada deve ser revalidada no servidor no momento da gravação ou exclusão.

### 5.3 Ação “Atualizar Contas a Pagar”

A ação deve reavaliar os registros selecionados no servidor e atualizar o status conforme as regras aprovadas. Os requisitos atuais contêm condições contraditórias:

- A ação deveria aceitar somente registros com status “A vencer”.
- Uma regra diz que `dueDate >= hoje` deve produzir “Vencido”, enquanto outra regra de criação associa datas iguais ou anteriores a “A vencer”.
- Há pseudocódigo de contagem de pagamentos e saldo com condições que parecem invertidas: a condição de saldo zero é associada a uma contagem igual a zero para marcar “Pago”, e a condição de saldo diferente de zero a uma contagem diferente de zero para marcar “Parcial”.

Antes da implementação, definir:

1. Quais status são elegíveis para a ação.
2. Como a data de vencimento determina o status.
3. Como somar pagamentos registrados.
4. Se “Pago” depende de saldo agregado igual a zero, de pagamentos confirmados ou de outra regra.
5. Como identificar “Parcial”.
6. Como tratar saldo negativo, valor nulo, pagamento excedente, cobrança inativa e registro sem pagamentos.
7. Qual regra prevalece quando a data de vencimento e os pagamentos indicarem estados diferentes.

Não use consultas ou pseudocódigo ambíguos como regra de implementação. Reutilize os modelos e os serviços existentes.

### 5.4 Ação “Efetuar Pagamento”

A ação deve aceitar somente os estados autorizados pelo domínio. A solicitação cita “A vencer” ou “Vencido” e pede um formulário modal para cada registro selecionado, com:

- `financialTransaction`;
- `creditDate`;
- `amountCredit`;
- botão **Adicionar**.

A ação deve registrar o pagamento, atualizar saldo e status e apresentar o resultado ao usuário.

As regras fornecidas são incompatíveis entre si:

- Uma parte diz subtrair `amountCredit` do saldo atual.
- Outra parte compara `amountCredit` a `totalAmount`, mas descreve atribuições que não definem um cálculo de saldo válido.
- Não está esclarecido se pagamentos são cumulativos e se `amountCredit` é o valor de um pagamento individual.

Antes de implementar, confirmar:

- fórmula de saldo após cada pagamento;
- como calcular pagamentos cumulativos;
- quando marcar “Pago” ou “Parcial”;
- tratamento de pagamento zero, nulo ou acima do saldo;
- comportamento de pagamentos repetidos, simultâneos ou estornados;
- relação entre a operação financeira escolhida e o pagamento;
- se é permitido pagar cobranças inativas ou em outros estados.

O modal é somente interface: autorização, validação, gravação e transições devem ser refeitas no servidor. Não criar pagamentos duplicados por reenvio ou concorrência.

### 5.5 Erros e lotes

A especificação solicita informar falhas em `errorStatus`, exibir mensagens claras e reportar IDs dos registros rejeitados. Também pede transações quando necessárias. Defina no plano se as ações em lote:

- cancelam toda a operação quando qualquer item é inválido; ou
- processam os itens válidos e reportam individualmente os inválidos.

A política deve esclarecer fronteiras transacionais, persistência de `errorStatus` e mensagens exibidas. Não grave um erro dentro de uma transação que será revertida e depois informe que o erro foi persistido. Não declare sucesso para pagamentos ou atualizações que falharam.

## 6. Decisões bloqueantes

Não resolva silenciosamente as questões abaixo. Se o código ou uma regra aprovada não as resolver, conclua a inspeção, apresente o plano e aguarde esclarecimento antes de implementar os comportamentos conflitantes.

1. **Data e semântica de `paymentDate`:** confirmar se é a data do pagamento, data de registro ou outra data.
2. **Data inicial padrão:** confirmar se `paymentDate` e `dueDate` devem de fato iniciar com a data atual.
3. **Status inicial e regra de vencimento:** resolver as condições conflitantes de “A vencer” e “Vencido”.
4. **Fórmula do total:** decidir se o desconto reduz o total ou se a fórmula especificada — que o soma — é realmente a regra do domínio.
5. **Cálculo e arredondamento:** definir percentuais, limites, arredondamento e valores nulos.
6. **Saldo e pagamentos:** definir fórmula, pagamentos cumulativos, valores excedentes e transições “Pago”/“Parcial”.
7. **Modelagem de pagamentos:** confirmar o modelo ou a relação real que persistirá vários pagamentos por conta a pagar.
8. **Seleção de `financialTransaction`:** distinguir `financialOperations` do cadastro principal da operação escolhida em cada pagamento.
9. **`cashAccount`:** esclarecer se é texto com código ou relação para um cadastro existente.
10. **Edição e exclusão:** definir quais estados permitem cada operação, em face da regra de bloqueio e do pedido de CRUD completo.
11. **Unicidade:** confirmar a chave composta e avaliar dados existentes.
12. **Ação em lote:** definir atomicidade integral ou processamento parcial.
13. **Auditoria:** confirmar quando `updated_by` é atualizado, inclusive em ações administrativas de atualização de status e pagamento.
14. **Relações e `on_delete`:** confirmar os modelos e evitar exclusões em cascata que apaguem histórico financeiro sem aprovação.
15. **`errorStatus`:** definir se registra o último erro persistente ou se as falhas devem ser apenas comunicadas/logadas.

## 7. Etapa 1 — Inspeção

Antes de editar arquivos:

1. Confirme a raiz do projeto, as configurações Django, as versões relevantes e o caminho real do app `financial`.
2. Confirme se `accountsPayable` já existe e examine seus modelos, migrations e componentes.
3. Localize e examine:
   - modelos reais de condomínio, entidade, operação financeira, plano de contas, conta caixa e usuário;
   - relações, `on_delete`, `related_name`, choices, constraints e índices;
   - modelos e relações de pagamentos, inclusive possíveis equivalentes a `payments_accountsPayable`;
   - `ModelForm`, `ModelAdmin`, services, validators, selectors, repositories, views, URLs, templates e JavaScript;
   - configuração de abas, widgets, busca de relações e ações administrativas no Django Admin/Jazzmin;
   - campos de auditoria, datas, competências, valores monetários e padrões de status;
   - regras de saldo, pagamento, relatórios e contabilização que possam ser afetadas;
   - testes existentes e configuração de testes;
   - convenções de transação, bloqueio, concorrência, ações em lote, mensagens e logging.
4. Examine migrations e, se houver acesso seguro a banco de desenvolvimento, avalie dados nulos, duplicidades e relações que possam ser afetadas. Não altere dados nem aplique migrations nesta etapa.
5. Verifique se já existem pagamentos associados, como são calculados saldos e se as contas inativas são consideradas por relatórios.
6. Confirme se o CRUD é exclusivamente pelo Django Admin/Jazzmin ou se há fluxo próprio que deve ser reutilizado.
7. Confirme comandos de teste e validação usados pelo projeto. Se executar verificações, registre comandos e resultados reais.
8. **Não modifique arquivos, não altere dados e não aplique migrations durante esta etapa.**

Apresente um diagnóstico conciso contendo:

- raiz, app e arquivos relevantes;
- estado atual de `accountsPayable`;
- modelos e relações confirmados;
- padrões de auditoria, status, pagamentos e saldo;
- representação real de competência;
- situação da tabela/entidade de pagamentos;
- constraints, dados duplicados e riscos de migration;
- divergências e decisões de domínio pendentes.

## 8. Etapa 2 — Plano

Com base na inspeção, apresente um plano breve antes de implementar, informando:

1. Arquivos a criar ou modificar e a justificativa.
2. Modelos, classes e nomes de campos confirmados.
3. Relações reais de condomínio, entidade pagadora, operações financeiras, plano de contas, conta caixa, usuários e pagamentos.
4. Definição e validação de `paymentDate`, `dueDate` e `scope`.
5. Fórmulas aprovadas para desconto, multa, juros, encargos, total e saldo.
6. Estratégia de conversão de valores e arredondamento.
7. Modelagem e persistência dos pagamentos.
8. Estados, status inicial e transições autorizadas.
9. Regras de edição e exclusão por estado.
10. Implementação das ações **“Atualizar Contas a Pagar”** e **“Efetuar Pagamento”**.
11. Política de lotes, transações, mensagens e `errorStatus`.
12. Estratégia para evitar pagamentos duplicados e inconsistência de saldo por concorrência.
13. Regra única de unicidade e resultado da avaliação de dados existentes.
14. Configuração de formulários, abas, widgets, máscaras, placeholders, `help_text` e erros.
15. Necessidade ou não de Service Layer, views, URLs, templates e JavaScript, baseada no código existente.
16. Migrations necessárias e estratégia de preservação dos dados.
17. Testes a adicionar ou atualizar.
18. Decisões ainda pendentes e confirmação das áreas fora do escopo.

**Não avance para a implementação enquanto houver decisão essencial de domínio sem resposta ou dados incompatíveis com uma constraint proposta.**

## 9. Etapa 3 — Implementação

Após concluir a inspeção, obter aprovação do plano e resolver as decisões bloqueantes, implemente somente o escopo aprovado.

### 9.1 Modelos e persistência

- Preserve nomes, relações e convenções existentes sempre que possível.
- Use os modelos reais identificados na inspeção.
- Não crie modelos duplicados para operações financeiras, pagamentos, contas caixa ou usuários.
- Escolha nomes técnicos válidos para campos percentuais, preservando rótulos claros na interface.
- Garanta limites, tipos e nulabilidade aprovados.
- Implemente a unicidade aprovada uma única vez, com a API compatível com a versão do Django encontrada.
- Não remova, consolide nem sobrescreva dados automaticamente.
- Crie índices somente quando justificados por constraints ou consultas reais.
- Avalie o impacto de `on_delete` em dados financeiros. Não use `CASCADE` automaticamente sem confirmar a política do domínio.

### 9.2 Regras de domínio e Service Layer

Inspecione a arquitetura antes de criar serviços. Se o projeto utilizar Service Layer para operações equivalentes, centralize nele as regras aprovadas, incluindo:

- criação com status inicial aprovado;
- validação de relações, datas, competência e valores;
- cálculo de descontos, multa, juros, encargos, total e saldo;
- regras de edição e exclusão por estado;
- ação **“Atualizar Contas a Pagar”**;
- gravação de pagamentos e atualização do saldo;
- transições para “A vencer”, “Vencido”, “Pago” ou “Parcial”;
- atribuição de `created_by` e `updated_by`;
- transações, locking ou outra proteção contra concorrência;
- política de processamento em lote e retorno de resultados.

Crie ou adapte services somente se isso seguir a arquitetura existente e centralizar regras que não devem ficar espalhadas no Admin ou no formulário. Mantenha a implementação proporcional ao domínio.

Não implemente validação de caminhos ou arquivos, execução de shell, notificações ou integrações externas: não há requisito funcional confirmado para esses recursos.

### 9.3 Formulários e Admin/Jazzmin

- Reutilize o fluxo administrativo existente.
- Configure as abas **Principal**, **Pagamento** e **Auditoria** apenas se o recurso estiver disponível e alinhado aos padrões do projeto.
- Use seletores com busca somente quando houver recurso compatível já instalado.
- Use widgets de calendário para campos de data.
- Use widget mensal para `scope`, se compatível com o fluxo existente.
- Aplique máscaras monetárias somente como conveniência visual.
- Configure rótulos, placeholders, `help_text` e mensagens claras em português.
- Exiba `balance`, status e campos de auditoria como gerenciados pelo servidor.
- Proteja campos calculados e de auditoria contra alterações enviadas pelo cliente.
- Preserve os valores do formulário quando ocorrer erro de validação.
- Não crie views, URLs, templates ou JavaScript se o fluxo atual e os componentes existentes forem suficientes.

### 9.4 Pagamentos sem recarregar a página

A atualização da tabela sem recarregar a página e o modal de pagamento somente devem ser implementados se a inspeção confirmar que o projeto possui um padrão compatível ou se a necessidade for aprovada no plano.

Se houver um endpoint ou mecanismo dinâmico:

- validar no servidor autenticação, permissão, estado da conta, valor, operação financeira e vínculo com o registro;
- aplicar proteção CSRF e autorização conforme os padrões existentes;
- executar os cálculos e transições no servidor;
- impedir pagamentos duplicados em reenvios ou chamadas concorrentes;
- atualizar a tabela somente após confirmação de persistência;
- não confiar em valores de saldo ou status enviados pelo navegador.

### 9.5 Transações, concorrência e auditoria

- Obter o usuário da requisição autenticada no servidor.
- Definir `created_by` uma única vez e preservá-lo.
- Atualizar `updated_by` conforme a regra aprovada.
- Usar transações quando uma operação envolver gravações relacionadas que devam ser atômicas.
- Revalidar estado e saldo dentro da operação que grava um pagamento.
- Adotar mecanismo compatível com PostgreSQL e com a arquitetura existente para evitar saldo inconsistente ou pagamento duplicado por concorrência.
- Não afirmar que a operação é protegida contra concorrência sem estratégia implementada e testes adequados.
- Apresentar mensagens claras sem expor detalhes internos do banco, segredos ou dados desnecessários.
- Se uma operação falhar, não declarar sucesso nem persistir uma mensagem de erro dentro de uma transação revertida.

### 9.6 Processamento assíncrono

Mantenha o CRUD, a atualização de status e os pagamentos síncronos na primeira versão, salvo decisão aprovada que demonstre necessidade real de processamento assíncrono.

- Não adicione Celery, RabbitMQ, RQ, Flower ou novas filas para operações simples.
- Não crie tarefas futuras “por precaução”.
- Não altere infraestrutura global, workers, filas ou timeouts.
- Não adicione ou modifique configurações SMTP, provedores ou integrações de e-mail.
- Se houver uma necessidade futura aprovada de processamento assíncrono, trate-a em escopo próprio e reutilize a infraestrutura existente.

### 9.7 Migrations

Crie migrations somente se o estado real do modelo exigir. Quando necessárias, elas deverão:

- ter nome descritivo e ser reversíveis quando tecnicamente possível;
- preservar dados existentes;
- avaliar duplicidades, nulos e relações antes de adicionar constraints;
- evitar operações destrutivas ou conversões silenciosas;
- ser compatíveis com a versão de Django, PostgreSQL e o fluxo Docker encontrados;
- seguir as convenções do repositório;
- não ser aplicadas em produção.

## 10. Etapa 4 — Testes e validação

Adicione ou atualize testes conforme o padrão do projeto. Cubra, quando aplicável:

- criação, leitura, edição e exclusão conforme as regras aprovadas;
- obrigatoriedade, limites e relações dos campos;
- padrão de data e competência conforme a semântica aprovada;
- validação e normalização de valores decimais;
- cálculos de desconto, multa, juros, encargos, total e saldo;
- desconto aplicado com o sinal aprovado;
- pagamento integral, parcial, cumulativo, excedente, zero e nulo, conforme regras definidas;
- transições de status válidas e rejeição de transições inválidas;
- elegibilidade da ação **“Atualizar Contas a Pagar”**;
- proteção de status, saldo, valores calculados e auditoria contra requisições manipuladas;
- persistência de pagamentos e atualização responsiva da tabela, se implementada;
- processamento parcial ou atômico em lote, conforme decisão aprovada;
- mensagens por ID e tratamento de `errorStatus`;
- unicidade composta e comportamento com valores nulos;
- proteção contra pagamentos duplicados e concorrência, na medida suportada pelo ambiente;
- configuração do Admin/Jazzmin e dos formulários;
- migrations e preservação dos dados existentes.

Execute e informe **somente os resultados reais**:

1. Testes específicos de `accountsPayable` e, quando viável, testes pertinentes do app `financial`.
2. Verificação do Django com `python manage.py check`.
3. Verificação de migrations com `python manage.py makemigrations --check`.
4. Inspeção das migrations e do plano de aplicação, se houver.
5. Revisão do diff para confirmar que as alterações permaneceram no escopo aprovado.
6. Verificação de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

Não declare um comando ou teste como aprovado se não tiver sido executado. Se algo não puder ser executado, informe o motivo e o comando necessário para validação posterior. Diferencie falhas preexistentes das introduzidas pela alteração. Não aplique migrations em produção.

## 11. Restrições

Não alterar:

- autenticação ou permissões globais;
- outros apps ou módulos fora de `financial.accountsPayable`;
- regras existentes não relacionadas ao escopo aprovado;
- estrutura geral do projeto ou convenções arquiteturais;
- configurações SMTP, provedores ou integrações de e-mail;
- configurações globais de Docker, Celery, RabbitMQ ou Flower sem necessidade comprovada;
- dados existentes por remoção, consolidação ou sobrescrita.

Não faça refatorações amplas, mudanças de dependências ou criação de infraestrutura sem necessidade comprovada e aprovação.

## 12. Critérios de aceite

- O módulo implementado é `financial.accountsPayable`, confirmado no repositório.
- O CRUD funciona pelo fluxo existente e segue as regras aprovadas de edição e exclusão.
- Relações, datas, competência, valores e status são validados no servidor.
- Os nomes técnicos dos campos são válidos e compatíveis com o modelo e as migrations existentes.
- Os cálculos financeiros usam aritmética decimal e as fórmulas de domínio aprovadas.
- A tabela de pagamentos reflete pagamentos efetivamente persistidos.
- O saldo não pode ser alterado pelo cliente e é atualizado de acordo com a regra aprovada.
- As ações administrativas revalidam elegibilidade, status e saldo no servidor.
- `created_by` permanece imutável e `updated_by` é atribuído pelo servidor.
- A unicidade, se aprovada, é definida uma única vez e é compatível com os dados existentes.
- O processamento em lote segue a política aprovada e apresenta resultados claros por registro.
- Formulários, abas, widgets, máscaras e mensagens funcionam conforme os recursos instalados.
- `python manage.py check` não apresenta erros atribuíveis às alterações, quando executado.
- Migrations, quando necessárias, preservam os dados e são compatíveis com o ambiente suportado.
- Os testes pertinentes são executados e seus resultados são relatados com precisão.
- Autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.

## 13. Sugestões de melhoria a avaliar no plano

Apresente como recomendações, sem incorporá-las automaticamente:

- Definir um vocabulário único para estados e valores internos, separando “Pendente”, “A vencer”, “Vencido”, “Pago” e “Parcial”.
- Tratar cada pagamento como registro financeiro persistente, em vez de sobrescrever apenas o saldo da conta a pagar, se isso corresponder à modelagem existente.
- Calcular o saldo a partir do total da obrigação e dos pagamentos confirmados, se essa for a regra aprovada, em vez de aceitar saldo enviado pelo formulário.
- Definir claramente se `paymentDate` é a data de criação da obrigação ou a data efetiva de pagamento.
- Confirmar se o desconto reduz o total, pois a fórmula recebida o soma.
- Avaliar se a constraint composta proposta pode bloquear obrigações legítimas repetidas.
- Evitar exclusões em cascata que possam eliminar histórico de pagamentos ou obrigações.
- Manter as operações síncronas até que haja volume ou requisito comprovado que justifique processamento assíncrono.

## 14. Resultado esperado

Ao concluir, apresente:

1. Diagnóstico da inspeção e plano aprovado.
2. Resumo técnico das alterações realizadas.
3. Relação dos arquivos criados ou modificados e justificativa.
4. Modelos, formulários, Admin, serviços, views, templates e JavaScript efetivamente alterados.
5. Migrations criadas, se houver, e estratégia de preservação dos dados.
6. Decisões tomadas sobre datas, competência, fórmulas, pagamentos, saldo, status, edição, exclusão, unicidade e processamento em lote.
7. Testes e comandos executados, com resultados reais.
8. Pendências, riscos ou comandos que ainda precisam ser executados.
9. Confirmação explícita de que autenticação, permissões globais, SMTP, outros apps e infraestrutura fora do escopo não foram alterados.