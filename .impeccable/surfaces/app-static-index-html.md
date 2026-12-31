---
version: 1
slug: "app-static-index-html"
primary_target: "app/static/index.html"
related_targets: ["app/static/app.css","app/static/app.js"]
---

# Try-on page

Scope: visual replacement of the existing try-on page only. Keep the current flow, copy, and behavior. Do not add profile, zoom, or saved product links.

Mode: Operate

Audience: a person at a computer, often after opening a store page, trying a garment on their own photo. The page must be usable by anyone.

Job: choose a person photo and a garment photo, generate the try-on, compare it with the original, and reuse saved garments and photos.

Proof: the first screen shows the two photos, Provar, and the result area.

Constraints: Portuguese copy stays. Photos stay on this computer. The result is a visualization, not a size. No new product capabilities in this pass.

## Direction contract

THESIS: The page is a working try-on in the category's familiar arrangement: inputs on the left, the result on the right, saved pieces below. It refuses the unfinished prototype chrome and any costume that hides the task.

OWN-WORLD: Cool gray ground `#f3f4f6`, white panels, hairline `#e5e7eb`, ink `#111827`, secondary `#4b5563`, primary blue `#2563eb`. Source Sans 3. Rounded panels at 12px, controls at 8px. With the words removed, it still reads as a clean product tool.

STORY: The person sees that photos stay on this computer, puts a person photo and a garment on the left, presses Provar, and reads the result on the right. Wardrobe, saved photos, and history stay on the same page.

FIRST VIEWPORT: White header, 60px, Drapia left, "Suas fotos ficam neste computador." right. Main grid: left panel about 400px with two photo drops, the link row, and a full-width blue Provar. Right side is the result stage on a white panel. The start of Guarda-roupa is visible at the bottom of a 1440 by 900 screen.

FORM: category standard, the standing exit chosen by the user. seed:ab1bfda570c805e3

FINISH: "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"

Signature interaction: drag the compare control across the result to reveal the original photo.

Open: the try-on engine is not connected. This pass changes the look of the current flow.
