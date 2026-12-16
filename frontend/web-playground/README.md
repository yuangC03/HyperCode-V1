# HyperCode Web Playground

Open `index.html` in a modern browser. The editor and interpreter work offline
in one file. No API keys, build step or package install are needed to play.

1. Select **Circle area** and press **Run** or Ctrl/⌘ + Enter in the editor.
2. Check the output for `Area: 78.53975`.
3. Change `circle_area(5)` to `circle_area(10)` and run again.
   The area should be four times larger.
4. Try **Loops & arrays** to build a list or **Recursive factorial** for
   a function that calls itself. Selecting an example replaces the editor text.

Use Tab to move out of the editor. Light and dark themes follow your initial
system preference and can be switched in the header. In forced colors the
native textarea takes over from the syntax overlay.

## Language scope

The page interprets the subset used by the five bundled snippets. Each
run starts with fresh variables. The interpreter reads numbers, quoted
strings, Unicode names, assignments, arithmetic (including ×, ÷ and ²),
comparisons, flat lists, `append`, `for … in`, functions, `return`,
`if … else` and `print`. Use a newline or semicolon between statements.
Annotations are metadata. Numbers use browser floating-point arithmetic.

This playground does not implement the full Python toolchain. There is no
host JavaScript execution, package loading or file access from snippets.
The limits are 20,000 UTF-16 code units of source, 25,000 interpreter steps,
64 nested function calls and 32,000 UTF-16 code units of output.

## Sharing

On a static site choose **Share**. The code is encoded in the URL fragment.
Copy the displayed URL manually if clipboard access is unavailable. When
opening a local file, Share gives just the fragment to append to another
copy of the page, keeping the local file path private. Old Base64 links
still load. Shared code only runs after an explicit action.

Anyone with a link can read the source. Leave private data out of examples.
Very long URLs may be truncated by messaging apps.

## Browser checks

To test in a development environment with Python and Playwright, run these
commands from `frontend/web-playground`.

```sh
python -m pip install playwright
python -m playwright install chromium
python check_playground.py
```

Optionally set `CHROMIUM` to an existing Chromium executable. The checks open
the local file at 1280 and 375 CSS pixels, run all five examples, exercise
keyboard controls, themes, Unicode sharing, legacy links and invalid input,
and check the limits on work, recursion and output.
