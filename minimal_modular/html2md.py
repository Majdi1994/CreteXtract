import argparse
import re
import uuid
import html2text
from bs4 import BeautifulSoup, Comment
# Removed missing dependency
# from engine.utils import safe_read_text, safe_write_text

def safe_read_text(path, encoding="utf-8"):
    try:
        with open(path, "r", encoding=encoding) as f:
            return f.read()
    except Exception:
        return ""

def safe_write_text(path, content, encoding="utf-8"):
    try:
        with open(path, "w", encoding=encoding) as f:
            f.write(content)
        return True
    except Exception:
        return False


def _sanitize_table_html(raw_html: str) -> str:
    """
    Remove all attributes recursively from the table subtree while preserving
    the HTML structure and text content. Returns sanitized HTML.
    """
    try:
        soup = BeautifulSoup(raw_html or "", "html.parser")
        # If input is a fragment, find the first <table>, else operate on the soup
        root = soup.find("table") or soup
        for tag in root.find_all(True):
            try:
                tag.attrs = {}
            except Exception:
                pass
        # Prefer returning just the table element if present
        table_only = root if root.name == "table" else root.find("table")
        return str(table_only if table_only else root)
    except Exception:
        return raw_html


def html_to_markdown(html_raw: str) -> str:
    """Convert HTML string to Markdown using the same preprocessing steps."""
    try:
        # Capture all original <table>...</table> HTML segments from RAW content
        table_htmls: list[str] = []
        placeholders: list[str] = []
        def _make_ph(i: int) -> str:
            return f"TBLPH__{i:04d}__{uuid.uuid4().hex}__PH"
        # non-greedy match; assumes no nested <table> (common on article pages)
        table_pattern = re.compile(r"<table[\s\S]*?</table>", re.IGNORECASE)
        html_with_placeholders = html_raw or ""
        try:
            pos = 0
            idx = 0
            while True:
                m = table_pattern.search(html_with_placeholders, pos)
                if not m:
                    break
                original = m.group(0)
                table_htmls.append(original)
                ph = _make_ph(idx)
                placeholders.append(ph)
                html_with_placeholders = html_with_placeholders[:m.start()] + ph + html_with_placeholders[m.end():]
                pos = m.start() + len(ph)
                idx += 1
        except Exception:
            pass

        html_content = html_with_placeholders

        # 0. remove ALL HTML comments upfront via regex
        html_content = re.sub(r"<!--.*?-->", "", html_content, flags=re.DOTALL)

        # parse HTML
        soup = BeautifulSoup(html_content, "html.parser")

        # 1-7. remove unwanted tags
        for tag in soup.find_all(["img", "svg", "math", "script", "style", "noscript", "meta"]):
            try:
                tag.decompose()
            except Exception:
                try:
                    tag.extract()
                except Exception:
                    pass

        # 8. remove navigation/boilerplate junk explicitly
        junk_phrases = [
            "JavaScript is disabled",
            "Skip to main content",
            "Skip to article",
            "View PDF",
            "Download full issue",
            "Search ScienceDirect",
        ]
        for junk in junk_phrases:
            for node in soup.find_all(string=lambda t, _junk=junk: isinstance(t, str) and _junk in t):
                try:
                    node.extract()
                except Exception:
                    pass

        # 9. strip URLs but keep anchor text
        for a in soup.find_all("a"):
            try:
                a.replace_with(a.get_text() or "")
            except Exception:
                try:
                    a.decompose()
                except Exception:
                    pass

        # convert cleaned HTML to markdown using html2text
        h = html2text.HTML2Text()
        h.ignore_links = True
        h.body_width = 0
        markdown = h.handle(str(soup))

        # Restore original HTML tables by replacing placeholders in the Markdown,
        # but sanitize all attributes recursively from table subtree first
        if placeholders and table_htmls and len(placeholders) == len(table_htmls):
            try:
                for ph, tbl_html in zip(placeholders, table_htmls):
                    if ph in markdown:
                        sanitized = _sanitize_table_html(tbl_html)
                        markdown = markdown.replace(ph, sanitized)
            except Exception:
                pass

        # 10. cut at the last "References"
        cut_index = markdown.rfind("References")
        if cut_index != -1:
            markdown = markdown[:cut_index].strip()

        return markdown
    except Exception:
        return html_raw or ""


def extract_content(input_path, output_path):
    """
    Clean an HTML article then convert to Markdown, following the required preprocessing steps:
      0) Remove all HTML comments.
      1) Remove <img>, 2) <svg>, 3) <math>, 4) <script>, 5) <style>, 6) <noscript>, 7) <meta>.
      8) Remove navigation/boilerplate junk phrases.
      9) Strip URLs but keep anchor text.
      Convert cleaned HTML to Markdown.
      10) Cut content at the last occurrence of the word "References".
    Output is written to output_path as UTF-8 Markdown.
    """
    try:
        import time as _t
        t0 = _t.perf_counter()
        print(f"[strip] read.begin path={input_path}", flush=True)
        html_raw = safe_read_text(input_path, encoding="utf-8")
        print(f"[strip] read.ok bytes={len(html_raw.encode('utf-8', errors='replace'))}", flush=True)

        # Capture all original <table>...</table> HTML segments from RAW content
        print("[strip] tables.capture.begin", flush=True)
        table_htmls: list[str] = []
        placeholders: list[str] = []
        def _make_ph(i: int) -> str:
            return f"TBLPH__{i:04d}__{uuid.uuid4().hex}__PH"
        # non-greedy match; assumes no nested <table> (common on article pages)
        table_pattern = re.compile(r"<table[\s\S]*?</table>", re.IGNORECASE)
        html_with_placeholders = html_raw
        try:
            pos = 0
            idx = 0
            while True:
                m = table_pattern.search(html_with_placeholders, pos)
                if not m:
                    break
                original = m.group(0)
                table_htmls.append(original)
                ph = _make_ph(idx)
                placeholders.append(ph)
                # Replace only this occurrence
                html_with_placeholders = html_with_placeholders[:m.start()] + ph + html_with_placeholders[m.end():]
                # Advance position past inserted placeholder
                pos = m.start() + len(ph)
                idx += 1
            print(f"[strip] tables.capture.ok count={len(table_htmls)}", flush=True)
        except Exception as e:
            print(f"[strip] tables.capture.error {e}", flush=True)

        # Work on the HTML that has tables removed and placeholders inserted
        html_content = html_with_placeholders

        # 0. remove ALL HTML comments upfront via regex (after table placeholders inserted)
        print("[strip] comments.remove.begin", flush=True)
        html_content = re.sub(r"<!--.*?-->", "", html_content, flags=re.DOTALL)
        print("[strip] comments.remove.ok", flush=True)

        # parse HTML
        print("[strip] parse.begin", flush=True)
        soup = BeautifulSoup(html_content, "html.parser")
        print("[strip] parse.ok", flush=True)

        # 1-7. remove unwanted tags
        print("[strip] remove.tags.begin", flush=True)
        for tag in soup.find_all(["img", "svg", "math", "script", "style", "noscript", "meta"]):
            try:
                tag.decompose()
            except Exception:
                try:
                    tag.extract()
                except Exception:
                    pass
        print("[strip] remove.tags.ok", flush=True)

        # 8. remove navigation/boilerplate junk explicitly
        print("[strip] remove.junk.begin", flush=True)
        junk_phrases = [
            "JavaScript is disabled",
            "Skip to main content",
            "Skip to article",
            "View PDF",
            "Download full issue",
            "Search ScienceDirect",
        ]
        for junk in junk_phrases:
            for node in soup.find_all(string=lambda t, _junk=junk: isinstance(t, str) and _junk in t):
                try:
                    node.extract()
                except Exception:
                    pass
        print("[strip] remove.junk.ok", flush=True)

        # 9. strip URLs but keep anchor text
        print("[strip] anchors.strip_urls.begin", flush=True)
        for a in soup.find_all("a"):
            try:
                a.replace_with(a.get_text() or "")
            except Exception:
                try:
                    a.decompose()
                except Exception:
                    pass
        print("[strip] anchors.strip_urls.ok", flush=True)

        # No further table work here; placeholders already inserted in the raw HTML above
        print("[strip] tables.placeholder.skip_already_inserted", flush=True)

        # convert cleaned HTML to markdown using html2text
        print("[strip] markdown.convert.begin", flush=True)
        h = html2text.HTML2Text()
        h.ignore_links = True
        h.body_width = 0
        markdown = h.handle(str(soup))
        print(f"[strip] markdown.convert.ok chars={len(markdown)}", flush=True)

        # Restore original HTML tables by replacing placeholders in the Markdown,
        # but sanitize all attributes recursively from table subtree first
        if placeholders and table_htmls and len(placeholders) == len(table_htmls):
            print("[strip] tables.restore.begin", flush=True)
            try:
                sanitized_count = 0
                for ph, tbl_html in zip(placeholders, table_htmls):
                    if ph in markdown:
                        sanitized = _sanitize_table_html(tbl_html)
                        markdown = markdown.replace(ph, sanitized)
                        sanitized_count += 1
                print(f"[strip] tables.restore.ok", flush=True)
                print(f"[strip] tables.sanitize.ok count={sanitized_count}", flush=True)
            except Exception as e:
                print(f"[strip] tables.restore.error {e}", flush=True)

        # 10. cut at the last "References"
        print("[strip] references.cut.begin", flush=True)
        cut_index = markdown.rfind("References")
        if cut_index != -1:
            markdown = markdown[:cut_index].strip()
        print("[strip] references.cut.ok", flush=True)

        # save to file
        print(f"[strip] write.begin path={output_path}", flush=True)
        ok = safe_write_text(output_path, markdown, encoding="utf-8")
        if ok:
            print(f"[strip] write.ok path={output_path}", flush=True)
        else:
            print(f"[strip] write.error path={output_path}", flush=True)
        try:
            elapsed_ms = int((_t.perf_counter() - t0) * 1000)
            print(f"[strip] done elapsed_ms={elapsed_ms}", flush=True)
        except Exception:
            pass
    except FileNotFoundError:
        print(f"[strip] error.not_found path={input_path}", flush=True)
    except Exception as e:
        print(f"[strip] error.unexpected: {e}", flush=True)

