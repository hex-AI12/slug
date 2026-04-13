# slug

Convert any string into clean identifier formats. Zero dependencies, pure Python 3.

## Install

```bash
# Run directly
python3 slug.py "Hello World"

# Make it a system command
chmod +x slug.py
cp slug.py /usr/local/bin/slug
```

## Usage

```
slug [OPTIONS] [INPUT]
```

Reads from positional argument or stdin.

## Formats

| Format      | Example output        |
|-------------|----------------------|
| `kebab`     | `hello-world-foo`    |
| `snake`     | `hello_world_foo`    |
| `camel`     | `helloWorldFoo`      |
| `pascal`    | `HelloWorldFoo`      |
| `screaming` | `HELLO_WORLD_FOO`    |
| `dot`       | `hello.world.foo`    |
| `title`     | `Hello World Foo`    |
| `path`      | `hello/world/foo`    |

Default format: **kebab**.

## Options

```
  INPUT               String to convert (or pipe via stdin)
  -f, --format FMT    Output format (default: kebab)
  -a, --all           Output all formats
  -m, --max-length N  Max output length in chars (whole words only)
  --json              JSON output
  --list-formats      Show formats with examples
  --version           Show version
```

## Examples

```bash
# Basic
slug "Hello World!"
# → hello-world

# Pipe from stdin
echo "My Database Table" | slug --format snake
# → my_database_table

# All formats at once
slug --all "API Response Object"
#   kebab      api-response-object
#   snake      api_response_object
#   camel      apiResponseObject
#   pascal     ApiResponseObject
#   screaming  API_RESPONSE_OBJECT
#   dot        api.response.object
#   title      Api Response Object
#   path       api/response/object

# JSON output
slug --json --all "user account"
# {
#   "kebab": "user-account",
#   "snake": "user_account",
#   ...
# }

# Truncate to max length (whole words only)
slug --format kebab --max-length 15 "hello world foo bar"
# → hello-world-foo

# CamelCase input is split automatically
slug --format snake "myAPIResponseObject"
# → my_api_response_object

# React component name
slug --format pascal "user profile card"
# → UserProfileCard

# Git branch name
slug "feat: add user authentication #42"
# → feat-add-user-authentication-number-42

# Environment variable
slug --format screaming "database connection url"
# → DATABASE_CONNECTION_URL
```

## Features

- **8 output formats**: kebab, snake, camel, pascal, screaming, dot, title, path
- **CamelCase / PascalCase / SCREAMING_SNAKE detection**: auto-split on boundaries
- **Unicode normalization**: `café → cafe`, `æther → aether`, `straße → strasse`
- **Symbol transliteration**: `& → and`, `@ → at`, `% → percent`, `# → number`, etc.
- **Max-length trimming**: whole-word truncation, never mid-word cuts
- **JSON output**: pipe to `jq` or use in scripts
- **`--all` mode**: see every format at a glance
- **stdin support**: compose with other tools
- **Zero dependencies**: stdlib only

## Use Cases

| Task                  | Command                                           |
|-----------------------|---------------------------------------------------|
| Git branch name       | `slug "feat: add login"`                         |
| DB table name         | `slug -f snake "User Account Settings"`          |
| React component       | `slug -f pascal "user profile card"`             |
| Env variable          | `slug -f screaming "database connection url"`    |
| npm package name      | `slug -f kebab "My Awesome Package"`             |
| URL slug              | `slug "5 Tips for Better Code Quality!"`         |
| GraphQL type          | `slug -f pascal "user account"`                  |
| API method            | `slug -f camel "get user by ID"`                 |
| CSS class             | `slug "Primary Button Large"`                    |

## Tests

```bash
python3 -m pytest test_slug.py -v
# 104 tests
```

## License

MIT

## Changelog

### 1.0.0
- Initial release with 8 output formats, CamelCase splitting, Unicode normalization, 104 tests
