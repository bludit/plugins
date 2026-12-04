# Bludit plugins directory

The database of plugins that Bludit v4 installs from.

Bludit downloads one generated and signed file, [`index.signed.json`](https://github.com/bludit/plugins/blob/index/index.signed.json) from the `index` branch ([`index.json`](https://github.com/bludit/plugins/blob/index/index.json) is the same content, readable), and shows the plugins in:
- `Admin panel → Plugins → Add a plugin`.

This repository holds `metadata only`. The code of each plugin stays in the repository of its author.

## For people using Bludit

Nothing to do here. Open the admin panel and use `Add a plugin`.

A plugin that is not listed, for example a commercial one, can still be installed from the same page with `Upload a plugin`.

## For plugin authors

Adding a plugin is one JSON file and a pull request, from the browser, no git
needed. **[CONTRIBUTING.md](CONTRIBUTING.md)** has the three steps.

Every pull request is analyzed automatically: the zip is downloaded, unpacked
and inspected, the PHP is checked, and a comment tells you exactly what needs
fixing. You can run the same checks yourself before opening the pull request:
