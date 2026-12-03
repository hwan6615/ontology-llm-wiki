"""논문을 세 조건이 함께 쓸 텍스트(raw/parsed/<id>.md)로 바꿉니다.

arXiv HTML을 우선 쓰고, HTML이 없는 논문은 PDF 텍스트(pypdfium2)를 씁니다.
HTML의 표는 한 행을 한 줄로, 칸은 | 로 구분합니다. 참고문헌 목록은 제외합니다.
rowspan/colspan은 펼치지 않습니다.

사용: python src/download_papers.py 다음에 python src/parse_papers.py
"""
import re
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser

import pypdfium2

from download_papers import ROOT, USER_AGENT, pdf_path, read_papers

OUT = ROOT / "raw" / "parsed"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SKIP = {"script", "style", "nav", "header", "footer", "button", "svg"}
BLOCK = {"p", "div", "section", "figure", "figcaption", "table", "li", "ul", "ol", "br",
         "h1", "h2", "h3", "h4", "h5", "h6"}


class ArxivHTML(HTMLParser):
    """arXiv(LaTeXML) HTML에서 본문 article만 텍스트로 뽑습니다."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.in_article = 0
        self.skip = []  # 건너뛰는 요소의 태그 스택
        self.cell_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.in_article += 1
        if not self.in_article:
            return
        if self.skip:
            if tag not in VOID:
                self.skip.append(tag)
            return
        if tag == "math":
            # 수식은 LaTeX 원문(alttext)으로 바꾸고 하위 요소는 건너뜁니다.
            alt = (attrs.get("alttext") or "").replace("\\pm", "±")
            alt = re.sub(r"\\(?:mathbf|textbf|boldsymbol|mathrm|text|underline|bm)\b", "", alt)
            self.out.append(f" {alt} ")
            self.skip.append(tag)
        elif tag in SKIP or "ltx_bibliography" in (attrs.get("class") or "").split():
            self.skip.append(tag)
        elif tag == "tr":
            self.out.append("\n|")
        elif tag in ("td", "th"):
            self.cell_depth += 1
        elif tag in BLOCK:
            self.out.append(" " if self.cell_depth else "\n")
            if len(tag) == 2 and tag[0] == "h" and tag[1].isdigit():
                self.out.append("#" * int(tag[1]) + " ")

    def handle_endtag(self, tag):
        if not self.in_article:
            return
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag == "article":
            self.in_article -= 1
        elif tag in ("td", "th"):
            self.cell_depth = max(0, self.cell_depth - 1)
            self.out.append(" |")
        elif tag in BLOCK:
            self.out.append(" " if self.cell_depth else "\n")

    def handle_data(self, data):
        if self.in_article and not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))

    def text(self) -> str:
        lines = (re.sub(r"[ \t]+", " ", line).strip() for line in "".join(self.out).split("\n"))
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip() + "\n"


def html_to_text(html: str) -> str:
    parser = ArxivHTML()
    parser.feed(html)
    parser.close()
    return parser.text()


def fetch_html(paper: dict) -> str:
    """HTML을 raw/에 저장하고 돌려줍니다. 없으면 빈 문자열입니다."""
    path = pdf_path(paper).with_suffix(".html")
    if not path.exists():
        request = urllib.request.Request(
            f"https://arxiv.org/html/{path.stem}", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                path.write_bytes(response.read())
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            return ""
        finally:
            time.sleep(3)  # arXiv 요청 간격
    return path.read_text(encoding="utf-8", errors="replace")


def pdf_to_text(paper: dict) -> str:
    """pypdfium2는 2단 논문에서 단 순서를 지킵니다."""
    document = pypdfium2.PdfDocument(pdf_path(paper))
    pages = [document[i].get_textpage().get_text_range() for i in range(len(document))]
    document.close()
    text = "\n\n".join(pages).replace("\r", "")
    return re.sub("[￾\x02]\n?", "", text) + "\n"  # 줄 끝 하이픈 표시를 이어 붙임


def main(papers: list = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for paper in read_papers() if papers is None else papers:
        html = fetch_html(paper)
        text = html_to_text(html) if html else ""
        source = "html"
        if len(text) < 5000:  # HTML이 없거나 변환에 실패한 경우
            text, source = pdf_to_text(paper), "pdf"
        (OUT / f'{paper["arxiv_id"]}.md').write_text(text, encoding="utf-8", newline="\n")
        print(f'{paper["arxiv_id"]} {source:4} chars={len(text)}')


if __name__ == "__main__":
    main()
