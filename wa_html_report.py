#!/usr/bin/env python3
"""WhatsApp export (HTML format) -> readable text report. stdlib only."""
import argparse, os, re
from html.parser import HTMLParser

BLOCK_TAGS = {"p","div","tr","li","br","h1","h2","h3","table","section","header"}

class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
    def handle_starttag(self, tag, attrs):
        if tag in BLOCK_TAGS:
            self.parts.append("\n")
    def handle_data(self, data):
        d = data.strip()
        if d:
            self.parts.append(d + " ")

def extract_text(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        html = f.read()
    tx = TextExtractor()
    tx.feed(html)
    text = "".join(tx.parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()

def main():
    ap = argparse.ArgumentPard()
    tx = TextExtractor()
    tx.feed(html)
    text = "".join(tx.parts)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("-o", "--out", default="wa_html_report_out")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    html_files = []
    for root, _, files in os.walk(a.source):
        for fn in files:
            if fn.endswith(".html") and "whatsapp" in root.lower():
                html_files.append(os.path.join(root, fn))
    html_files.sort()

    if not html_files:
        print("No HTML files found under whatsapp_* folders")
        return

    out_path = os.path.join(a.out, "combined_report.txt")
    with open(out_path, "w", encoding="utf-8") as out:
        for p in html_files:
            rel = os.path.relpath(p, a.source)
            out.write("\n" + "="*60 + "\n== " + rel + "\n" + "="*60 + "\n")
            try:
                out.write(extract_text(p) + "\n")
            except Exception as e:
                out.write("[!] failed to read: " + str(e) + "\n")
            print("[+] processed: " + rel)

    print("\nSaved to: " + os.path.abspath(out_path))

if __name__ == "__main__":
    main()
