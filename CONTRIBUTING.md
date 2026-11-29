# Adding a plugin

You need a GitHub release of your plugin with a zip attached. Then:

1. **[Create a new file in `plugins/`](https://github.com/bludit/plugins/new/main/plugins)**,
   named `<your-plugin-id>.json`. GitHub forks the repository for you, no git needed.
2. **Paste [`plugins/jodit.json`](plugins/jodit.json)** and replace the values with yours.
3. **Click "Propose changes"**, then "Create pull request".

A bot checks the pull request and comments with anything that needs fixing.
Edit the file in the same pull request and the comment updates itself. Once it
is merged, the plugin shows up in **Admin panel → Plugins → Add a plugin** on
every Bludit site.

## The three things that trip people up

- **The filename is the id.** `plugins/hello-world.json` is installed as
  `bl-plugins/hello-world`. Lowercase letters, digits and hyphens.
- **`download` is a zip attached to a GitHub release**, like
  `https://github.com/you/hello-world/releases/download/v1.0.0/hello-world.zip`.
  Not `/archive/main.zip`, GitHub regenerates those and the checksum stops matching.
- **`compatible` is the Bludit `major.minor`** the plugin works with, `4.0` today.
  A site only sees plugins that name its version.

## The fields

| Field | |
|---|---|
| `name` | Shown in the admin panel. |
| `description` | One line per language, keyed by a Bludit language code. `en` is required. |
| `author`, `website`, `license` | Who made it, where to read more (`https://`), the license name. |
| `compatible` | `4.0`, or several versions separated by commas, `4.0,4.1`. |
| `version` | The same as `version` in the `metadata.json` inside your zip. |
| `download` | The release asset. |
| `type`, `tags` | Optional. |

Do not add `id`, `sha256` or `size`, they are filled in when the pull request is merged.

## The zip

The zip holds your plugin: `plugin.php`, `metadata.json` and `languages/en.json`,
either at the top level or inside one folder named after the plugin id. Zip it
and attach it to a release on GitHub, that is all.

If you would rather not do that by hand, copy
[`.github/templates/release.yml`](.github/templates/release.yml) into your
repository as `.github/workflows/release.yml`, set `PLUGIN_ID`, and push a tag
like `v1.0.0`. It builds the zip and attaches it to the release.

## Releasing a new version

Open a pull request changing `version` and `download` in your file. The new zip
is checked the same way, the checksum is what guarantees the bytes people
install are the bytes that were reviewed.

## Removing a plugin

Open a pull request deleting `plugins/<id>.json`. Sites that already installed
it keep it, they just stop being offered updates.

---

## Details

### Checking before the pull request

```bash
python3 .github/scripts/analyze.py plugins/hello-world.json

# or, before you publish the release, against a local zip
python3 .github/scripts/analyze.py plugins/hello-world.json --zip build/hello-world.zip
```

### What the bot rejects

**Blocks the merge:** a zip that cannot be downloaded or is not a valid plugin,
entries with `..` or symbolic links, a missing `plugin.php`, `metadata.json` or
`languages/en.json`, a `metadata.json` without `version` or `compatible`
(Bludit refuses to install it), PHP that does not parse, no class extending `Plugin`, an id or class name already used by
Bludit, and `eval`, shell commands or hidden encoded code. Also blocked:
`include` or `unserialize` reaching `$_GET`, `$_POST`, `$_REQUEST` or `$_COOKIE`,
and calling a function whose name was assembled at runtime.

**Flagged for a person to read, not blocked:** outbound HTTP requests, writing
files, calling a closure held in a variable, including a path built from
constants, `unserialize` on your own data, printing `$_GET` without
`Sanitize::html()`. These are legitimate for plenty of plugins, mention in the
pull request why you need them and it will go faster.

The checks read the parsed PHP, so the word `system` in a comment or a string
is not a problem.

Nothing is read out of your zip into the listing, your file is the listing. The
bot compares the two and points out any difference for a maintainer to look at,
but it never rewrites what you wrote.

### Selling a plugin

Set `price_in_usd` and leave `download` out. Bludit cannot install an asset it
has to pay for, so a priced plugin is a listing only: it is hidden from the
plugin directory in the admin panel, it carries no checksum, and **its source
is never analyzed**. Sell and deliver it from your own website.
