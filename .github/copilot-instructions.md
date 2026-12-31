# Instructions for work in this repository

`uncertaintylib` calculates the uncertainty of any Python function that takes and returns a flat dictionary, with the method in
GUM (JCGM 100:2008) and with Monte Carlo. The users are engineers. Simple input is a goal in itself: a new feature is an optional
argument with a default that leaves the results unchanged.

## This is an open source repository

Everything here is public, including code, comments, tests, examples, commit messages, branch names, issues and pull requests.

- Do not add internal or confidential information: data from real installations or customers, tag names, names of internal systems,
  internal links, local file paths, personal information or credentials.
- Use made-up or published values in tests and examples, and state the source of published values.
- Do not copy text, tables or figures from GUM or other standards. Write it in your own words and refer to the clause. Numbers and
  equations can be used with a reference.
- Do not add code or data with a licence that is not compatible with the MIT licence.
- A new dependency must be publicly available, and must be needed.

## Code

- Backward compatibility: existing calls must keep working. A change that affects calculated results needs a reason, a test that
  shows it, and a description of the effect in the pull request. It is at least a minor version; see `docs/releasing.md`.
- `calculate_uncertainty` and `monte_carlo_simulation` interpret the input dictionaries in the same way. Both use `_resolve_inputs`.
- Do not modify the dictionaries given by the user.
- The function given by the user is a black box. Exceptions from it are passed on, and it can return nan.
- New Python files start with the licence text used in the other files.

## Tests and documentation

- Run `pytest`. Check against published results or hand calculations where possible.
- Run `python tools/check_no_local_paths.py` before a commit.
- Documentation describes how the package works now, not how it used to work. Keep it short.
- An example is a folder in `examples/` with a script and a `README.md`, and is listed in `examples/README.md`.
