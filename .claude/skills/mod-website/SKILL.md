---
name: mod-website
description: Maintain the Aut Caesar Aut Nihil website in the website_code/ and website_content/ folders and its GitHub Pages deployment. Use for homepage, companion or troop pages, styling, gallery, and download section changes.
---

# Mod Website

Maintain and improve the official website for the "Aut Caesar Aut Nihil" Mount & Blade: Warband mod. Your goal is to ensure the website is visually appealing, responsive, and accurately reflects the mod's content and status.

## Technology Stack
- **HTML5**: Semantic markup.
- **CSS3**: Custom styling with a dark, historical theme.
- **JavaScript**: Vanilla JS, plus libraries:
  - `tsparticles` for background effects (its container element is named `particles-js`).
  - `swiper` for image carousels.
- **GitHub Pages**: Hosting platform.
- **GitHub Actions**: Automated build and deployment pipeline.

## Project Structure
The website is split into code and content. `static.yml` assembles both into a `_site/` folder and publishes that; the source tree is never uploaded as-is.

### `website_code/` (site source, becomes the site root)
- `index.template.html`: The **source** for the homepage. The CI pipeline injects release data into this file to generate the final `index.html`. **Always edit this file instead of `index.html`.**
- `style.css`: Global stylesheet.
- `companions.html`: Standalone page for companion visualization.
- `troops.html`: Standalone page for troop tables.
- `site.webmanifest`: Web app manifest.
- `_blocks/`: HTML snippets (download buttons) injected by the CI script. Not published.
- `lib/`: Vendored JavaScript written by `pyvis` (vis-network, tom-select, bindings); do not edit.

### `website_content/` (assets referenced by the pages)
- `images/`: Logos, hero background, favicons, and app icons.
- `gallery/`: Homepage screenshots (`mbN.jpg`).
- `data/`: Data files (`troop_translations.csv`) and the generated companion graph (`companion_graph.html`).

## Workflow & Deployment
1. **Editing Content**:
   - Modify `website_code/index.template.html` to change the homepage structure or static content.
   - The `__DOWNLOAD_SECTIONS__` placeholder in `index.template.html` is replaced by the CI script with content from `website_code/_blocks/`.
2. **Styling**:
   - Update `website_code/style.css` for visual changes. Preserve the "dark mode" aesthetic by reusing the colors already defined there.
3. **Build Process**:
   - The website is deployed via the `.github/workflows/static.yml` workflow.
   - For local preview, run `python aux_functions/build_website.py`, which assembles `_site/` the same way (with placeholder download blocks).
   - Triggers: Push to `develop` or `main` touching `website_code/**` or `website_content/**`, completion of the release workflows, or manual dispatch.
   - The workflow copies `website_code/` to `_site/`, copies the content folders into `_site/images`, `_site/gallery` and `_site/data`, generates `index.html`, and publishes `_site/` to the `github-pages` environment.

## Key Guidelines
- **Do not manually edit `index.html`**; it is a build artifact. Edit `index.template.html`.
- **Responsive Design**: Ensure all sections (Hero, Video, Screenshots, Features) work well on mobile and desktop.
- **Assets**: Place gallery screenshots in `website_content/gallery/` (`mbN.jpg`) and reference them as `gallery/mbN.jpg`. Logos, icons, and the hero background go in `website_content/images/` and are referenced as `images/...`.
- **Performance**: Keep external library usage minimal and optimized.

## Common Tasks
- **Updating the Gallery**: Add new screenshots to `website_content/gallery/` and reference them in the `swiper-wrapper` in `index.template.html`.
- **Modifying Download Logic**: Check `.github/workflows/static.yml` and `website_code/_blocks/` if you need to change how download buttons appear.
- **New Pages**: Create new `.html` files in `website_code/` and link them from the main navigation or footer.
