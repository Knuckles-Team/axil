# @arbora/design-tokens

One canonical source of design tokens for every Arbora front end. The token
file is the single place a value is edited; the CSS custom properties, the
typed module and the terminal colour map are generated from it, and a drift
check fails the build, the pre-commit hooks and CI whenever a generated
artifact diverges from the source.

## Layout

| File                   | Role                                                                                                                        |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `tokens.json`          | Canonical source (DTCG 2025.10 format): `$type` and `$value` per token, dark-theme overrides under `$extensions.dark`       |
| `tokens.css`           | Generated standalone CSS: the light `:root` block plus the `.dark` overrides                                                |
| `tokens.ts`            | Generated typed module: `designTokens`, `DesignToken` and `cssCustomProperties`                                             |
| `tokens.terminal.json` | Generated colour subset: every literal colour with its nearest entry in the standard 256-colour terminal palette, per theme |

Regeneration and verification happen in the overstory repository:

```bash
pnpm tokens:generate # rewrite every generated artifact from tokens.json
pnpm tokens:check    # fail when any artifact drifts from the source
```

## Exports

| Import                           | Contents                                                                                                                          |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| `@arbora/design-tokens`          | The typed TypeScript module. The package ships TypeScript source; TypeScript consumers resolve it through their bundler or `tsc`. |
| `@arbora/design-tokens/css`      | Standalone CSS custom properties for the light and dark themes.                                                                   |
| `@arbora/design-tokens/json`     | The canonical token JSON, for any toolchain.                                                                                      |
| `@arbora/design-tokens/terminal` | The colour subset with per-theme 256-colour fallbacks.                                                                            |

## Consumer targets

Each front-end target consumes a documented subset of the token groups:

| Target        | Groups                                                       | Notes                                                                                |
| ------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| web (browser) | color, material, shadow, typography, spacing, radius, motion | Everything; the browser stylesheet's marker region is generated from the same source |
| mobile        | color, typography, spacing, radius                           | Colour, type, space and radius travel together.                                      |
| desktop       | color, typography                                            | Colour and type only.                                                                |
| terminal      | color                                                        | Every colour carries its nearest standard 256-colour palette index per theme.        |

The generator prints one target's slice as JSON:
`node scripts/design-tokens.mjs subset <target>`.

## Extension namespaces

App-domain tokens live in their own DTCG-format files and merge over the core
source with `--extend`. Extension groups pass through to the generated output
under their own names, and any group or token name that collides with the core
is rejected before anything is written. The drift check compares the core
artifacts only, so extension files stay consumer-side and the core package
remains the shared baseline.
