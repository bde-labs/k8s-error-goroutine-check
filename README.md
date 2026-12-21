# k8s-error-goroutine-check

Keep the non-nil messages from a list of goroutine results, and print them in byte order.

[![Checks](https://github.com/bde-labs/k8s-error-goroutine-check/actions/workflows/checks.yml/badge.svg)](https://github.com/bde-labs/k8s-error-goroutine-check/actions/workflows/checks.yml)
![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![Zero dependencies](https://img.shields.io/badge/dependencies-none-green)
![MIT](https://img.shields.io/badge/license-MIT-blue)

## 30-second quickstart

```
uvx --from git+https://github.com/bde-labs/k8s-error-goroutine-check k8s-error-goroutine-check samples/three.txt
```

```
pipx install git+https://github.com/bde-labs/k8s-error-goroutine-check
k8s-error-goroutine-check samples/three.txt
```

```
python3 -B -m k8s_error_goroutine_check samples/three.txt
```

`samples/three.txt` prints:

```
1
1234
22
```

## What it checks

Each line is one function result. The line `nil` is dropped. Every other accepted line is a message. The messages print in byte order. No messages left prints `nil`. A repeated message is kept. The command does not start a goroutine and does not print a bracketed summary.

## Scope and non-goals

The command reads one saved file offline. A message is ASCII letters and digits only, from 1 to 64 characters. The line `nil` is the only nil result. The samples are made up.

## Contributing

Issues, fixtures, and pull requests are welcome. Add a sample with the rule it shows. Keep the tool free of third-party packages and free of network calls.
