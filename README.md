# cifra.

> **Seu mês, em números claros.**

Aplicação web para registro de gastos mensais, com login, verificação em duas etapas e relatórios visuais. Interface dark, mobile-first, construída para uso no celular.

![Java](https://img.shields.io/badge/Java-27-0A0A0A?style=flat-square&logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-4.2-0A0A0A?style=flat-square&logo=springboot&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-0A0A0A?style=flat-square&logo=postgresql&logoColor=white)
![Maven](https://img.shields.io/badge/Maven-Wrapper-0A0A0A?style=flat-square&logo=apachemaven&logoColor=white)

---

## Sobre

O **cifra** organiza os gastos de cada usuário por mês. Cada conta tem seus próprios lançamentos, e o relatório separa o que é gasto fixo, variável e "atoa", além dos ganhos.

O ciclo é mensal: nada é apagado, o relatório apenas filtra pelo mês de referência.

---

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Java 27 |
| Framework | Spring Boot 4.2 |
| Web | Spring MVC + Tomcat |
| Persistência | Spring Data JPA + Hibernate |
| Banco | PostgreSQL 17 (Supabase) |
| Segurança | Spring Security + BCrypt |
| Build | Maven (wrapper) |
| Frontend | HTML, CSS e JavaScript puro |

---

## Funcionalidades

### Pronto

- [x] Tela de login
- [x] Tela de cadastro
- [x] Cadastro de usuário com senha em hash BCrypt
- [x] Validação de e-mail duplicado
- [x] Feedback visual de erro (shake + borda vermelha)
- [x] Modal de confirmação após o cadastro
- [x] Conexão com PostgreSQL

### Planejado

- [ ] Sessão de login (token/cookie)
- [ ] Verificação em duas etapas por e-mail e SMS
- [ ] Dashboard com relatório mensal
- [ ] Gráficos de separação por categoria
- [ ] Lançamentos por voz com transcrição
- [ ] Lançamentos por texto
- [ ] Upload de foto de perfil
- [ ] Deploy (frontend no Vercel + API em host de containers)

---

## Estrutura

```
Registro_de_Gastos/
├── src/
│   ├── main/
│   │   ├── java/com/pires/RegistroDeGastos/
│   │   │   ├── RegistroDeGastosApplication.java
│   │   │   ├── Config/
│   │   │   │   └── SecurityConfig.java
│   │   │   ├── Controller/
│   │   │   │   ├── AuthController.java
│   │   │   │   └── Cadastro.java
│   │   │   ├── Model/
│   │   │   │   └── User.java
│   │   │   ├── Repository/
│   │   │   │   └── UserRepository.java
│   │   │   └── Service/
│   │   │       └── UserService.java
│   │   └── resources/
│   │       ├── application.properties
│   │       └── static/
│   │           ├── index.html
│   │           └── cadastro.html
│   └── test/
├── pom.xml
├── mvnw
├── mvnw.cmd
└── README.md
```

---

## Como rodar

### Pré-requisitos

- JDK 27
- Acesso ao banco PostgreSQL (Supabase)

### Configuração

Em `src/main/resources/application.properties`:

```properties
spring.application.name=RegistroDeGastos

spring.datasource.url=jdbc:postgresql://SEU_HOST:5432/postgres?sslmode=require
spring.datasource.username=SEU_USUARIO
spring.datasource.password=SUA_SENHA

spring.jpa.hibernate.ddl-auto=update
```

> O arquivo está no `.gitignore` por conter credenciais.

### Executar

```bash
# Windows
set JAVA_HOME=C:\oracleJdk-27
mvnw.cmd spring-boot:run

# Linux / macOS
export JAVA_HOME=/caminho/do/jdk-27
./mvnw spring-boot:run
```

Acesse **http://localhost:8080**.

---

## Banco de dados

### `users`

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | bigserial | chave primária |
| `name` | varchar(120) | nome |
| `email` | varchar(160) | único |
| `number_cellphone` | varchar(20) | celular |
| `password` | varchar(255) | hash BCrypt |
| `photo_url` | text | link da foto (Supabase Storage) |
| `email_verified` | boolean | e-mail confirmado |
| `phone_verified` | boolean | celular confirmado |
| `created_at` | timestamptz | data de criação |

### `transactions`

| Coluna | Tipo | Observação |
|---|---|---|
| `id` | bigserial | chave primária |
| `user_id` | bigint | FK → `users.id` |
| `description` | varchar(160) | descrição |
| `amount` | numeric(12,2) | valor |
| `type` | varchar(10) | `income` ou `expense` |
| `nature` | varchar(20) | `fixed`, `variable` ou `impulse` |

---

## API

### `POST /api/auth/register`

```json
{
  "nome": "Ana",
  "email": "ana@exemplo.com",
  "celular": "11999999999",
  "senha": "123456"
}
```

| Status | Resposta |
|---|---|
| `200` | `Conta criada` |
| `409` | `E-mail já cadastrado` |

### `POST /api/auth/login`

```json
{
  "email": "ana@exemplo.com",
  "senha": "123456"
}
```

| Status | Resposta |
|---|---|
| `200` | `ok` |
| `401` | `E-mail ou senha inválidos` |

---

## Design

Paleta monocromática, com cor apenas nos gráficos.

| Token | Hex | Uso |
|---|---|---|
| `--bg` | `#080808` | fundo |
| `--surface` | `#0E0E0E` | card |
| `--surface-2` | `#141414` | inputs |
| `--line` | `#222222` | bordas |
| `--text` | `#F5F5F5` | texto |
| `--text-2` | `#8A8A8A` | texto secundário |

Cores de dados:

| Token | Hex | Uso |
|---|---|---|
| `--chart-fixed` | `#F2F2F2` | gasto fixo |
| `--chart-variable` | `#8C8C8C` | gasto variável |
| `--chart-impulse` | `#FF6B4A` | gasto atoa / erro |
| `--chart-income` | `#3DDC97` | ganho / sucesso |

---

## Roadmap

1. Sessão de login e proteção das rotas
2. Verificação em duas etapas
3. Dashboard mensal com gráficos
4. Lançamentos (texto e voz)
5. Deploy
