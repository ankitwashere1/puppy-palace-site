Automation helpers for the Puppy Palace site (used by Passi Media's scheduled runs).
- edit.py: photo enhancer. `python3 ops/edit.py IN.jpg OUT_DIR [--focus x,y]` makes _feed (1080x1350), _gbp (1200x900), _story (1080x1920).
- gen.py + content.py: build FAQ, guides and areas pages. Add a guide to content.GUIDES, then `python3 ops/gen.py .` and add the URL to sitemap.xml and llms.txt.
