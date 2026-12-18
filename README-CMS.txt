余白 — OFFLINE PUBLISHER

START
1. Extract this folder somewhere on your Windows computer.
2. Double-click start.bat. Python 3 is required; no pip packages are needed.
3. Open http://127.0.0.1:8765 in your browser.
4. Keep the black command window open while using the editor. Close it to stop the publisher.

WRITE
- Create articles with the visual editor and Japanese example, callout, quote, list, and table blocks.
- Save draft stores your content on this computer in cms-content/articles.json.
- Upload images; they are copied into cms-content/images.
- Published is a local status only; nothing is uploaded automatically.

EXPORT TO NEOCITIES
- Click Export website ZIP. The ZIP contains the complete static website plus your saved articles.
- Extract it and upload the CONTENTS of the extracted folder to Neocities, preserving folders.
- Do not upload cms_server.py, cms-content, admin.html, start.bat, or this README. These are private local tools/data.

NOTES
- The original 余白 multipage website is included as the starting design.
- Existing sample articles remain in place; new articles get their own pages and are added to their category archive and homepage recent list.
- Article body formatting is saved as HTML. Back up this whole folder: cms-content contains your editable source articles and uploaded media.
- This application listens only on your own computer (127.0.0.1), not on the public internet.
