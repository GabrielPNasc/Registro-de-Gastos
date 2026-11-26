# cifra.

**seu mês, em números claros.**

`java 27` · `spring boot 4.2` · `postgresql` · `supabase` · `js puro`

---

## sobre

```bash
$ cat sobre.txt
```

O **cifra** organiza os gastos de cada usuário por mês.

Cada conta tem seus próprios lançamentos, e o relatório separa o que é
gasto fixo, variável e "atoa" — além dos ganhos.

O ciclo é mensal: nada é apagado. O relatório apenas filtra pelo mês.

---

## stack

```bash
$ ls stack/

linguagem      java 27
framework      spring boot 4.2
web            spring mvc · tomcat
persistência   spring data jpa · hibernate
banco          postgresql 17 · supabase
segurança      spring security · bcrypt
build          maven
frontend       html · css · javascript
```

---

## status

```bash
$ cat status.txt

[✓] tela de login
[✓] tela de cadastro
[✓] senha em hash bcrypt
[✓] validação de e-mail duplicado
[✓] feedback de erro (shake + borda)
[✓] modal de conta criada
[✓] conexão com postgresql

[ ] sessão de login
[ ] verificação em duas etapas
[ ] dashboard mensal
[ ] gráficos por categoria
[ ] lançamentos por voz
[ ] lançamentos por texto
[ ] foto de perfil
[ ] deploy
```

---

## estrutura

```bash
$ tree -L 6 src/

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

## banco

```bash
$ psql -c "\d users"
```

| coluna | tipo | nota |
|---|---|---|
| `id` | bigserial | chave primária |
| `name` | varchar(120) | nome |
| `email` | varchar(160) | único |
| `number_cellphone` | varchar(20) | celular |
| `password` | varchar(255) | hash bcrypt |
| `photo_url` | text | link da foto |
| `email_verified` | boolean | e-mail confirmado |
| `phone_verified` | boolean | celular confirmado |
| `created_at` | timestamptz | criação |

```bash
$ psql -c "\d transactions"
```

| coluna | tipo | nota |
|---|---|---|
| `id` | bigserial | chave primária |
| `user_id` | bigint | → `users.id` |
| `description` | varchar(160) | descrição |
| `amount` | numeric(12,2) | valor |
| `type` | varchar(10) | `income` · `expense` |
| `nature` | varchar(20) | `fixed` · `variable` · `impulse` |

---

## api

```bash
$ curl -X POST /api/auth/register
```

```json
{
  "nome": "Ana",
  "email": "ana@exemplo.com",
  "celular": "11999999999",
  "senha": "123456"
}
```

`200` conta criada · `409` e-mail já cadastrado

```bash
$ curl -X POST /api/auth/login
```

```json
{
  "email": "ana@exemplo.com",
  "senha": "123456"
}
```

`200` ok · `401` e-mail ou senha inválidos

---

## paleta

```bash
$ cat palette.css
```

```css
--bg           #080808   fundo
--surface      #0E0E0E   card
--surface-2    #141414   inputs
--line         #222222   bordas
--text         #F5F5F5   texto
--text-2       #8A8A8A   secundário
```

só os dados têm cor:

```css
--chart-fixed      #F2F2F2   gasto fixo
--chart-variable   #8C8C8C   gasto variável
--chart-impulse    #FF6B4A   gasto atoa · erro
--chart-income     #3DDC97   ganho · sucesso
```

---

## roadmap

```bash
$ cat roadmap.txt

01  sessão de login e proteção das rotas
02  verificação em duas etapas
03  dashboard mensal com gráficos
04  lançamentos por texto e voz
05  deploy
```

---

<sub>© 2026 — cifra · feito à mão</sub>
