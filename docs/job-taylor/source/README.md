# Artwork source

The SVG files in [logos](../logos/) and [icons](../icons/) are editable vector masters. The generator redraws them from its geometry and outlines the wordmark from the font files already bundled in this checkout. The [banner template](banner.html) uses the shared artwork and editable HTML text.

From the repository root, install Pillow, Playwright, fonttools, and brotli in your Python environment. The renderer tries installed Edge and Chrome before falling back to Playwright Chromium. Run:

```powershell
python docs/job-taylor/source/export_assets.py
```

Keep [thread-editorial.jpg](../banners/thread-editorial.jpg) in place for banner and one-pager rendering. The one-pager and palette pages can also be opened directly in a browser.

