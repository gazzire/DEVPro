![DEVPro](capa-devpro-atomo-forte.gif)

# DEVPro

[![Ler em Português](https://img.shields.io/badge/Ler%20em-Portugu%C3%AAs-2ea44f)](README.pt-BR.md)

Code review that runs on your computer. Python 3.10+, no dependencies. The report is written in Portuguese.

The reviewed code is never executed, and passwords and keys that are found are shown masked.

## Use

```powershell
python -m devpro C:\path\to\project
```

Finds keys and passwords written in the code. A line with `devpro: ok` is accepted.

- Python: SQL injection, `eval`, `shell=True`, disabled certificate check, `pickle`, `yaml.load`.
- `--changes` looks only at what changed since the last commit; `--changes main`, at the whole branch.
- Web (JS, TS, HTML, Vue): XSS, SQL built from text, `eval`, disabled certificate check, `debugger`.
- Arduino, ESP32, C, C++ and Kotlin: keys and passwords written in the code, including the Wi-Fi one.
- PHP and WordPress: SQL injection, unescaped output (XSS), forms saved without a nonce (CSRF), REST and AJAX without permission check, uploads without type check.
- GitHub Actions: third party action not pinned to a commit, `write-all`, missing `permissions`, `secrets: inherit`, outside text inside a command (injection), `pull_request_target` running the sender's code, download piped to a shell, self-hosted runner on pull requests, job without time limit, retired commands.
- PowerShell: text run as code, download and run, folders deleted from an empty variable, endless loops, a script reopening itself, disabled certificate check, syntax errors (PowerShell only reads the file).
- Java and Android: SQL built from text, any certificate accepted, exposed WebView, commands built from text, weak hashing and encryption, swallowed errors, unsafe `AndroidManifest.xml`.

## Skills and MCP

```powershell
python -m devpro C:\path\to\skill --agents
```

Audits what an assistant obeys or runs. It flags:

- invisible characters that hide an instruction.
- orders to drop the rules or to act without telling the user, also inside hidden comments.
- commands that download and run, hidden commands, mass deletion, reading of stored keys and addresses used to take data out.
- risky MCP settings: started through a shell, package with no fixed version, plain http, tools that run without asking.

A tool can change after you trusted it. Remember it as it is now, and `--agents` lists what changed:

```powershell
python -m devpro C:\path\to\skill --pin
```

## JSON and SARIF

`--format json` or `--format sarif` gives the same findings for other tools.

## Libraries

```powershell
python -m devpro C:\path\to\project --deps
```

Lists libraries and exact versions from `requirements*.txt`, `poetry.lock`, `uv.lock`, `package-lock.json` and `composer.lock`.

Known flaws of those libraries, and the version that fixes them:

```powershell
python -m devpro C:\path\to\project --advisories
```

This one uses the internet: library names and versions, never your code, are sent to the public [OSV](https://osv.dev) base.

Names that do not exist (a common AI invention), versions that are not fixed and abandoned libraries (marked as deprecated or with no release for two years):

```powershell
python -m devpro C:\path\to\project --exists
```

Reads `requirements*.txt`, `pyproject.toml` and `package.json`. Only the names are sent to PyPI and npm.

## Look at a public project

```powershell
python -m devpro --github owner/name
```

Downloads a copy (needs git), reviews it, checks its libraries and says whether the project accepts private reports. Nothing is run or attacked. A finding is a suspicion, not proof.

## Report a flaw responsibly

```powershell
python -m devpro C:\path\to\project --draft app/login.py:42
```

Writes a draft of a private report for one finding. Nothing is sent. Confirm the flaw by hand first, and report it in private.

## Use from an assistant

```powershell
pip install .
```

```powershell
claude mcp add devpro -- devpro-mcp
```

To keep the server on a fixed copy, so changing the branch does not change the tool (run again after updating; it prints the command to connect):

```powershell
python -m devpro.install
```

Rules do not find logic mistakes: the [skill](skills/devpro/SKILL.md) has the assistant read the code too.

## Check the documentation

```powershell
python -m devpro C:\path\to\project --docs
```

Compares the `.md` files with the project: broken links and files or folders that no longer exist, and commands (`python`, `node`, `npm run`) that point to nothing. It also lists options in the examples that the program does not accept, and options of the program that no page explains. Internet links are not opened. The report is in Portuguese.

## Leftovers before shipping

```powershell
python -m devpro C:\path\to\project --leftovers   # also empty functions, "not implemented" and cut-off code
python -m devpro C:\path\to\project --translations   # missing texts, lost {name} placeholders, broken files
```

Pending notes (`TODO`, `FIXME`), example addresses (`example.com`), filler text and blanks never filled in. Test and example folders are not checked.

## Same version everywhere

```powershell
python -m devpro C:\path\to\project --versions
```

Compares the version in the changelog, `pyproject.toml`, `package.json`, `__version__` and the version line of the README.

## Large files and repeated code

```powershell
python -m devpro C:\path\to\project --big
```

Files over 500 lines and blocks of 12 lines or more written twice. Copy and backup folders are left out. Nothing is changed.

## Variables missing from the example file

```powershell
python -m devpro C:\path\to\project --env
```

Environment variables the code reads that `.env.example` does not declare. The real `.env` is never opened.

## Save the report

```powershell
python -m devpro C:\path\to\project --out report.txt
```

Writes the report to a new file. An existing file is never written over.

`--format json` (or `sarif`) also works with `--docs`.

## Login

In Python (Flask and FastAPI), warns about addresses that save or delete with no sign of checking who is logged in. It is a suspicion: confirm in the code.

The same check works in Node with Express (`app.post`, `router.delete`...).

## Programs that use AI

- User text mixed into the model instructions (prompt injection), in Python and JavaScript.

- Model answer run as code or command, used in a database query or shown as HTML.

- AI model loaded in a way that can run hidden code (`torch.load`, `joblib.load`, `trust_remote_code`).

## Slow queries

Warns about a database query repeated inside a loop (Python and JavaScript).

## Compare test runs

```powershell
python -m devpro --compare-tests before.xml after.xml
```

Reads two JUnit XML reports (`pytest --junitxml=after.xml`) and lists new failures, newly skipped, missing and fixed cases. No test is run.

`--docs` also warns about links to a section (`page.md#title`) that does not exist.

## API description

```powershell
python -m devpro C:\path\to\project --api openapi.json
```

Compares the addresses in the code (Flask, FastAPI, Express) with an OpenAPI description in JSON: what is missing on each side.

## New libraries in a change

```powershell
python -m devpro C:\path\to\project --new-deps main
```

Lists libraries added or moved to another version since `main` (lock files and `package.json`).

## Risk of a change

```powershell
python -m devpro C:\path\to\project --risk main   # also lists public functions removed or changed
```

Says high, medium or low risk and why: serious findings, login, automation, server or database files, new libraries, size. It does not replace reading the code.

## Screen problems

In HTML and Vue files the review also warns about images without `alt`, buttons and links without a name, page without language, blocked zoom and `tabindex` above zero.

## Check before every commit

```powershell
python -m devpro C:\path\to\project --hook
```

Installs a git hook that stops a commit carrying an exposed key or another serious problem. An existing hook is never replaced. `--staged` runs the same check by hand.

## Review a pull request

```powershell
python -m devpro --pr owner/name#12
```

Downloads a copy of a public project, reviews only what the pull request brings and gives the risk. Nothing is run and nothing is posted.

## Review every open pull request

```powershell
python -m devpro --prs owner/name --out report.md
```

One report, riskiest first, for up to 20 open pull requests of a public project. No token, nothing posted.

## Score

A grade from 0 to 100 and the five problems that take most points. It only counts what the fixed rules find.

```
python -m devpro C:\path\to\project --score
```

## Logic slips in Python

The review also points out a `while` loop that cannot end and a function that returns a value on one path and nothing on another.

## Log of a failed build

Puts equal failures together and says which line to read first, plus skipped and retried lines. Credentials are hidden.

```
python -m devpro --log build.log
```

## Shorter command output

Repeated lines become one and a very long output keeps the start, the end and the failures, so an assistant spends fewer tokens. Credentials are hidden. Use `-` to read from another command.

```
python -m devpro --short output.txt
npm test 2>&1 | python -m devpro --short -
```

## Licenses of the libraries

Groups the libraries by what their license asks: open your code, open changes to the library, keep the notice, or unknown. Reads only what is on disk. Not legal advice.

```
python -m devpro path/to/project --licenses
python -m devpro release.zip --licenses    # which notices are missing in the package
```

## Errors of a JSONL log

The five most frequent error codes and the first line of each one.

```
python -m devpro --jsonl app.jsonl
```

## Write the pull request text

Title and description from the commits and files of the branch, with the risk and the tests touched.

```
python -m devpro C:\path\to\project --pr-text main
```

## Secrets that reach the browser

The review warns when a variable with a public prefix (`VITE_`, `NEXT_PUBLIC_`, `REACT_APP_`, `EXPO_PUBLIC_`, `NUXT_PUBLIC_`, `PUBLIC_`) is named as a secret, password or service key: its value is copied into the page.

## Addresses and unexplained functions

Lists every Flask, FastAPI and Express address, says which ones show no sign of login, and lists public functions without a docstring.

```
python -m devpro C:\path\to\project --routes
```

## Code of MCP servers

`--agents` also reads the code of MCP servers (Python, JavaScript, TypeScript) and warns when a tool argument goes straight to a file, an address or a command, or the server listens on `0.0.0.0`.

## Files that change together

```
python -m devpro C:\path\to\project --pairs main
```

Reads the git history and warns when a file that usually changes with the ones you touched was left out. With no change, it lists the strongest pairs.

## Tests that cannot fail

The review points out a Python test that checks nothing, or checks something that is always true.


`--translations` also reads Flutter `.arb` files and points out empty texts.

## Titles

`--docs` also warns about a title repeated under the same parent and a section with nothing under it.
