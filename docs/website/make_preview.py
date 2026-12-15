#!/usr/bin/env python3
"""
make_preview.py - one file that holds a whole page of the site: styles, scripts, data and icons.

Use it to send a page to someone before it is live. They can open the file in any browser.
In the preview, links to other pages of the site do not work and no visit is counted.
The fonts still come from Google Fonts, so the file looks right only when the device is online.

usage: make_preview.py <website folder> <page, for example how-it-works/index.html> <output file>
"""
import base64
import json
import pathlib
import re
import sys


def main(site, page, out):
    site = pathlib.Path(site)
    html = (site / page).read_text(encoding="utf-8")
    icons = site / "assets" / "icons"

    def as_data(path):
        return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()

    def icon_url(match):
        return "url(" + as_data(icons / match.group(1)) + ")"

    # 1. Stylesheets go into the page. An icon named in a stylesheet goes in with it.
    def stylesheet(match):
        css = (site / "assets" / match.group(1)).read_text(encoding="utf-8")
        css = re.sub(r"url\((?:/assets/)?icons/([\w.-]+\.svg)\)", icon_url, css)
        return "<style>\n" + css + "\n</style>"

    html = re.sub(r'<link rel="stylesheet" href="/assets/([\w.-]+\.css)">', stylesheet, html)

    # 2. Icons named in the page itself, and the small picture in the browser tab.
    html = re.sub(r'style="--ic:url\(/assets/icons/([\w.-]+\.svg)\)"', lambda m: 'style="--ic:' + icon_url(m) + '"', html)
    html = html.replace('href="/favicon.svg"', 'href="' + as_data(site / "favicon.svg") + '"')

    # 3. The data file the page asks for is answered from inside the page.
    shim = ""
    wanted = re.search(r'data-src="(/assets/data/[\w.-]+\.json)"', html)
    if wanted:
        data = json.loads((site / wanted.group(1).lstrip("/")).read_text(encoding="utf-8"))
        ui_icons = {path.stem[3:]: as_data(path) for path in sorted(icons.glob("ui-*.svg"))}
        shim = ("<script>\n(function () {\n  var data = " + json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") + ";\n"
                "  window.previewIcons = " + json.dumps(ui_icons) + ";\n"
                "  var real = window.fetch;\n"
                "  window.fetch = function (address) {\n"
                "    if (String(address).indexOf(" + json.dumps(wanted.group(1)) + ") > -1) return Promise.resolve({ ok: true, status: 200, json: function () { return Promise.resolve(data); } });\n"
                "    return real.apply(window, arguments);\n  };\n})();\n</script>\n")

    # 4. Scripts go into the page. The visit counter is left out.
    def script(match):
        name = match.group(1)
        if "analytics" in name:
            return ""
        body = (site / "assets" / name).read_text(encoding="utf-8")
        # An icon the script draws by its address is drawn from the copy inside the page.
        body = re.sub(r'"url\(/assets/icons/ui-" \+ (\w+) \+ "\.svg\)"', r'"url(" + window.previewIcons[\1] + ")"', body)
        return "<script>\ndocument.addEventListener('DOMContentLoaded', function () {\n" + body.replace("</script", "<\\/script") + "\n});\n</script>"

    html = re.sub(r'<script src="/assets/([\w./-]+\.js)" defer></script>', script, html)
    if shim:
        html = html.replace("</head>", shim + "</head>", 1)

    left = re.findall(r'(?<![\w-])(?:src|href)="(/assets/[^"]+)"', html)
    pathlib.Path(out).write_text(html, encoding="utf-8")
    print("wrote", out, "-", len(html.encode("utf-8")), "bytes" + ("; still loaded from the site: " + ", ".join(left) if left else "; nothing is loaded from the site"))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: make_preview.py <website folder> <page> <output file>")
    main(*sys.argv[1:4])
