# Mergefolio

Track your public pull requests across other people's repositories. Set a merge goal, find open work and export a searchable HTML portfolio that works offline.

[Explore the portfolio](https://mergefolio.rahmateka.my.id/) · [Try the Solidity bytecode demo](https://mergefolio.rahmateka.my.id/slots.html)

## Hosted dashboard

The live site checks public GitHub PRs every five minutes using a Cloudflare Worker. The browser checks the cached result every minute while visible and when the tab reopens. GitHub indexing, scheduled job timing and cache propagation can add delay. The sync time uses the viewer’s local timezone.

If the snapshot is over six minutes old, a dashboard request also attempts a refresh. The last complete result stays in Workers KV if GitHub returns errors or incomplete results. The bundled HTML snapshot is available when the API cannot be reached. Search and Web3 filters stay active during updates.

## Use the CLI

Install Python 3.9+ and [GitHub CLI](https://cli.github.com/). Sign in with `gh auth login` if needed. No Python dependencies.

```sh
git clone https://github.com/rhmatzeka/mergefolio.git
cd mergefolio
python3 mergefolio.py rhmatzeka --exclude ruddypp/slb
python3 mergefolio.py YOUR_LOGIN --goal 100 --html portfolio.html
python3 mergefolio.py YOUR_LOGIN --json > contributions.json
```

Open the HTML file in a browser. Combine a status with the Web3 filter and search by title or repository. Use `--web3 ethereum,paradigmxyz` to replace the default organization list. Repeat `--exclude OWNER/REPO` to omit team projects.

GitHub Search supplies public PRs and excludes repositories owned by the login. The tool stops above 1,000 results or if pagination misses rows. The standalone CLI export is a snapshot. Rerun the command to refresh it. Review the destination before exporting because the CLI overwrites it.

## Explore a Web3 contribution

[Compiler issue #2852](https://github.com/paradigmxyz/solar/issues/2852) asks where a library address belongs in deployed bytecode. Open `docs/slots.html` and paste Standard JSON output with deployed bytecode and immutable references. The demo reads the compiler's zero-based offsets locally. It does not connect to a wallet or upload data. It accepts hex runtimes up to 100,000 bytes.

Recreate the example with Solar 0.3.1 and paste the output into the demo.

```sh
solar --standard-json < docs/library.json
```

## Develop

```sh
python3 -m unittest
node --test worker.test.mjs
python3 mergefolio.py rhmatzeka --exclude ruddypp/slb --demo --html docs/index.html
```

The second command refreshes the published example while retaining its link to the adjacent bytecode demo.

Run `npx wrangler deploy` for code changes. Data refreshes run independently. For a fork, change the Worker name, custom domain and KV namespace in `wrangler.jsonc`, the account and exclusions in `worker.mjs`, and the hostname in `report.html`. Regenerate the fallback HTML for your own account before deploying.
