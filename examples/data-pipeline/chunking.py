"""법령 구조를 보존하는 청킹 (공개용 재구성).

원칙
- 조 전체가 예산 안이면 조 1청크, 넘으면 항 → 호 → 문장 → 낱말 → 글자 순으로만 더 잘게 나눈다.
- 모든 청크 앞에 '[법령명 제N조(제목)]' 머리말을 붙인다.
- 호 단위로 나눌 때는 항 문장(도입부)을 청크마다 붙여 뜻이 끊기지 않게 한다.
- 글자를 버리지 않는다. 나눈 뒤 모든 줄이 청크에 있는지 다시 확인한다.
"""
import re
from collections.abc import Callable
from dataclasses import dataclass, field

RE_ARTICLE = re.compile(r"^제(\d+)조(?:의(\d+))?\(([^)]*)\)\s*(.*)$")
RE_DELETED = re.compile(r"^제\d+조(?:의\d+)?\s*삭제")
RE_SUPPLEMENT = re.compile(r"^부\s*칙")  # 부칙부터는 조 번호가 다시 시작하므로 넣지 않는다
RE_PARAGRAPH = re.compile(r"^[①-⑳]")
RE_ITEM = re.compile(r"^\d{1,2}(?:의\d{1,2})?\.\s")
SPLIT_BREAKS = (re.compile(r"(?<=다\.)\s+"), re.compile(r"\s+"))  # 문장 → 낱말

Measure = Callable[[str], int]  # 글자 수 또는 토큰 수


@dataclass
class Article:
    no: str
    title: str
    lines: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Chunk:
    article_no: str
    text: str


@dataclass(frozen=True)
class Result:
    chunks: list[Chunk]
    lost: list[str]  # 청크 어디에도 없는 원문 줄(비어 있어야 정상)


def parse_articles(source: str) -> list[Article]:
    articles: list[Article] = []
    current: Article | None = None
    for raw in source.splitlines():
        line = raw.strip()
        if not line:
            continue
        if RE_SUPPLEMENT.match(line):
            break
        if RE_DELETED.match(line):
            current = None
            continue
        if m := RE_ARTICLE.match(line):
            no = f"제{m.group(1)}조" + (f"의{m.group(2)}" if m.group(2) else "")
            current = Article(no, m.group(3), [m.group(4)] if m.group(4) else [])
            articles.append(current)
        elif current is not None:
            current.lines.append(line)
    return articles


def _pieces(text: str, fits: Callable[[str], bool], level: int = 0) -> list[str]:
    """한 줄이 예산을 넘을 때: 문장 → 낱말 → 글자 경계로 나눈다."""
    if fits(text):
        return [text]
    if level >= len(SPLIT_BREAKS):
        out: list[str] = []
        while text:
            size = 1
            while size < len(text) and fits(text[: size + 1]):
                size += 1
            out.append(text[:size])
            text = text[size:]
        return out
    out, current = [], ""
    for part in SPLIT_BREAKS[level].split(text):
        for sub in _pieces(part, fits, level + 1):
            candidate = f"{current} {sub}" if current else sub
            if current and not fits(candidate):
                out.append(current)
                current = sub
            else:
                current = candidate
    return out + ([current] if current else [])


def chunk_article(law: str, article: Article, budget: int, measure: Measure = len) -> list[Chunk]:
    header = f"[{law} {article.no}({article.title})]"

    def render(lines: list[str]) -> str:
        return "\n".join([header, *lines])

    def fits(lines: list[str]) -> bool:
        return measure(render(lines)) <= budget

    def make(lines: list[str]) -> Chunk:
        return Chunk(article.no, render(lines))

    if not article.lines:
        return []
    if fits(article.lines):
        return [make(article.lines)]

    paragraphs: list[list[str]] = []
    for line in article.lines:
        if RE_PARAGRAPH.match(line) or not paragraphs:
            paragraphs.append([line])
        else:
            paragraphs[-1].append(line)

    chunks: list[Chunk] = []
    for block in paragraphs:
        if fits(block):
            chunks.append(make(block))
            continue
        lead = [] if RE_ITEM.match(block[0]) else [block[0]]
        items = block[len(lead) :]
        if lead and (not items or not all(fits([*lead, item]) for item in items)):
            chunks += [make([t]) for t in _pieces(lead[0], lambda s: fits([s]))]  # 도입부는 따로 보존
            lead = []
        group: list[str] = []
        for item in items:
            if not fits([*lead, item]):
                if group:
                    chunks.append(make([*lead, *group]))
                    group = []
                chunks += [make([t]) for t in _pieces(item, lambda s: fits([s]))]
            elif group and not fits([*lead, *group, item]):
                chunks.append(make([*lead, *group]))
                group = [item]
            else:
                group.append(item)
        if group:
            chunks.append(make([*lead, *group]))
    return chunks


def chunk_law(law: str, source: str, budget: int = 800, measure: Measure = len) -> Result:
    chunks: list[Chunk] = []
    lost: list[str] = []
    for article in parse_articles(source):
        made = chunk_article(law, article, budget, measure)
        chunks += made
        body = re.sub(r"\s+", "", "".join(c.text.split("\n", 1)[1] for c in made))
        lost += [line for line in article.lines if re.sub(r"\s+", "", line) not in body]
    return Result(chunks, lost)
