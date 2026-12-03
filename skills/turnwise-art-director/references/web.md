# Websites and app UI

1. `wada.py export css > wada.css` (plain CSS variables) or `wada.py export tailwind`
   (Tailwind v4 `@theme`). Put the output in the global stylesheet; do not copy hexes into
   components.
2. Map the variables onto whatever the project already uses. For shadcn/ui:

   | shadcn variable | Wada role |
   | --- | --- |
   | `--background` | `--wada-background` |
   | `--foreground` | `--wada-text` |
   | `--card`, `--popover` | `--wada-surface` |
   | `--muted` | `--wada-surface` |
   | `--muted-foreground` | `--wada-muted-text` |
   | `--primary` | `--wada-primary` |
   | `--primary-foreground` | `--wada-on-primary` |
   | `--accent`, `--secondary` | `--wada-accent` |
   | `--accent-foreground`, `--secondary-foreground` | `--wada-on-accent` |
   | `--border`, `--input` | `--wada-border` |
   | `--ring` | `--wada-primary` |

3. Dark mode: the export already includes the other mode under `[data-theme="dark"]`
   (or `"light"`). Wire it to the site's existing theme toggle or `prefers-color-scheme`.
4. Layout guidance: large calm areas in background/surface, text in text/muted_text,
   primary on one button or link style per screen, accent for small highlights (badges,
   underlines, icons). Plate colors can fill full-bleed sections (hero, footer) when the
   text comes from `text_on[that color]`: `ink` for body, `headline` for large type.
5. Run `wada.py lint src/` (or the project folder) before finishing.
