"""Fetch and cache complete author lists for the 60-paper review matrix."""

from __future__ import annotations

import json
import re
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from generate_paper_review_workbook import PAPERS


OUTPUT = Path(__file__).resolve().parent / "data" / "paper_authors.json"
MANUAL_AUTHORS = {
    "P11": ["Akari Asai", "Zeqiu Wu", "Yizhong Wang", "Avirup Sil", "Hannaneh Hajishirzi"],
    "P15": [
        "Darren Edge",
        "Ha Trinh",
        "Newman Cheng",
        "Joshua Bradley",
        "Alex Chao",
        "Apurva Mody",
        "Steven Truitt",
        "Jonathan Larson",
    ],
    "P40": [
        "Shunyu Yao",
        "Jeffrey Zhao",
        "Dian Yu",
        "Nan Du",
        "Izhak Shafran",
        "Karthik Narasimhan",
        "Yuan Cao",
    ],
    "P38": [
        "Alec Radford",
        "Jong Wook Kim",
        "Tao Xu",
        "Greg Brockman",
        "Christine McLeavey",
        "Ilya Sutskever",
    ],
    "P39": [
        "Ramon Sanabria",
        "Ozan Caglayan",
        "Shruti Palaskar",
        "Desmond Elliott",
        "Loic Barrault",
        "Lucia Specia",
        "Florian Metze",
    ],
    "P45": [
        "Qingyun Wu",
        "Gagan Bansal",
        "Jieyu Zhang",
        "Yiran Wu",
        "Beibin Li",
        "Erkang Zhu",
        "Li Jiang",
        "Xiaoyun Zhang",
        "Shaokun Zhang",
        "Jiale Liu",
        "Ahmed Hassan Awadallah",
        "Ryen W White",
        "Doug Burger",
        "Chi Wang",
    ],
    "P46": [
        "Weize Chen",
        "Yusheng Su",
        "Jingwei Zuo",
        "Cheng Yang",
        "Chenfei Yuan",
        "Chi-Min Chan",
        "Heyang Yu",
        "Yaxi Lu",
        "Yi-Hsin Hung",
        "Chen Qian",
        "Yujia Qin",
        "Xin Cong",
        "Ruobing Xie",
        "Zhiyuan Liu",
        "Maosong Sun",
        "Jie Zhou",
    ],
    "P48": [
        "Xiao Liu",
        "Hao Yu",
        "Hanchen Zhang",
        "Yifan Xu",
        "Xuanyu Lei",
        "Hanyu Lai",
        "Yu Gu",
        "Hangliang Ding",
        "Kaiwen Men",
        "Kejuan Yang",
        "Shudan Zhang",
        "Xiang Deng",
        "Aohan Zeng",
        "Zhengxiao Du",
        "Chenhui Zhang",
        "Sheng Shen",
        "Tianjun Zhang",
        "Yu Su",
        "Huan Sun",
        "Minlie Huang",
        "Yuxiao Dong",
        "Jie Tang",
    ],
    "P49": [
        "Sehoon Kim",
        "Suhong Moon",
        "Ryan Tabrizi",
        "Nicholas Lee",
        "Michael W. Mahoney",
        "Kurt Keutzer",
        "Amir Gholami",
    ],
    "P50": ["Albert T. Corbett", "John R. Anderson"],
    "P51": [
        "Chris Piech",
        "Jonathan Bassen",
        "Jonathan Huang",
        "Surya Ganguli",
        "Mehran Sahami",
        "Leonidas Guibas",
        "Jascha Sohl-Dickstein",
    ],
    "P52": ["Jiani Zhang", "Xingjian Shi", "Irwin King", "Dit-Yan Yeung"],
    "P53": ["Shalini Pandey", "George Karypis"],
    "P54": ["Aritra Ghosh", "Neil Heffernan", "Andrew S. Lan"],
    "P55": [
        "Youngduck Choi",
        "Youngnam Lee",
        "Junghyun Cho",
        "Jineon Baek",
        "Byungsoo Kim",
        "Yeongmin Cha",
        "Dongmin Shin",
        "Chan Bae",
        "Jaewe Heo",
    ],
    "P56": [
        "Dongmin Shin",
        "Yugeun Shim",
        "Hangyeol Yu",
        "Seewoo Lee",
        "Byungsoo Kim",
        "Youngduck Choi",
    ],
    "P57": [
        "Youngduck Choi",
        "Youngnam Lee",
        "Dongmin Shin",
        "Junghyun Cho",
        "Seoyon Park",
        "Seewoo Lee",
        "Jineon Baek",
        "Chan Bae",
        "Byungsoo Kim",
        "Jaewe Heo",
    ],
    "P58": ["Chun-Kit Yeung"],
    "P59": ["Hiromi Nakagawa", "Yusuke Iwasawa", "Yutaka Matsuo"],
    "P60": ["Zitao Liu", "Qiongqiong Liu", "Jiahao Chen", "Shuyan Huang", "Weiqi Luo"],
}


def _normalized(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).casefold()
    value = "".join(character for character in value if not unicodedata.combining(character))
    return " ".join(re.findall(r"\w+", value))


def _search(title: str, year: int) -> tuple[dict, float]:
    query = urlencode({"query.title": title, "rows": 5})
    request = Request(
        f"https://api.crossref.org/works?{query}",
        headers={"User-Agent": "TheDocAI-research-metadata/1.0"},
    )
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                results = json.load(response).get("message", {}).get("items") or []
            break
        except (HTTPError, URLError) as exc:
            if isinstance(exc, HTTPError) and exc.code != 429:
                raise
            if attempt == 3:
                raise
            time.sleep(5 * (2**attempt))
    if not results:
        raise RuntimeError(f"No Crossref result for {title!r}")
    expected = _normalized(title)
    scored = []
    for item in results:
        result_title = (item.get("title") or [""])[0]
        date_parts = (item.get("published") or {}).get("date-parts") or []
        publication_year = date_parts[0][0] if date_parts and date_parts[0] else None
        similarity = SequenceMatcher(None, expected, _normalized(result_title)).ratio()
        if publication_year == year:
            similarity += 0.05
        authors = [
            " ".join(value for value in (author.get("given"), author.get("family")) if value)
            for author in item.get("author") or []
        ]
        scored.append(
            (
                similarity,
                {
                    "display_name": result_title,
                    "publication_year": publication_year,
                    "id": item.get("DOI") or item.get("URL"),
                    "authorships": [
                        {"author": {"display_name": author}} for author in authors if author
                    ],
                },
            )
        )
    score, selected = max(scored, key=lambda item: item[0])
    return selected, min(score, 1.0)


def main() -> None:
    rows = json.loads(OUTPUT.read_text(encoding="utf-8")) if OUTPUT.exists() else {}
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    for index, paper in enumerate(PAPERS, start=1):
        paper_id, title, year = paper[0], paper[2], paper[4]
        if paper_id in rows:
            print(f"{index:02d}/{len(PAPERS)} {paper_id}: cached")
            continue
        if paper_id in MANUAL_AUTHORS:
            item = {"display_name": title, "publication_year": year, "id": "manual"}
            score = 1.0
            authors = MANUAL_AUTHORS[paper_id]
        else:
            item, score = _search(title, year)
            authors = [
                authorship.get("author", {}).get("display_name")
                for authorship in item.get("authorships") or []
                if authorship.get("author", {}).get("display_name")
            ]
        if not authors or score < 0.75:
            raise RuntimeError(
                f"Unsafe Crossref match for {paper_id}: score={score:.3f}, "
                f"result={item.get('display_name')!r}"
            )
        rows[paper_id] = {
            "title": item.get("display_name"),
            "authors": authors,
            "publication_year": item.get("publication_year"),
            "openalex_id": item.get("id"),
            "match_score": round(score, 4),
        }
        OUTPUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{index:02d}/{len(PAPERS)} {paper_id}: {len(authors)} authors, score={score:.3f}")
        time.sleep(0.1)
    OUTPUT.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
